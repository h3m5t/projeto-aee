from django.contrib import admin
from .models import Estudante, PEI, HistoricoPEI, Acompanhamento


@admin.register(Estudante)
class EstudanteAdmin(admin.ModelAdmin):
    list_display = ('matricula', 'nome', 'curso', 'ativo')
    list_filter = ('ativo', 'curso')
    search_fields = ('matricula', 'nome', 'necessidade')
    filter_horizontal = ('docentes',)


@admin.register(PEI)
class PEIAdmin(admin.ModelAdmin):
    list_display = ('estudante', 'periodo', 'versao', 'situacao', 'autor')
    list_filter = ('situacao', 'periodo')
    search_fields = ('estudante__matricula', 'estudante__nome')


@admin.register(HistoricoPEI)
class HistoricoPEIAdmin(admin.ModelAdmin):
    list_display = ('pei', 'situacao_anterior', 'situacao_nova', 'usuario', 'data_hora')
    list_filter = ('situacao_nova',)
    readonly_fields = ('data_hora',)


@admin.register(Acompanhamento)
class AcompanhamentoAdmin(admin.ModelAdmin):
    list_display = ('estudante', 'data', 'autor')
    list_filter = ('data',)
    search_fields = ('estudante__matricula', 'estudante__nome', 'orientacao_pedagogica')
