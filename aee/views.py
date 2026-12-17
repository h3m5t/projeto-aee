from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import EstudanteForm
from .models import Estudante


def requer_equipe_aee(view_func):
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.groups.filter(name='equipe_aee').exists():
            raise PermissionDenied('Acesso restrito aos membros da equipe AEE.')
        return view_func(request, *args, **kwargs)

    return wrapper


@login_required
def inicio(request):
    eh_equipe_aee = request.user.groups.filter(name='equipe_aee').exists()
    grupos = list(request.user.groups.values_list('name', flat=True))
    return render(request, 'aee/inicio.html', {
        'eh_equipe_aee': eh_equipe_aee,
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
