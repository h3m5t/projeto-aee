from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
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

    def __str__(self):
        return f'PEI {self.estudante.matricula} - {self.periodo} (v{self.versao}) [{self.get_situacao_display()}]'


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
        ordering = ['-data_hora']

    def __str__(self):
        anterior = self.situacao_anterior or 'novo'
        return f'{self.pei} | {anterior} -> {self.situacao_nova}'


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