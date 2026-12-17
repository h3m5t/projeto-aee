import re
from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import Estudante, PEI

User = get_user_model()


class EstudanteForm(forms.ModelForm):
    class Meta:
        model = Estudante
        fields = [
            'matricula',
            'nome',
            'data_nascimento',
            'curso',
            'necessidade',
            'docentes',
        ]
        widgets = {
            'matricula': forms.TextInput(attrs={
                'class': 'form-control',
                'inputmode': 'numeric',
                'maxlength': '14',
                'pattern': r'\d{14}',
                'placeholder': 'Ex: 20261014010001',
            }),
            'nome': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nome completo do estudante',
            }),
            'data_nascimento': forms.DateInput(
                format='%Y-%m-%d',
                attrs={'type': 'date', 'class': 'form-control'},
            ),
            'curso': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: Técnico em Informática',
            }),
            'necessidade': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Ex: TEA, TDAH, Baixa visão',
            }),
            'docentes': forms.CheckboxSelectMultiple(),
        }
        help_texts = {
            'matricula': 'Informe exatamente 14 dígitos numéricos.',
            'docentes': 'Opcional: selecione os docentes vinculados a este estudante.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['docentes'].queryset = (
            User.objects.filter(groups__name='docente').order_by('first_name', 'username')
        )
        self.fields['docentes'].required = False
        self.fields['data_nascimento'].widget.attrs['max'] = timezone.localdate().isoformat()

        if self.instance and not self.instance._state.adding:
            self.fields['matricula'].disabled = True
            self.fields['matricula'].help_text = (
                'A matrícula é a chave primária e não pode ser alterada após o cadastro.'
            )

    def clean_matricula(self):
        matricula = (self.cleaned_data.get('matricula') or '').strip()
        if not re.fullmatch(r'\d{14}', matricula):
            raise ValidationError('A matrícula deve conter exatamente 14 dígitos numéricos.')
        if self.instance._state.adding and Estudante.objects.filter(matricula=matricula).exists():
            raise ValidationError('Já existe um estudante cadastrado com esta matrícula.')
        return matricula

    def clean_data_nascimento(self):
        data = self.cleaned_data.get('data_nascimento')
        if data and data > timezone.localdate():
            raise ValidationError('A data de nascimento não pode ser uma data futura.')
        return data


class PEIForm(forms.ModelForm):
    class Meta:
        model = PEI
        fields = [
            'estudante',
            'periodo',
            'objetivos',
            'adaptacoes',
        ]
        widgets = {
            'estudante': forms.Select(attrs={'class': 'form-select'}),
            'periodo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: 2026.2',
            }),
            'objetivos': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Descreva os objetivos educacionais do estudante.',
            }),
            'adaptacoes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Descreva as adaptações curriculares, metodológicas ou avaliativas.',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance._state.adding:
            self.fields['estudante'].queryset = (
                Estudante.objects.filter(ativo=True).order_by('nome')
            )
        else:
            self.fields['estudante'].queryset = Estudante.objects.all().order_by('nome')
            self.fields['estudante'].disabled = True
            self.fields['periodo'].disabled = True
            self.fields['estudante'].help_text = (
                'O estudante não pode ser alterado após a criação do PEI.'
            )
            self.fields['periodo'].help_text = (
                'O período não pode ser alterado após a criação do PEI.'
            )

    def clean_periodo(self):
        periodo = (self.cleaned_data.get('periodo') or '').strip()
        if not periodo:
            raise ValidationError('Informe o período do PEI.')
        return periodo

    def clean_objetivos(self):
        objetivos = (self.cleaned_data.get('objetivos') or '').strip()
        if not objetivos:
            raise ValidationError('Informe os objetivos do PEI.')
        return objetivos

    def clean_adaptacoes(self):
        adaptacoes = (self.cleaned_data.get('adaptacoes') or '').strip()
        if not adaptacoes:
            raise ValidationError('Informe as adaptações do PEI.')
        return adaptacoes


class DevolucaoPEIForm(forms.Form):
    justificativa = forms.CharField(
        label='Justificativa da devolução',
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Explique o que precisa ser ajustado antes do reenvio.',
        }),
        error_messages={'required': 'A justificativa é obrigatória para devolver o PEI.'},
    )

    def clean_justificativa(self):
        texto = (self.cleaned_data.get('justificativa') or '').strip()
        if not texto:
            raise ValidationError('A justificativa é obrigatória para devolver o PEI.')
        return texto