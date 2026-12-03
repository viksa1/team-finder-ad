import json
from urllib.parse import quote

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from team_finder.pagination import DEFAULT_PAGE_NUMBER, get_page

from .constants import SKILL_AUTOCOMPLETE_LIMIT
from .forms import ProjectForm
from .models import Project, Skill


def project_list(request):
    """Показывает список проектов с пагинацией и фильтром по навыку.

    Args:
        request (HttpRequest): Запрос; необязательные GET-параметры
            ``skill`` (название навыка) и ``page`` (номер страницы).

    Returns:
        HttpResponse: Страница со списком проектов.
    """
    projects = Project.objects.select_related("owner").prefetch_related(
        "participants", "skills"
    )
    active_skill = request.GET.get("skill") or None
    if active_skill:
        projects = projects.filter(skills__name=active_skill).distinct()

    page_obj = get_page(
        projects,
        request.GET.get("page", DEFAULT_PAGE_NUMBER),
        settings.PROJECTS_PER_PAGE,
    )
    query_prefix = f"skill={quote(active_skill)}&" if active_skill else ""

    return render(
        request,
        "projects/project_list.html",
        {
            "projects": projects,
            "page_obj": page_obj,
            "all_skills": Skill.objects.values_list("name", flat=True),
            "active_skill": active_skill,
            "query_prefix": query_prefix,
        },
    )


def project_detail(request, project_id):
    """Показывает страницу проекта.

    Args:
        request (HttpRequest): Запрос.
        project_id (int): Идентификатор проекта.

    Returns:
        HttpResponse: Страница с описанием проекта.

    Raises:
        Http404: Если проект не найден.
    """
    project = get_object_or_404(
        Project.objects.select_related("owner").prefetch_related(
            "participants", "skills"
        ),
        pk=project_id,
    )
    return render(request, "projects/project-details.html", {"project": project})


def _can_edit(user, project):
    """Проверяет, может ли пользователь редактировать проект.

    Args:
        user (User): Пользователь, выполняющий запрос.
        project (Project): Проект.

    Returns:
        bool: True для автора проекта и сотрудников, иначе False.
    """
    return user.is_authenticated and (user.is_staff or project.owner_id == user.pk)


@login_required
def create_project(request):
    """Создаёт проект; автор автоматически становится участником.

    Args:
        request (HttpRequest): Запрос, POST с данными формы проекта.

    Returns:
        HttpResponse: Форма создания или редирект на страницу проекта.
    """
    form = ProjectForm(request.POST or None)
    if request.method != "POST" or not form.is_valid():
        return render(
            request, "projects/create-project.html", {"form": form, "is_edit": False}
        )
    project = form.save(commit=False)
    project.owner = request.user
    project.save()
    project.participants.add(request.user)
    return redirect("projects:detail", project_id=project.pk)


@login_required
def edit_project(request, project_id):
    """Редактирует проект; доступно автору и сотрудникам.

    Args:
        request (HttpRequest): Запрос, POST с данными формы проекта.
        project_id (int): Идентификатор проекта.

    Returns:
        HttpResponse: Форма редактирования, редирект на страницу проекта
        или ответ 403, если прав недостаточно.

    Raises:
        Http404: Если проект не найден.
    """
    project = get_object_or_404(Project, pk=project_id)
    if not _can_edit(request.user, project):
        return HttpResponseForbidden("Редактировать проект может только его автор.")
    form = ProjectForm(request.POST or None, instance=project)
    if request.method != "POST" or not form.is_valid():
        return render(
            request, "projects/create-project.html", {"form": form, "is_edit": True}
        )
    form.save()
    return redirect("projects:detail", project_id=project.pk)


def _json_error(message, status):
    """Формирует JSON-ответ с описанием ошибки.

    Args:
        message (str): Текст ошибки.
        status (int): HTTP-статус ответа.

    Returns:
        JsonResponse: Ответ вида ``{"status": "error", "error": message}``.
    """
    return JsonResponse({"status": "error", "error": message}, status=status)


def _auth_required(request):
    """Проверяет, что пользователь авторизован.

    Args:
        request (HttpRequest): Запрос.

    Returns:
        JsonResponse или None:
        401 для анонимного пользователя,
        иначе None.
    """
    if not request.user.is_authenticated:
        return _json_error("Требуется авторизация", 401)
    return None


def _body_params(request):
    """Возвращает параметры тела запроса.

    Args:
        request (HttpRequest): Запрос.

    Returns:
        dict или QueryDict: Параметры запроса; пустой словарь, если JSON
        некорректен или не является объектом.
    """
    if request.content_type == "application/json":
        try:
            data = json.loads(request.body or b"{}")
        except ValueError:
            return {}
        return data if isinstance(data, dict) else {}
    return request.POST


@require_POST
def complete_project(request, project_id):
    """Закрывает проект; доступно только автору.

    Args:
        request (HttpRequest): POST-запрос.
        project_id (int): Идентификатор проекта.

    Returns:
        JsonResponse: ``{"status": "ok", "project_status": "closed"}``
        или описание ошибки (401, 403, 400).

    Raises:
        Http404: Если проект не найден.
    """
    if resp := _auth_required(request):
        return resp
    project = get_object_or_404(Project, pk=project_id)
    if project.owner_id != request.user.pk:
        return _json_error("Недостаточно прав", 403)
    if project.status != Project.Status.OPEN:
        return _json_error("Проект уже закрыт", 400)
    project.status = Project.Status.CLOSED
    project.save(update_fields=["status"])
    return JsonResponse({"status": "ok", "project_status": "closed"})


@require_POST
def toggle_participate(request, project_id):
    """Добавляет пользователя в участники проекта или убирает из них.

    Args:
        request (HttpRequest): POST-запрос.
        project_id (int): Идентификатор проекта.

    Returns:
        JsonResponse: ``{"status": "ok", "participant": bool}`` с новым
        состоянием участия или ошибка 401.

    Raises:
        Http404: Если проект не найден.
    """
    if resp := _auth_required(request):
        return resp
    project = get_object_or_404(Project, pk=project_id)
    if project.participants.filter(pk=request.user.pk).exists():
        project.participants.remove(request.user)
        participant = False
    else:
        project.participants.add(request.user)
        participant = True
    return JsonResponse({"status": "ok", "participant": participant})


@require_GET
def skill_autocomplete(request):
    """Подсказывает навыки, названия которых начинаются с введённого текста.

    Args:
        request (HttpRequest): GET-запрос с параметром ``q``.

    Returns:
        JsonResponse: Список объектов ``{"id", "name"}``, не длиннее
        ``SKILL_AUTOCOMPLETE_LIMIT``.
    """
    q = request.GET.get("q", "").strip()
    skills = Skill.objects.filter(name__istartswith=q).values("id", "name")[
        :SKILL_AUTOCOMPLETE_LIMIT
    ]
    return JsonResponse(list(skills), safe=False)


@require_POST
def add_skill(request, project_id):
    """Добавляет навык в проект по идентификатору или названию.

    Если передано название, а такого навыка ещё нет, он создаётся.
    Доступно только автору проекта.

    Args:
        request (HttpRequest): POST-запрос с ``skill_id`` или ``name``
            (форма или JSON).
        project_id (int): Идентификатор проекта.

    Returns:
        JsonResponse: ``{"skill_id", "created", "added"}`` или описание
        ошибки (400, 401, 403, 404).

    Raises:
        Http404: Если проект не найден.
    """
    if resp := _auth_required(request):
        return resp
    project = get_object_or_404(Project, pk=project_id)
    if project.owner_id != request.user.pk:
        return _json_error("Недостаточно прав", 403)

    params = _body_params(request)
    skill_id = params.get("skill_id")
    name = (
        (params.get("name") or "").strip()
        if isinstance(params.get("name"), str)
        else ""
    )

    created = False
    if skill_id not in (None, ""):
        try:
            skill = Skill.objects.get(pk=int(skill_id))
        except (Skill.DoesNotExist, ValueError, TypeError):
            return _json_error("Навык не найден", 404)
    elif name:
        skill, created = Skill.objects.get_or_create_by_name(name)
    else:
        return _json_error("Нужен skill_id или name", 400)

    added = not project.skills.filter(pk=skill.pk).exists()
    if added:
        project.skills.add(skill)
    return JsonResponse({"skill_id": skill.pk, "created": created, "added": added})


@require_POST
def remove_skill(request, project_id, skill_id):
    """Убирает навык из проекта; доступно только автору.

    Args:
        request (HttpRequest): POST-запрос.
        project_id (int): Идентификатор проекта.
        skill_id (int): Идентификатор навыка.

    Returns:
        JsonResponse: ``{"status": "ok"}`` или описание ошибки
        (400, 401, 403).

    Raises:
        Http404: Если проект или навык не найден.
    """
    if resp := _auth_required(request):
        return resp
    project = get_object_or_404(Project, pk=project_id)
    if project.owner_id != request.user.pk:
        return _json_error("Недостаточно прав", 403)
    skill = get_object_or_404(Skill, pk=skill_id)
    if not project.skills.filter(pk=skill.pk).exists():
        return _json_error("Навык не добавлен в проект", 400)
    project.skills.remove(skill)
    return JsonResponse({"status": "ok"})
