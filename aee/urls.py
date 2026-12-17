from django.urls import path
from . import views

urlpatterns = [
    path('', views.inicio, name='inicio'),
    path('estudantes/', views.estudante_listar, name='estudante_listar'),
    path('estudantes/novo/', views.estudante_criar, name='estudante_criar'),
    path('estudantes/<str:matricula>/editar/', views.estudante_editar, name='estudante_editar'),
    path('estudantes/<str:matricula>/inativar/', views.estudante_inativar, name='estudante_inativar'),
    path('estudantes/<str:matricula>/reativar/', views.estudante_reativar, name='estudante_reativar'),

    path('peis/', views.pei_listar, name='pei_listar'),
    path('peis/novo/', views.pei_criar, name='pei_criar'),
    path('peis/<int:pk>/', views.pei_detalhe, name='pei_detalhe'),
    path('peis/<int:pk>/editar/', views.pei_editar, name='pei_editar'),
    path('peis/<int:pk>/enviar/', views.pei_enviar_analise, name='pei_enviar_analise'),
    path('peis/<int:pk>/aprovar/', views.pei_aprovar, name='pei_aprovar'),
    path('peis/<int:pk>/devolver/', views.pei_devolver, name='pei_devolver'),
    path('peis/<int:pk>/nova-versao/', views.pei_nova_versao, name='pei_nova_versao'),
]