from datetime import date
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from django.db import transaction

from aee.models import Estudante, PEI, HistoricoPEI, Acompanhamento


class Command(BaseCommand):
    help = 'Popula grupos, usuários, estudantes, PEIs e acompanhamentos iniciais (idempotente).'

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()

        # 1. Grupos
        nomes_grupos = ['equipe_aee', 'coordenacao_aee', 'docente']
        grupos = {}
        for nome in nomes_grupos:
            grupo, _ = Group.objects.get_or_create(name=nome)
            grupos[nome] = grupo

        # 2. Usuários (todos com senha 'prova123')
        dados_usuarios = [
            ('aee1', 'aee1@aee.local', 'equipe_aee', 'Ana', 'AEE'),
            ('coord1', 'coord1@aee.local', 'coordenacao_aee', 'Carlos', 'Coordenação'),
            ('prof1', 'prof1@aee.local', 'docente', 'Paulo', 'Docente'),
            ('prof2', 'prof2@aee.local', 'docente', 'Paula', 'Docente'),
        ]
        usuarios = {}
        for username, email, nome_grupo, first_name, last_name in dados_usuarios:
            user, _ = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': email,
                    'first_name': first_name,
                    'last_name': last_name,
                },
            )
            user.email = email
            user.first_name = first_name
            user.last_name = last_name
            user.set_password('prova123')
            user.save()
            user.groups.set([grupos[nome_grupo]])
            usuarios[username] = user

        # 3. Estudantes (5 no total: 4 ativos, 1 inativo; prof1 vinculado apenas ao primeiro)
        dados_estudantes = [
            {
                'matricula': '2026001',
                'nome': 'Ana Beatriz Souza',
                'data_nascimento': date(2007, 4, 12),
                'curso': 'Técnico em Informática',
                'necessidade': 'Transtorno do Espectro Autista (TEA)',
                'ativo': True,
                'vincular_prof1': True,
            },
            {
                'matricula': '2026002',
                'nome': 'Lucas Gabriel Oliveira',
                'data_nascimento': date(2006, 9, 25),
                'curso': 'Técnico em Edificações',
                'necessidade': 'TDAH',
                'ativo': True,
                'vincular_prof1': False,
            },
            {
                'matricula': '2026003',
                'nome': 'Mariana Costa Lima',
                'data_nascimento': date(2008, 1, 18),
                'curso': 'Técnico em Meio Ambiente',
                'necessidade': 'Baixa visão',
                'ativo': True,
                'vincular_prof1': False,
            },
            {
                'matricula': '2026004',
                'nome': 'Pedro Henrique Alves',
                'data_nascimento': date(2007, 7, 30),
                'curso': 'Técnico em Informática',
                'necessidade': 'Deficiência auditiva moderada',
                'ativo': True,
                'vincular_prof1': False,
            },
            {
                'matricula': '2025005',
                'nome': 'João Victor Santos',
                'data_nascimento': date(2005, 11, 5),
                'curso': 'Técnico em Mecatrônica',
                'necessidade': 'Dislexia',
                'ativo': False,
                'vincular_prof1': False,
            },
        ]

        estudantes = {}
        for item in dados_estudantes:
            vincular_prof1 = item.pop('vincular_prof1')
            estudante, _ = Estudante.objects.get_or_create(
                matricula=item['matricula'],
                defaults=item,
            )
            if vincular_prof1:
                estudante.docentes.add(usuarios['prof1'])
            estudantes[item['matricula']] = estudante

        # 4. PEIs de exemplo cobrindo as 4 situações + histórico
        dados_peis = [
            (
                '2026001', '2026.1', 1, PEI.Situacao.APROVADO,
                'Ampliar autonomia em atividades avaliativas e organização de rotina.',
                'Tempo adicional de 25%, enunciados objetivos e sala com menor estímulo sonoro.',
                [
                    ('', PEI.Situacao.RASCUNHO, usuarios['aee1'], 'Criação inicial do PEI.'),
                    (PEI.Situacao.RASCUNHO, PEI.Situacao.EM_ANALISE, usuarios['aee1'], 'Encaminhado para análise da coordenação.'),
                    (PEI.Situacao.EM_ANALISE, PEI.Situacao.APROVADO, usuarios['coord1'], 'Plano adequado às necessidades da estudante.'),
                ],
            ),
            (
                '2026002', '2026.1', 1, PEI.Situacao.EM_ANALISE,
                'Melhorar foco e gerenciamento do tempo em tarefas longas.',
                'Dividir avaliações em etapas menores e permitir pausas breves supervisionadas.',
                [
                    ('', PEI.Situacao.RASCUNHO, usuarios['aee1'], 'Rascunho elaborado com base na escuta inicial.'),
                    (PEI.Situacao.RASCUNHO, PEI.Situacao.EM_ANALISE, usuarios['aee1'], 'Enviado para validação.'),
                ],
            ),
            (
                '2026003', '2026.1', 1, PEI.Situacao.RASCUNHO,
                'Garantir acesso pleno a materiais gráficos e digitais.',
                'Material impresso em fonte ampliada (18pt) e alto contraste.',
                [
                    ('', PEI.Situacao.RASCUNHO, usuarios['aee1'], 'Elaboração em andamento.'),
                ],
            ),
            (
                '2026004', '2026.1', 1, PEI.Situacao.DEVOLVIDO,
                'Fortalecer compreensão de comandos escritos em avaliações técnicas.',
                'Apoio visual em slides e revisão prévia de termos técnicos.',
                [
                    ('', PEI.Situacao.RASCUNHO, usuarios['aee1'], 'Rascunho inicial.'),
                    (PEI.Situacao.RASCUNHO, PEI.Situacao.EM_ANALISE, usuarios['aee1'], 'Enviado para análise.'),
                    (PEI.Situacao.EM_ANALISE, PEI.Situacao.DEVOLVIDO, usuarios['coord1'], 'Detalhar melhor as estratégias para aulas práticas de laboratório.'),
                ],
            ),
        ]

        for matricula, periodo, versao, situacao, objetivos, adaptacoes, historicos in dados_peis:
            pei, created = PEI.objects.get_or_create(
                estudante=estudantes[matricula],
                periodo=periodo,
                versao=versao,
                defaults={
                    'objetivos': objetivos,
                    'adaptacoes': adaptacoes,
                    'situacao': situacao,
                    'autor': usuarios['aee1'],
                },
            )
            if created:
                for sit_ant, sit_nova, user, just in historicos:
                    HistoricoPEI.objects.create(
                        pei=pei,
                        situacao_anterior=sit_ant,
                        situacao_nova=sit_nova,
                        usuario=user,
                        justificativa=just,
                    )

        # 5. Acompanhamentos de exemplo (com observação sigilosa para testar sigilo)
        Acompanhamento.objects.get_or_create(
            estudante=estudantes['2026001'],
            data=date(2026, 3, 10),
            autor=usuarios['aee1'],
            defaults={
                'orientacao_pedagogica': 'Antecipar o roteiro da aula prática com 24h de antecedência.',
                'observacao_sigilosa': 'Família relatou ajuste recente na rotina de sono; acompanhar cansaço nas aulas da tarde.',
            },
        )
        Acompanhamento.objects.get_or_create(
            estudante=estudantes['2026002'],
            data=date(2026, 3, 12),
            autor=usuarios['aee1'],
            defaults={
                'orientacao_pedagogica': 'Combinar checklist de entregas semanais no início de cada módulo.',
                'observacao_sigilosa': 'Informação restrita à equipe AEE e coordenação.',
            },
        )

        self.stdout.write(self.style.SUCCESS(
            'Dados populados com sucesso: 3 grupos, 4 usuários (senha: prova123), '
            '5 estudantes (1 inativo, prof1 vinculado apenas a 2026001), PEIs e acompanhamentos.'
        ))