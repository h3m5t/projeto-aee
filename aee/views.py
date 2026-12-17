from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import DevolucaoPEIForm, EstudanteForm, PEIForm
from .models import Estudante, HistoricoPEI, PEI

GRUPO_EQUIPE_AEE = 'equipe_aee'
GRUPO_COORDENACAO = 'coordenacao_aee'  # confira o nome exato em popular_dados.py


def _no_grupo(user, nome_grupo):
    return user.groups.filter(name=nome_grupo).exists()


def requer_equipe_aee(view_func):
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not _no_grupo(request.user, GRUPO_EQUIPE_AEE):
            raise PermissionDenied('Acesso restrito aos membros da equipe AEE.')
        return view_func(request, *args, **kwargs)

    return wrapper


def requer_coordenacao(view_func):
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not _no_grupo(request.user, GRUPO_COORDENACAO):
            raise PermissionDenied('Acesso restrito aos membros da coordenação.')
        return view_func(request, *args, **kwargs)

    return wrapper


def requer_equipe_ou_coordenacao(view_func):
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not (
            _no_grupo(request.user, GRUPO_EQUIPE_AEE)
            or _no_grupo(request.user, GRUPO_COORDENACAO)
        ):
            raise PermissionDenied('Acesso restrito à equipe AEE e à coordenação.')
        return view_func(request, *args, **kwargs)

    return wrapper


@login_required
def inicio(request):
    eh_equipe_aee = _no_grupo(request.user, GRUPO_EQUIPE_AEE)
    eh_coordenacao = _no_grupo(request.user, GRUPO_COORDENACAO)
    grupos = list(request.user.groups.values_list('name', flat=True))
    return render(request, 'aee/inicio.html', {
        'eh_equipe_aee': eh_equipe_aee,
        'eh_coordenacao': eh_coordenacao,
        'grupos': grupos,
    })


@requer_equipe_aee
def estudante_listar(request):
    busca = request.GET.get('busca', '').strip()
    necessidade = request.GET.get('necessidade', '').strip()
    status = request.GET.get('status', 'ativos').strip()

    estudantes = Estudante.objects.prefetch_related('docentes').all()

    if status == 'inativos':
        estudantes = estudantes.filter(ativo=False)
    elif status == 'todos':
        pass
    else:
        status = 'ativos'
        estudantes = estudantes.filter(ativo=True)

    if busca:
        estudantes = estudantes.filter(
            Q(nome__icontains=busca) | Q(matricula__icontains=busca)
        )

    if necessidade:
        estudantes = estudantes.filter(necessidade__icontains=necessidade)

    paginator = Paginator(estudantes, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    params = request.GET.copy()
    params.pop('page', None)

    necessidades = (
        Estudante.objects.order_by('necessidade')
        .values_list('necessidade', flat=True)
        .distinct()
    )

    contexto = {
        'page_obj': page_obj,
        'busca': busca,
        'necessidade': necessidade,
        'status': status,
        'necessidades': necessidades,
        'querystring': params.urlencode(),
        'total_ativos': Estudante.objects.filter(ativo=True).count(),
        'total_inativos': Estudante.objects.filter(ativo=False).count(),
    }
    return render(request, 'aee/estudante_lista.html', contexto)


@requer_equipe_aee
def estudante_criar(request):
    if request.method == 'POST':
        form = EstudanteForm(request.POST)
        if form.is_valid():
            estudante = form.save()
            messages.success(request, f'Estudante "{estudante.nome}" cadastrado com sucesso.')
            return redirect('estudante_listar')
    else:
        form = EstudanteForm()

    return render(request, 'aee/estudante_form.html', {
        'form': form,
        'titulo': 'Cadastrar estudante',
        'editando': False,
    })


@requer_equipe_aee
def estudante_editar(request, matricula):
    estudante = get_object_or_404(Estudante, matricula=matricula)

    if request.method == 'POST':
        form = EstudanteForm(request.POST, instance=estudante)
        if form.is_valid():
            estudante = form.save()
            messages.success(request, f'Dados de "{estudante.nome}" atualizados com sucesso.')
            return redirect('estudante_listar')
    else:
        form = EstudanteForm(instance=estudante)

    return render(request, 'aee/estudante_form.html', {
        'form': form,
        'estudante': estudante,
        'titulo': f'Editar estudante: {estudante.nome}',
        'editando': True,
    })


@requer_equipe_aee
@require_POST
def estudante_inativar(request, matricula):
    estudante = get_object_or_404(Estudante, matricula=matricula)
    if estudante.ativo:
        estudante.ativo = False
        estudante.save(update_fields=['ativo'])
        messages.info(request, f'Estudante "{estudante.nome}" inativado (registro preservado).')
    return redirect('estudante_listar')


@requer_equipe_aee
@require_POST
def estudante_reativar(request, matricula):
    estudante = get_object_or_404(Estudante, matricula=matricula)
    if not estudante.ativo:
        estudante.ativo = True
        estudante.save(update_fields=['ativo'])
        messages.success(request, f'Estudante "{estudante.nome}" reativado com sucesso.')
    return redirect('estudante_listar')


@requer_equipe_ou_coordenacao
def pei_listar(request):
    busca = request.GET.get('busca', '').strip()
    situacao = request.GET.get('situacao', '').strip()

    peis = PEI.objects.select_related('estudante', 'autor').all()

    if busca:
        peis = peis.filter(
            Q(estudante__nome__icontains=busca)
            | Q(estudante__matricula__icontains=busca)
            | Q(periodo__icontains=busca)
        )

    if situacao in dict(PEI.Situacao.choices):
        peis = peis.filter(situacao=situacao)
    else:
        situacao = ''

    paginator = Paginator(peis, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    params = request.GET.copy()
    params.pop('page', None)

    return render(request, 'aee/pei_lista.html', {
        'page_obj': page_obj,
        'busca': busca,
        'situacao': situacao,
        'situacoes': PEI.Situacao.choices,
        'querystring': params.urlencode(),
        'eh_equipe_aee': _no_grupo(request.user, GRUPO_EQUIPE_AEE),
        'eh_coordenacao': _no_grupo(request.user, GRUPO_COORDENACAO),
    })


@requer_equipe_aee
def pei_criar(request):
    if request.method == 'POST':
        form = PEIForm(request.POST)
        if form.is_valid():
            pei = form.save(commit=False)
            pei.autor = request.user
            pei.situacao = PEI.Situacao.RASCUNHO
            pei.versao = 1
            try:
                with transaction.atomic():
                    pei.full_clean()
                    pei.save()
                    HistoricoPEI.objects.create(
                        pei=pei,
                        situacao_anterior='',
                        situacao_nova=PEI.Situacao.RASCUNHO,
                        usuario=request.user,
                    )
            except ValidationError as exc:
                form.add_error(None, exc.messages[0])
            except IntegrityError:
                form.add_error(None, 'Já existe um PEI para este estudante neste período.')
            else:
                messages.success(request, f'PEI criado em rascunho (v{pei.versao}).')
                return redirect('pei_detalhe', pk=pei.pk)
    else:
        form = PEIForm()

    return render(request, 'aee/pei_form.html', {
        'form': form,
        'titulo': 'Criar PEI',
        'editando': False,
    })


@requer_equipe_ou_coordenacao
def pei_detalhe(request, pk):
    pei = get_object_or_404(
        PEI.objects.select_related('estudante', 'autor'),
        pk=pk,
    )
    versoes = PEI.objects.filter(
        estudante=pei.estudante,
        periodo=pei.periodo,
    ).order_by('-versao')
    tem_versao_aberta = versoes.exclude(situacao=PEI.Situacao.APROVADO).exists()
    historico = pei.historico.select_related('usuario').all()

    eh_equipe_aee = _no_grupo(request.user, GRUPO_EQUIPE_AEE)
    eh_coordenacao = _no_grupo(request.user, GRUPO_COORDENACAO)

    return render(request, 'aee/pei_detalhe.html', {
        'pei': pei,
        'versoes': versoes,
        'historico': historico,
        'eh_equipe_aee': eh_equipe_aee,
        'eh_coordenacao': eh_coordenacao,
        'pode_editar': eh_equipe_aee and pei.situacao in (
            PEI.Situacao.RASCUNHO,
            PEI.Situacao.DEVOLVIDO,
        ),
        'pode_enviar': eh_equipe_aee and pei.situacao in (
            PEI.Situacao.RASCUNHO,
            PEI.Situacao.DEVOLVIDO,
        ),
        'pode_analisar': eh_coordenacao and pei.situacao == PEI.Situacao.EM_ANALISE,
        'pode_nova_versao': (
            eh_equipe_aee
            and pei.situacao == PEI.Situacao.APROVADO
            and not tem_versao_aberta
        ),
        'form_devolucao': DevolucaoPEIForm(),
    })


@requer_equipe_aee
def pei_editar(request, pk):
    pei = get_object_or_404(PEI, pk=pk)

    if pei.situacao not in (PEI.Situacao.RASCUNHO, PEI.Situacao.DEVOLVIDO):
        messages.error(request, 'Este PEI não pode ser editado na situação atual.')
        return redirect('pei_detalhe', pk=pei.pk)

    if request.method == 'POST':
        form = PEIForm(request.POST, instance=pei)
        if form.is_valid():
            try:
                pei = form.save()
            except ValidationError as exc:
                form.add_error(None, exc.messages[0])
            else:
                messages.success(request, f'PEI (v{pei.versao}) atualizado com sucesso.')
                return redirect('pei_detalhe', pk=pei.pk)
    else:
        form = PEIForm(instance=pei)

    return render(request, 'aee/pei_form.html', {
        'form': form,
        'pei': pei,
        'titulo': f'Editar PEI: {pei.estudante.nome} ({pei.periodo} - v{pei.versao})',
        'editando': True,
    })


@requer_equipe_aee
@require_POST
def pei_enviar_analise(request, pk):
    pei = get_object_or_404(PEI, pk=pk)
    try:
        pei.enviar_para_analise(request.user)
        messages.success(request, 'PEI enviado para análise da coordenação.')
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
    return redirect('pei_detalhe', pk=pei.pk)


@requer_coordenacao
@require_POST
def pei_aprovar(request, pk):
    pei = get_object_or_404(PEI, pk=pk)
    try:
        pei.aprovar(request.user)
        messages.success(request, f'PEI (v{pei.versao}) aprovado com sucesso.')
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
    return redirect('pei_detalhe', pk=pei.pk)


@requer_coordenacao
@require_POST
def pei_devolver(request, pk):
    pei = get_object_or_404(PEI, pk=pk)
    form = DevolucaoPEIForm(request.POST)
    if not form.is_valid():
        messages.error(request, form.errors['justificativa'][0])
        return redirect('pei_detalhe', pk=pei.pk)
    try:
        pei.devolver(request.user, form.cleaned_data['justificativa'])
        messages.warning(request, f'PEI (v{pei.versao}) devolvido com justificativa.')
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
    return redirect('pei_detalhe', pk=pei.pk)


@requer_equipe_aee
@require_POST
def pei_nova_versao(request, pk):
    pei = get_object_or_404(PEI, pk=pk)
    try:
        novo = pei.criar_nova_versao(request.user)
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
        return redirect('pei_detalhe', pk=pei.pk)
    except IntegrityError:
        messages.error(request, 'Já existe uma versão em andamento para este estudante e período.')
        return redirect('pei_detalhe', pk=pei.pk)

    messages.success(
        request,
        f'Nova versão (v{novo.versao}) criada em rascunho. A versão v{pei.versao} foi preservada.',
    )
    return redirect('pei_editar', pk=novo.pk)