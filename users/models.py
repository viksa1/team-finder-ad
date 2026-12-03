import uuid

from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.db import models

from .avatars import generate_avatar
from .constants import (
    USER_ABOUT_MAX_LENGTH,
    USER_AVATAR_UPLOAD_TO,
    USER_NAME_MAX_LENGTH,
    USER_PHONE_MAX_LENGTH,
    USER_SURNAME_MAX_LENGTH,
)


class UserManager(BaseUserManager):
    """Менеджер пользователей, где логином служит email.

    Создаёт обычных пользователей и суперпользователей, нормализует email
    и хеширует пароль.
    """

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        """Создаёт и сохраняет пользователя.

        Args:
            email (str): Email пользователя.
            password (str): Пароль в открытом виде (хешируется).
            **extra_fields: Дополнительные поля модели.

        Returns:
            User: Созданный пользователь.

        Raises:
            ValueError: Если email не указан.
        """
        if not email:
            raise ValueError("Email обязателен")
        user = self.model(email=self.normalize_email(email).lower(), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        """Создаёт обычного пользователя.

        Args:
            email (str): Email пользователя.
            password (str, optional): Пароль. По умолчанию None.
            **extra_fields: Дополнительные поля модели.

        Returns:
            User: Созданный пользователь.
        """
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        """Создаёт суперпользователя.

        Args:
            email (str): Email суперпользователя.
            password (str, optional): Пароль. По умолчанию None.
            **extra_fields: Дополнительные поля модели.

        Returns:
            User: Созданный суперпользователь.
        """
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("name", "Admin")
        extra_fields.setdefault("surname", "Admin")
        return self._create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Пользователь, авторизующийся по email.

    Attributes:
        email (str): Email, он же логин.
        name (str): Имя.
        surname (str): Фамилия.
        avatar (ImageFieldFile): Аватар.
        phone (str): Телефон в формате +7XXXXXXXXXX; пустая строка,
            если не указан.
        github_url (str): Ссылка на профиль GitHub.
        about (str): Краткая информация о себе.
        is_active (bool): Может ли пользователь входить в систему.
        is_staff (bool): Есть ли доступ в админ-панель.
    """

    email = models.EmailField(
        "Email",
        unique=True,
        error_messages={"unique": "Пользователь с таким email уже существует."},
    )
    name = models.CharField("Имя", max_length=USER_NAME_MAX_LENGTH)
    surname = models.CharField("Фамилия", max_length=USER_SURNAME_MAX_LENGTH)
    avatar = models.ImageField("Аватар", upload_to=USER_AVATAR_UPLOAD_TO)
    phone = models.CharField(
        "Телефон", max_length=USER_PHONE_MAX_LENGTH, blank=True, default=""
    )
    github_url = models.URLField("Ссылка на GitHub", blank=True)
    about = models.CharField("О себе", max_length=USER_ABOUT_MAX_LENGTH, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                fields=["phone"],
                condition=~models.Q(phone=""),
                name="unique_user_phone_not_empty",
                violation_error_message=(
                    "Пользователь с таким номером телефона уже существует."
                ),
            ),
        ]

    def __str__(self):
        return f"{self.name} {self.surname} <{self.email}>"

    def clean(self):
        super().clean()
        self.email = self.email.lower()

    def save(self, *args, **kwargs):
        """Сохраняет пользователя, создавая аватар, если он не загружен.

        Args:
            *args: Позиционные аргументы ``Model.save``.
            **kwargs: Именованные аргументы ``Model.save``.
        """
        if not self.avatar:
            self.avatar.save(
                f"avatar_{uuid.uuid4()}.png", generate_avatar(self.name), save=False
            )
        super().save(*args, **kwargs)
