from django import forms
from .models import ProjectStatus, ProjectType, Employee

class LoginForm(forms.Form):
    username = forms.CharField(label='Логин', max_length=50)
    password = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput
    )
    
class ProjectForm(forms.Form):
    name = forms.CharField(
        label='Название проекта',
        max_length=255
    )

    code = forms.CharField(
        label='Код проекта',
        max_length=50,
        required=False
    )

    status = forms.ModelChoiceField(
        label='Статус',
        queryset=ProjectStatus.objects.all(),
        required=False
    )

    type = forms.ModelChoiceField(
        label='Тип проекта',
        queryset=ProjectType.objects.all(),
        required=False
    )

    manager = forms.ModelChoiceField(
        label='Руководитель проекта',
        queryset=Employee.objects.all(),
        required=False
    )

    budget = forms.DecimalField(
        label='Бюджет',
        required=False,
        max_digits=15,
        decimal_places=2
    )

    start_date = forms.DateField(
        label='Дата начала',
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'})
    )

    end_date = forms.DateField(
        label='Дата окончания',
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'})
    )

    description = forms.CharField(
        label='Описание',
        required=False,
        widget=forms.Textarea(attrs={'rows': 4})
    )
