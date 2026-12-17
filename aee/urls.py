from django.urls import path
from . import views

urlpatterns = [
    path('', views.inicio, name='inicio'),
    path('estudantes/', views.estudante_listar, name='estudante_listar'),
    path('estudantes/novo/', views.estudante_criar, name='estudante_criar'),
    path('estudantes/<str:matricula>/editar/', views.estudante_editar, name='estudante_editar'),
    path('estudantes/<str:matricula>/inativar/', views.estudante_inativar, name='estudante_inativar'),
    path('estudantes/<str:matricula>/reativar/', views.estudante_reativar, name='estudante_reativar'),
]