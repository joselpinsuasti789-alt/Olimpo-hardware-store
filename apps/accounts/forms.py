
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction

from .models import User, CustomerProfile


class CustomerRegistrationForm(UserCreationForm):

    first_name = forms.CharField(
        label="Nombre",
        max_length=150,
    )

    last_name = forms.CharField(
        label="Apellido",
        max_length=150,
    )

    email = forms.EmailField(
        label="Correo electrónico",
    )

    phone = forms.CharField(
        label="Teléfono",
        max_length=20,
        required=False,
    )

    address = forms.CharField(
        label="Dirección",
        required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
    )

    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["username"].label = "Nombre de usuario"
        self.fields["password1"].label = "Contraseña"
        self.fields["password2"].label = "Confirmar contraseña"

        for field in self.fields.values():
            field.widget.attrs.update({
                "class": "auth-input",
            })

    def save(self, commit=True):

        with transaction.atomic():

            user = super().save(commit=False)

            user.account_type = User.AccountType.CUSTOMER
            user.employee_role = ""

            if commit:
                user.save()

                CustomerProfile.objects.create(
                    user=user,
                    phone=self.cleaned_data["phone"],
                    address=self.cleaned_data["address"],
                )

            return user
