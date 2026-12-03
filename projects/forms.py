from django import forms

from users.validators import validate_github_url

from .models import Project


class ProjectForm(forms.ModelForm):
    """Форма создания и редактирования проекта.

    Ссылка на GitHub проверяется валидатором ``validate_github_url``.

    Attributes:
        status (ChoiceField): Статус проекта: открыт или закрыт.
    """

    status = forms.ChoiceField(
        label="Статус",
        choices=[(Project.Status.OPEN, "Открыт"), (Project.Status.CLOSED, "Закрыт")],
        initial=Project.Status.OPEN,
    )

    class Meta:
        model = Project
        fields = ["name", "description", "github_url", "status"]
        widgets = {"description": forms.Textarea(attrs={"rows": 6})}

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
