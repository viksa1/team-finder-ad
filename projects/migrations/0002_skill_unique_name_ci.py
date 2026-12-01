from django.db import migrations, models
from django.db.models.functions import Lower


class Migration(migrations.Migration):
    """Уникальность названия навыка без учёта регистра и порядок проектов."""

    dependencies = [
        ("projects", "0001_initial"),
    ]

    operations = [
        migrations.AddConstraint(
            model_name="skill",
            constraint=models.UniqueConstraint(
                Lower("name"), name="unique_skill_name_ci"
            ),
        ),
        migrations.AlterModelOptions(
            name="project",
            options={
                "ordering": ["-created_at", "-id"],
                "verbose_name": "Проект",
                "verbose_name_plural": "Проекты",
            },
        ),
    ]
