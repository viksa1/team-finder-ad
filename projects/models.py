from django.conf import settings
from django.db import IntegrityError, models, transaction
from django.db.models.functions import Lower

from .constants import (
    PROJECT_NAME_MAX_LENGTH,
    PROJECT_STATUS_MAX_LENGTH,
    SKILL_NAME_MAX_LENGTH,
)


class SkillManager(models.Manager):
    """Менеджер навыков, не допускающий дубликатов.

    Названия навыков сравниваются без учёта регистра. Уникальность гарантирует
    ограничение ``unique_skill_name_ci`` в БД.
    """

    def get_or_create_by_name(self, name):
        """Возвращает навык по названию, создавая его при необходимости.

        Если параллельный запрос успел создать такой же навык, БД отклонит дубликат,
        и будет возвращена уже существующая запись.

        Args:
            name (str): Название навыка.

        Returns:
            tuple[Skill, bool]: Навык и признак того, что он был создан.
        """
        skill = self.filter(name__iexact=name).first()
        if skill is not None:
            return skill, False
        try:
            with transaction.atomic():
                return self.create(name=name), True
        except IntegrityError:
            return self.get(name__iexact=name), False


class Skill(models.Model):
    """Навык, который требуется для участия в проекте.

    Attributes:
        name (str): Название навыка.
    """

    name = models.CharField("Название", max_length=SKILL_NAME_MAX_LENGTH)

    objects = SkillManager()

    class Meta:
        verbose_name = "Навык"
        verbose_name_plural = "Навыки"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(Lower("name"), name="unique_skill_name_ci"),
        ]

    def __str__(self):
        return self.name


class Project(models.Model):
    """Проект, в который автор ищет участников.

    Attributes:
        name (str): Название проекта.
        description (str): Описание проекта.
        owner (User): Автор проекта.
        created_at (datetime): Дата и время создания.
        github_url (str): Ссылка на репозиторий GitHub.
        status (str): Статус проекта, значение из ``Project.Status``.
        participants (QuerySet): Участники проекта.
        skills (QuerySet): Навыки, необходимые для участия.
    """

    class Status(models.TextChoices):
        """Статус проекта.

        Attributes:
            OPEN: Проект открыт для вступления.
            CLOSED: Проект закрыт.
        """

        OPEN = "open", "Open"
        CLOSED = "closed", "Closed"

    name = models.CharField("Название", max_length=PROJECT_NAME_MAX_LENGTH)
    description = models.TextField("Описание", blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="owned_projects",
        verbose_name="Автор",
    )
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)
    github_url = models.URLField("Ссылка на GitHub", blank=True)
    status = models.CharField(
        "Статус",
        max_length=PROJECT_STATUS_MAX_LENGTH,
        choices=Status.choices,
        default=Status.OPEN,
    )
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="participated_projects",
        blank=True,
        verbose_name="Участники",
    )
    skills = models.ManyToManyField(
        Skill, related_name="projects", blank=True, verbose_name="Необходимые навыки"
    )

    class Meta:
        verbose_name = "Проект"
        verbose_name_plural = "Проекты"
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.name
