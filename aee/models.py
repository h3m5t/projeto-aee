from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models, transaction
from django.utils import timezone


validar_matricula = RegexValidator(
    regex=r'^\d{14}$',
    message='A matrícula deve conter exatamente 14 dígitos numéricos.',
)


def validar_data_nao_futura(valor):
    if valor > timezone.localdate():
        raise ValidationError('A data de nascimento não pode ser uma data futura.')


class Estudante(models.Model):
    matricula = models.CharField(
        max_length=14,
        primary_key=True,
        validators=[validar_matricula],
        verbose_name='Matrícula',
    )
    nome = models.CharField(max_length=150, verbose_name='Nome')
    data_nascimento = models.DateField(
        validators=[validar_data_nao_futura],
        verbose_name='Data de nascimento',
    )
    curso = models.CharField(max_length=150, verbose_name='Curso')
    necessidade = models.TextField(verbose_name='Necessidade educacional específica')
    ativo = models.BooleanField(default=True, verbose_name='Ativo')
    docentes = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name='estudantes_vinculados',
        verbose_name='Docentes vinculados',
    )

    class Meta:
        verbose_name = 'Estudante'
        verbose_name_plural = 'Estudantes'
        ordering = ['nome']

    def __str__(self):
        return f'{self.matricula} - {self.nome}'


class PEI(models.Model):
    class Situacao(models.TextChoices):
        RASCUNHO = 'rascunho', 'Rascunho'
        EM_ANALISE = 'em_analise', 'Em análise'
        APROVADO = 'aprovado', 'Aprovado'
        DEVOLVIDO = 'devolvido', 'Devolvido'

    estudante = models.ForeignKey(
        Estudante,
        on_delete=models.PROTECT,
        related_name='peis',
        verbose_name='Estudante',
    )
    periodo = models.CharField(max_length=20, verbose_name='Período')
    objetivos = models.TextField(verbose_name='Objetivos')
    adaptacoes = models.TextField(verbose_name='Adaptações')
    situacao = models.CharField(
        max_length=20,
        choices=Situacao.choices,
        default=Situacao.RASCUNHO,
        verbose_name='Situação',
    )
    versao = models.PositiveIntegerField(default=1, verbose_name='Versão')
    autor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='peis_criados',
        verbose_name='Autor',
    )

    class Meta:
        verbose_name = 'PEI'
        verbose_name_plural = 'PEIs'
        ordering = ['-periodo', '-versao']
        constraints = [
            models.UniqueConstraint(
                fields=['estudante', 'periodo', 'versao'],
                name='unique_pei_estudante_periodo_versao',
            ),
            models.UniqueConstraint(
                fields=['estudante', 'periodo'],
                condition=~models.Q(situacao='aprovado'),
                name='unique_pei_aberto_estudante_periodo',
            ),
        ]

    def __str__(self):
        return f'PEI {self.estudante.matricula} - {self.periodo} (v{self.versao}) [{self.get_situacao_display()}]'

    @property
    def ultima_justificativa_devolucao(self):
        registro = (
            self.historico.filter(situacao_nova=self.Situacao.DEVOLVIDO)
            .order_by('-data_hora', '-id')
            .first()
        )
        return registro.justificativa if registro else ''

    def clean(self):
        super().clean()
        self.periodo = (self.periodo or '').strip()

        if self.versao < 1:
            raise ValidationError({'versao': 'A versão deve ser no mínimo 1.'})

        if not self._state.adding and self.pk:
            situacao_atual = (
                PEI.objects.filter(pk=self.pk)
                .values_list('situacao', flat=True)
                .first()
            )
            if situacao_atual == self.Situacao.APROVADO:
                raise ValidationError(
                    'PEI aprovado não pode ser editado. Crie uma nova versão.'
                )
        elif self.estudante_id and self.periodo:
            peis_existentes = PEI.objects.filter(
                estudante_id=self.estudante_id,
                periodo=self.periodo,
            )
            if self.versao == 1 and peis_existentes.exists():
                raise ValidationError(
                    'Já existe um PEI para este estudante neste período.'
                )
            if (
                self.situacao != self.Situacao.APROVADO
                and peis_existentes.exclude(situacao=self.Situacao.APROVADO).exists()
            ):
                raise ValidationError(
                    'Já existe uma versão em andamento para este estudante e período.'
                )

    def save(self, *args, **kwargs):
        self.periodo = (self.periodo or '').strip()
        if not self._state.adding and self.pk:
            situacao_atual = (
                PEI.objects.filter(pk=self.pk)
                .values_list('situacao', flat=True)
                .first()
            )
            if situacao_atual == self.Situacao.APROVADO:
                raise ValidationError(
                    'PEI aprovado não pode ser editado. Crie uma nova versão.'
                )
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        situacao_atual = (
            PEI.objects.filter(pk=self.pk)
            .values_list('situacao', flat=True)
            .first()
            if self.pk
            else self.situacao
        )
        if situacao_atual == self.Situacao.APROVADO:
            raise ValidationError('PEI aprovado não pode ser excluído.')
        return super().delete(*args, **kwargs)

    def enviar_para_analise(self, usuario):
        if not self.pk:
            raise ValidationError('Salve o PEI antes de enviá-lo para análise.')
        with transaction.atomic():
            atual = PEI.objects.select_for_update().get(pk=self.pk)
            if atual.situacao not in (self.Situacao.RASCUNHO, self.Situacao.DEVOLVIDO):
                raise ValidationError(
                    'Apenas PEIs em rascunho ou devolvidos podem ser enviados para análise.'
                )
            situacao_anterior = atual.situacao
            atual.situacao = self.Situacao.EM_ANALISE
            atual.save(update_fields=['situacao'])
            HistoricoPEI.objects.create(
                pei=atual,
                situacao_anterior=situacao_anterior,
                situacao_nova=self.Situacao.EM_ANALISE,
                usuario=usuario,
            )
            self.situacao = atual.situacao

    def aprovar(self, usuario):
        if not self.pk:
            raise ValidationError('Salve o PEI antes de aprová-lo.')
        with transaction.atomic():
            atual = PEI.objects.select_for_update().get(pk=self.pk)
            if atual.situacao != self.Situacao.EM_ANALISE:
                raise ValidationError(
                    'Apenas PEIs em análise podem ser aprovados.'
                )
            situacao_anterior = atual.situacao
            atual.situacao = self.Situacao.APROVADO
            atual.save(update_fields=['situacao'])
            HistoricoPEI.objects.create(
                pei=atual,
                situacao_anterior=situacao_anterior,
                situacao_nova=self.Situacao.APROVADO,
                usuario=usuario,
            )
            self.situacao = atual.situacao

    def devolver(self, usuario, justificativa):
        if not self.pk:
            raise ValidationError('Salve o PEI antes de devolvê-lo.')
        texto = (justificativa or '').strip()
        if not texto:
            raise ValidationError(
                'A justificativa é obrigatória para devolver o PEI.'
            )
        with transaction.atomic():
            atual = PEI.objects.select_for_update().get(pk=self.pk)
            if atual.situacao != self.Situacao.EM_ANALISE:
                raise ValidationError(
                    'Apenas PEIs em análise podem ser devolvidos.'
                )
            situacao_anterior = atual.situacao
            atual.situacao = self.Situacao.DEVOLVIDO
            atual.save(update_fields=['situacao'])
            HistoricoPEI.objects.create(
                pei=atual,
                situacao_anterior=situacao_anterior,
                situacao_nova=self.Situacao.DEVOLVIDO,
                usuario=usuario,
                justificativa=texto,
            )
            self.situacao = atual.situacao

    def criar_nova_versao(self, usuario):
        if not self.pk:
            raise ValidationError('Salve o PEI antes de criar uma nova versão.')
        with transaction.atomic():
            atual = PEI.objects.select_for_update().get(pk=self.pk)
            if atual.situacao != self.Situacao.APROVADO:
                raise ValidationError(
                    'Só é possível criar nova versão a partir de um PEI aprovado.'
                )
            peis_do_periodo = PEI.objects.select_for_update().filter(
                estudante=atual.estudante,
                periodo=atual.periodo,
            )
            if peis_do_periodo.exclude(situacao=self.Situacao.APROVADO).exists():
                raise ValidationError(
                    'Já existe uma versão em andamento para este estudante e período.'
                )
            ultima_versao = (
                peis_do_periodo.order_by('-versao')
                .values_list('versao', flat=True)
                .first()
                or atual.versao
            )
            novo_pei = PEI.objects.create(
                estudante=atual.estudante,
                periodo=atual.periodo,
                objetivos=atual.objetivos,
                adaptacoes=atual.adaptacoes,
                situacao=self.Situacao.RASCUNHO,
                versao=ultima_versao + 1,
                autor=usuario,
            )
            HistoricoPEI.objects.create(
                pei=novo_pei,
                situacao_anterior='',
                situacao_nova=self.Situacao.RASCUNHO,
                usuario=usuario,
                justificativa=f'Nova versão criada a partir da v{atual.versao}.',
            )
            return novo_pei


class HistoricoPEI(models.Model):
    pei = models.ForeignKey(
        PEI,
        on_delete=models.PROTECT,
        related_name='historico',
        verbose_name='PEI',
    )
    situacao_anterior = models.CharField(
        max_length=20,
        choices=PEI.Situacao.choices,
        blank=True,
        default='',
        verbose_name='Situação anterior',
    )
    situacao_nova = models.CharField(
        max_length=20,
        choices=PEI.Situacao.choices,
        verbose_name='Situação nova',
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='historicos_pei',
        verbose_name='Usuário',
    )
    data_hora = models.DateTimeField(auto_now_add=True, verbose_name='Data e hora')
    justificativa = models.TextField(
        blank=True,
        default='',
        verbose_name='Justificativa',
    )

    class Meta:
        verbose_name = 'Histórico do PEI'
        verbose_name_plural = 'Históricos dos PEIs'
        ordering = ['-data_hora', '-id']

    def __str__(self):
        anterior = self.situacao_anterior or 'novo'
        return f'{self.pei} | {anterior} -> {self.situacao_nova}'

    def clean(self):
        super().clean()
        self.justificativa = (self.justificativa or '').strip()
        if self.situacao_nova == PEI.Situacao.DEVOLVIDO and not self.justificativa:
            raise ValidationError(
                {'justificativa': 'A justificativa é obrigatória para devolver o PEI.'}
            )

    def save(self, *args, **kwargs):
        self.justificativa = (self.justificativa or '').strip()
        if self.situacao_nova == PEI.Situacao.DEVOLVIDO and not self.justificativa:
            raise ValidationError(
                'A justificativa é obrigatória para devolver o PEI.'
            )
        super().save(*args, **kwargs)


class Acompanhamento(models.Model):
    estudante = models.ForeignKey(
        Estudante,
        on_delete=models.PROTECT,
        related_name='acompanhamentos',
        verbose_name='Estudante',
    )
    data = models.DateField(default=timezone.localdate, verbose_name='Data')
    autor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='acompanhamentos_registrados',
        verbose_name='Autor',
    )
    orientacao_pedagogica = models.TextField(verbose_name='Orientação pedagógica')
    observacao_sigilosa = models.TextField(
        blank=True,
        default='',
        verbose_name='Observação sigilosa',
    )

    class Meta:
        verbose_name = 'Acompanhamento'
        verbose_name_plural = 'Acompanhamentos'
        ordering = ['-data', '-id']

    def __str__(self):
        return f'{self.estudante.matricula} - {self.data:%d/%m/%Y}'