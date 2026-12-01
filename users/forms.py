from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password

from .models import User
from .validators import normalize_phone, validate_github_url


class RegisterForm(forms.ModelForm):
    """
    Форма регистрации нового пользователя.
    Позволяет указать имя, фамилию, email и пароль.
    Проверяет уникальность email и соответствие пароля
    требованиям валидаторов Django.
    При сохранении хеширует пароль с помощью set_password().
    """

    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ["name", "surname", "email", "password"]

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Пользователь с таким email уже существует.")
        return email

    def clean_password(self):
        password = self.cleaned_data["password"]
        validate_password(password)
        return password

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    """
    Форма авторизации пользователя.

    Принимает email и пароль, проверяет их с помощью
    аутентификации Django.

    Атрибут request используется для передачи запроса
    в authenticate(), а атрибут user хранит найденного
    пользователя после успешной авторизации.
    """

    email = forms.EmailField(label="Email")
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)

    def __init__(self, *args, request=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.request = request
        self.user = None

    def clean(self):
        cleaned = super().clean()
        email = cleaned.get("email")
        password = cleaned.get("password")
        if email and password:
            self.user = authenticate(self.request, username=email, password=password)
            if self.user is None:
                raise forms.ValidationError("Неверный имейл или пароль")
        return cleaned


class ProfileEditForm(forms.ModelForm):
    """
    Форма редактирования профиля пользователя.

    Позволяет изменить имя, фамилию, аватар, информацию
    о себе, номер телефона и ссылку на GitHub.

    Выполняет проверку и нормализацию номера телефона,
    проверку уникальности телефона, валидацию ссылки
    на GitHub и ограничение длины описания до 256 символов.
    """

    avatar = forms.ImageField(label="Аватар", required=False)

    class Meta:
        model = User
        fields = ["name", "surname", "avatar", "about", "phone", "github_url"]
        widgets = {"about": forms.Textarea(attrs={"rows": 4, "maxlength": 256})}

    def clean_phone(self):
        phone = (self.cleaned_data.get("phone") or "").strip()
        if not phone:
            return None
        phone = normalize_phone(phone)
        if User.objects.filter(phone=phone).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError(
                "Пользователь с таким номером телефона уже существует."
            )
        return phone

    def clean_github_url(self):
        url = (self.cleaned_data.get("github_url") or "").strip()
        validate_github_url(url)
        return url

    def clean_about(self):
        about = self.cleaned_data.get("about", "")
        if len(about) > 256:
            raise forms.ValidationError("Не более 256 символов.")
        return about
