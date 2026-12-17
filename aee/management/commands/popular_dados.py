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

       
        grupos = {}
        for nome in ['equipe_aee', 'coordenacao_aee', 'docente']:
            grupo, _ = Group.objects.get_or_create(name=nome)
            grupos[nome] = grupo

        
        dados_usuarios = [
            ('aee1', 'aee1@ifrn.edu.br', 'equipe_aee', 'Ana', 'AEE'),
            ('coord1', 'coord1@ifrn.edu.br', 'coordenacao_aee', 'Carlos', 'Coordenação'),
            ('prof1', 'prof1@ifrn.edu.br', 'docente', 'Paulo', 'Docente'),
            ('prof2', 'prof2@ifrn.edu.br', 'docente', 'Paula', 'Docente'),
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

        dados_estudantes = [
            ('20261014010001', 'Ana Beatriz Souza', date(2007, 4, 12), 'Técnico em Informática', 'TEA', True, True),
            ('20261014010002', 'Lucas Gabriel Oliveira', date(2006, 9, 25), 'Técnico em Edificações', 'TDAH', True, False),
            ('20261014010003', 'Mariana Costa Lima', date(2008, 1, 18), 'Técnico em Meio Ambiente', 'Baixa visão', True, False),
            ('20261014010004', 'Pedro Henrique Alves', date(2007, 7, 30), 'Técnico em Informática', 'Deficiência auditiva', True, False),
            ('20251014010005', 'João Victor Santos', date(2005, 11, 5), 'Técnico em Mecatrônica', 'Dislexia', False, False),
            ('20261014010006', 'Camila Ferreira Rocha', date(2007, 2, 14), 'ADS', 'TEA', True, False),
            ('20261014010007', 'Rafael Mendonça Duarte', date(2006, 6, 3), 'Técnico em Edificações', 'TDAH', True, False),
            ('20261014010008', 'Beatriz Nogueira Silva', date(2008, 8, 22), 'Técnico em Informática', 'Dislexia', True, False),
            ('20261014010009', 'Gustavo Pereira Barros', date(2007, 10, 11), 'Técnico em Mecatrônica', 'Deficiência física', True, False),
            ('20261014010010', 'Larissa Azevedo Monteiro', date(2008, 3, 27), 'Técnico em Meio Ambiente', 'Baixa visão', True, False),
            ('20261014010011', 'Thiago Ribeiro Fernandes', date(2006, 12, 19), 'ADS', 'TEA', True, False),
            ('20261014010012', 'Sofia Carvalho Gomes', date(2007, 5, 9), 'Técnico em Informática', 'Deficiência auditiva', True, False),
        ]

        estudantes = {}
        for matricula, nome, data_nasc, curso, necessidade, ativo, vincular_prof1 in dados_estudantes:
            estudante, _ = Estudante.objects.get_or_create(
                matricula=matricula,
                defaults={
                    'nome': nome,
                    'data_nascimento': data_nasc,
                    'curso': curso,
                    'necessidade': necessidade,
                    'ativo': ativo,
                },
            )
            if vincular_prof1:
                estudante.docentes.add(usuarios['prof1'])
            estudantes[matricula] = estudante

        
        dados_peis = [
            (
                '20261014010001', '2026.1', 1, PEI.Situacao.APROVADO,
                'Ampliar autonomia em atividades avaliativas e organização de rotina.',
                'Tempo adicional de 25%, enunciados objetivos e sala com menor estímulo sonoro.',
                [
                    ('', PEI.Situacao.RASCUNHO, usuarios['aee1'], 'Criação inicial do PEI.'),
                    (PEI.Situacao.RASCUNHO, PEI.Situacao.EM_ANALISE, usuarios['aee1'], 'Encaminhado para análise da coordenação.'),
                    (PEI.Situacao.EM_ANALISE, PEI.Situacao.APROVADO, usuarios['coord1'], 'Plano adequado às necessidades da estudante.'),
                ],
            ),
            (
                '20261014010002', '2026.1', 1, PEI.Situacao.EM_ANALISE,
                'Melhorar foco e gerenciamento do tempo em tarefas longas.',
                'Dividir avaliações em etapas menores e permitir pausas breves supervisionadas.',
                [
                    ('', PEI.Situacao.RASCUNHO, usuarios['aee1'], 'Rascunho elaborado com base na escuta inicial.'),
                    (PEI.Situacao.RASCUNHO, PEI.Situacao.EM_ANALISE, usuarios['aee1'], 'Enviado para validação.'),
                ],
            ),
            (
                '20261014010003', '2026.1', 1, PEI.Situacao.RASCUNHO,
                'Garantir acesso pleno a materiais gráficos e digitais.',
                'Material impresso em fonte ampliada (18pt) e alto contraste.',
                [
                    ('', PEI.Situacao.RASCUNHO, usuarios['aee1'], 'Elaboração em andamento.'),
                ],
            ),
            (
                '20261014010004', '2026.1', 1, PEI.Situacao.DEVOLVIDO,
                'Fortalecer compreensão de comandos escritos em avaliações técnicas.',
                'Apoio visual em slides e revisão prévia de termos técnicos.',
                [
                    ('', PEI.Situacao.RASCUNHO, usuarios['aee1'], 'Rascunho inicial.'),
                    (PEI.Situacao.RASCUNHO, PEI.Situacao.EM_ANALISE, usuarios['aee1'], 'Enviado para análise.'),
                    (PEI.Situacao.EM_ANALISE, PEI.Situacao.DEVOLVIDO, usuarios['coord1'], 'Detalhar melhor as estratégias para aulas práticas.'),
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

        Acompanhamento.objects.get_or_create(
            estudante=estudantes['20261014010001'],
            data=date(2026, 3, 10),
            autor=usuarios['aee1'],
            defaults={
                'orientacao_pedagogica': 'Antecipar o roteiro da aula prática com 24h de antecedência.',
                'observacao_sigilosa': 'Família relatou ajuste recente na rotina de sono; acompanhar cansaço nas aulas da tarde.',
            },
        )
        Acompanhamento.objects.get_or_create(
            estudante=estudantes['20261014010002'],
            data=date(2026, 3, 12),
            autor=usuarios['aee1'],
            defaults={
                'orientacao_pedagogica': 'Combinar checklist de entregas semanais no início de cada módulo.',
                'observacao_sigilosa': 'Informação restrita à equipe AEE e coordenação.',
            },
        )

        self.stdout.write(self.style.SUCCESS(
            'Dados populados com sucesso: 3 grupos, 4 usuários (senha: prova123), '
            '12 estudantes (11 ativos, 1 inativo, prof1 vinculado apenas a 20261014010001).'
        ))