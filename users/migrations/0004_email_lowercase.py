from django.db import migrations
from django.db.models.functions import Lower


def lowercase_emails(apps, schema_editor):
    """Приводит все существующие email к нижнему регистру."""
    User = apps.get_model("users", "User")
    User.objects.update(email=Lower("email"))


class Migration(migrations.Migration):
    """Email хранится в нижнем регистре, отдельное ограничение не нужно.

    Уникальность обеспечивает ``unique=True`` на поле email.
    """

    dependencies = [
        ("users", "0003_phone_not_nullable"),
    ]

    operations = [
        migrations.RunPython(lowercase_emails, migrations.RunPython.noop),
        migrations.RemoveConstraint(
            model_name="user",
            name="unique_user_email_ci",
        ),
    ]
