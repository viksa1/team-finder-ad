from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password

from .models import User
from .validators import normalize_phone, validate_github_url


class RegisterForm(forms.ModelForm):
    """Форма регистрации нового пользователя.

    Проверяет пароль валидаторами Django и хеширует его при сохранении.

    Attributes:
        password (CharField): Пароль в открытом виде.
    """

    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ["name", "surname", "email", "password"]

    def clean_password(self):
        """Проверяет пароль валидаторами Django.

        Returns:
            str: Допустимый пароль.

        Raises:
            ValidationError: Если пароль не проходит валидаторы.
        """
        password = self.cleaned_data["password"]
        validate_password(password)
        return password

    def save(self, commit=True):
        """Сохраняет пользователя, хеширует пароль.

        Args:
            commit (bool, optional): Сохранять ли объект в БД.
                По умолчанию True.

        Returns:
            User: Созданный пользователь.
        """
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    """Форма входа по email и паролю.

    Attributes:
        email (EmailField): Email пользователя.
        password (CharField): Пароль.
        request (HttpRequest): Запрос, передаваемый в ``authenticate``.
        user (User): Найденный пользователь после успешной проверки,
            иначе None.
    """

    email = forms.EmailField(label="Email")
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)

    def __init__(self, *args, request=None, **kwargs):
        """Создаёт форму входа.

        Args:
            *args: Позиционные аргументы ``forms.Form``.
            request (HttpRequest, optional): Текущий запрос.
                По умолчанию None.
            **kwargs: Именованные аргументы ``forms.Form``.
        """
        super().__init__(*args, **kwargs)
        self.request = request
        self.user = None

    def clean(self):
        """Аутентифицирует пользователя по введённым данным.

        Returns:
            dict: Очищенные данные формы.

        Raises:
            ValidationError: Если email или пароль неверны.
        """
        cleaned = super().clean()
        email = cleaned.get("email")
        password = cleaned.get("password")
        if email and password:
            self.user = authenticate(
                self.request, username=email.lower(), password=password
            )
            if self.user is None:
                raise forms.ValidationError("Неверный имейл или пароль")
        return cleaned


class ProfileEditForm(forms.ModelForm):
    """Форма редактирования профиля пользователя.

    Нормализует телефон и проверяет ссылку на GitHub. Уникальность
    телефона и длину описания обеспечивает модель User.

    Attributes:
        avatar (ImageField): Новый аватар; необязателен.
    """

    avatar = forms.ImageField(label="Аватар", required=False)

    class Meta:
        model = User
        fields = ["name", "surname", "avatar", "about", "phone", "github_url"]
        widgets = {"about": forms.Textarea(attrs={"rows": 4})}

    def clean_phone(self):
        """Проверяет и нормализует номер телефона.

        Returns:
            str: Номер в формате +7XXXXXXXXXX или пустая строка.

        Raises:
            ValidationError: Если номер имеет недопустимый формат.
        """
        phone = self.cleaned_data["phone"]
        return normalize_phone(phone) if phone else ""

    def clean_github_url(self):
        """Проверяет, что ссылка ведёт на GitHub.

        Returns:
            str: Проверенная ссылка на github без пробелов по краям.

        Raises:
            ValidationError: Если ссылка некорректна или ведёт не на GitHub.
        """
        url = (self.cleaned_data.get("github_url") or "").strip()
        validate_github_url(url)
        return url
