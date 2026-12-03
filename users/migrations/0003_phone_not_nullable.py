from django.db import migrations, models


def null_phones_to_empty(apps, schema_editor):
    """Заменяет NULL в поле телефона пустой строкой."""
    User = apps.get_model("users", "User")
    User.objects.filter(phone__isnull=True).update(phone="")


class Migration(migrations.Migration):
    """Телефон перестаёт быть nullable: пустое значение — пустая строка.

    Уникальность сохраняется только для непустых телефонов
    (условное ограничение ``unique_user_phone_not_empty``).
    """

    dependencies = [
        ("users", "0002_unique_email_ci_about_charfield"),
    ]

    operations = [
        # Сначала снимаем unique, иначе несколько пустых строк его нарушат.
        migrations.AlterField(
            model_name="user",
            name="phone",
            field=models.CharField(
                blank=True, max_length=12, null=True, verbose_name="Телефон"
            ),
        ),
        migrations.RunPython(null_phones_to_empty, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="user",
            name="phone",
            field=models.CharField(
                blank=True, default="", max_length=12, verbose_name="Телефон"
            ),
        ),
        migrations.AddConstraint(
            model_name="user",
            constraint=models.UniqueConstraint(
                condition=models.Q(("phone", ""), _negated=True),
                fields=("phone",),
                name="unique_user_phone_not_empty",
                violation_error_message=(
                    "Пользователь с таким номером телефона уже существует."
                ),
            ),
        ),
    ]
