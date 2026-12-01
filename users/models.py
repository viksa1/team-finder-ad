import uuid

from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.db import models
from django.db.models.functions import Lower

from .avatars import generate_avatar


class UserManager(BaseUserManager):
    """Менеджер пользователей, где логином служит email.

    Создаёт обычных пользователей и суперпользователей, нормализует email
    и хеширует пароль. Уникальность email (без учёта регистра) гарантирует
    ограничение ``unique_user_email_ci`` в базе данных.
    """

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("Email обязателен")
        user = self.model(email=self.normalize_email(email), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("name", "Admin")
        extra_fields.setdefault("surname", "Admin")
        return self._create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Модель пользователя, авторизующегося по email.

    Из ``AbstractBaseUser`` наследуются поля ``password`` и ``last_login``,
    из ``PermissionsMixin`` — права доступа. Email и телефон уникальны
    на уровне базы данных. Если аватар не загружен, при сохранении
    генерируется аватар с первой буквой имени.
    """

    email = models.EmailField(
        "Email",
        unique=True,
        error_messages={"unique": "Пользователь с таким email уже существует."},
    )
    name = models.CharField("Имя", max_length=124)
    surname = models.CharField("Фамилия", max_length=124)
    avatar = models.ImageField("Аватар", upload_to="avatars/")
    phone = models.CharField(
        "Телефон",
        max_length=12,
        unique=True,
        null=True,
        blank=True,
        error_messages={
            "unique": "Пользователь с таким номером телефона уже существует."
        },
    )
    github_url = models.URLField("Ссылка на GitHub", blank=True)
    about = models.CharField("О себе", max_length=256, blank=True)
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
                Lower("email"),
                name="unique_user_email_ci",
                violation_error_message="Пользователь с таким email уже существует.",
            ),
        ]

    def __str__(self):
        return f"{self.name} {self.surname} <{self.email}>"

    def save(self, *args, **kwargs):
        if not self.avatar:
            self.avatar.save(
                f"avatar_{uuid.uuid4()}.png", generate_avatar(self.name), save=False
            )
        super().save(*args, **kwargs)
