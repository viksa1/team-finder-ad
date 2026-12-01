from django.db import migrations, models
from django.db.models.functions import Lower


class Migration(migrations.Migration):
    """Уникальность email без учёта регистра, ``about`` — CharField, порядок."""

    dependencies = [
        ("users", "0001_initial"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="user",
            options={
                "ordering": ["id"],
                "verbose_name": "Пользователь",
                "verbose_name_plural": "Пользователи",
            },
        ),
        migrations.AlterField(
            model_name="user",
            name="email",
            field=models.EmailField(
                error_messages={"unique": "Пользователь с таким email уже существует."},
                max_length=254,
                unique=True,
                verbose_name="Email",
            ),
        ),
        migrations.AlterField(
            model_name="user",
            name="phone",
            field=models.CharField(
                blank=True,
                error_messages={
                    "unique": "Пользователь с таким номером телефона уже существует."
                },
                max_length=12,
                null=True,
                unique=True,
                verbose_name="Телефон",
            ),
        ),
        migrations.AlterField(
            model_name="user",
            name="about",
            field=models.CharField(blank=True, max_length=256, verbose_name="О себе"),
        ),
        migrations.AddConstraint(
            model_name="user",
            constraint=models.UniqueConstraint(
                Lower("email"),
                name="unique_user_email_ci",
                violation_error_message="Пользователь с таким email уже существует.",
            ),
        ),
    ]
