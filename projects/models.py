from django.conf import settings
from django.db import IntegrityError, models, transaction
from django.db.models.functions import Lower


class SkillManager(models.Manager):
    """Менеджер навыков.

    Отвечает за получение и создание навыков без дубликатов:
    названия сравниваются без учёта регистра. Окончательную гарантию
    уникальности даёт ограничение ``unique_skill_name_ci`` в базе данных.
    """

    def get_or_create_by_name(self, name):
        """Возвращает пару ``(навык, создан_ли)`` для переданного названия.

        Поиск ведётся без учёта регистра. Если параллельный запрос успел
        создать такой же навык, база данных отклонит дубликат, и мы
        вернём уже существующую запись.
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
    """Навык, который может требоваться для участия в проекте.

    Название навыка уникально без учёта регистра (ограничение в БД).
    """

    name = models.CharField("Название", max_length=124)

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

    Хранит описание, ссылку на GitHub, статус (открыт/закрыт), автора,
    список участников и набор необходимых навыков.
    """

    class Status(models.TextChoices):
        """Статус проекта: открыт для вступления или закрыт."""

        OPEN = "open", "Open"
        CLOSED = "closed", "Closed"

    name = models.CharField("Название", max_length=200)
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
        "Статус", max_length=6, choices=Status.choices, default=Status.OPEN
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
