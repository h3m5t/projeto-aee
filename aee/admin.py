from django.contrib import admin, messages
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
    search_fields = ('estudante__matricula', 'estudante__nome', 'periodo')

    def has_change_permission(self, request, obj=None):
        if obj is not None and obj.situacao == PEI.Situacao.APROVADO:
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if obj is not None and obj.situacao == PEI.Situacao.APROVADO:
            return False
        return super().has_delete_permission(request, obj)

    def delete_queryset(self, request, queryset):
        aprovados = queryset.filter(situacao=PEI.Situacao.APROVADO).count()
        permitidos = queryset.exclude(situacao=PEI.Situacao.APROVADO)
        if permitidos.exists():
            permitidos.delete()
        if aprovados:
            self.message_user(
                request,
                f'{aprovados} PEI(s) aprovado(s) não foram excluído(s).',
                level=messages.WARNING,
            )


@admin.register(HistoricoPEI)
class HistoricoPEIAdmin(admin.ModelAdmin):
    list_display = ('pei', 'situacao_anterior', 'situacao_nova', 'usuario', 'data_hora')
    list_filter = ('situacao_nova',)
    search_fields = ('pei__estudante__matricula', 'pei__estudante__nome', 'justificativa')
    readonly_fields = ('data_hora',)


@admin.register(Acompanhamento)
class AcompanhamentoAdmin(admin.ModelAdmin):
    list_display = ('estudante', 'data', 'autor')
    list_filter = ('data',)
    search_fields = ('estudante__matricula', 'estudante__nome', 'orientacao_pedagogica')