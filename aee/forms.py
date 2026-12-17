import re
from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import Estudante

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