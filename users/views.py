from django.conf import settings
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import get_object_or_404, redirect, render

from team_finder.pagination import DEFAULT_PAGE_NUMBER, get_page

from .forms import LoginForm, ProfileEditForm, RegisterForm
from .models import User


def register(request):
    """Регистрирует нового пользователя.

    Args:
        request (HttpRequest): Запрос, POST с данными формы регистрации.

    Returns:
        HttpResponse: Форма регистрации или редирект на страницу входа.
    """
    form = RegisterForm(request.POST or None)
    if request.method != "POST" or not form.is_valid():
        return render(request, "users/register.html", {"form": form})
    form.save()
    return redirect("/users/login/")


def login_view(request):
    """Выполняет вход пользователя по email и паролю.

    Args:
        request (HttpRequest): Запрос, POST с данными формы входа.

    Returns:
        HttpResponse: Форма входа или редирект на список проектов.
    """
    form = LoginForm(request.POST or None, request=request)
    if request.method != "POST" or not form.is_valid():
        return render(request, "users/login.html", {"form": form})
    login(request, form.user)
    return redirect("/projects/list/")


def logout_view(request):
    """Завершает сессию пользователя.

    Args:
        request (HttpRequest): Запрос.

    Returns:
        HttpResponseRedirect: Редирект на список проектов.
    """
    logout(request)
    return redirect("/projects/list/")


def user_detail(request, user_id):
    """Показывает профиль пользователя.

    Args:
        request (HttpRequest): Запрос.
        user_id (int): Идентификатор пользователя.

    Returns:
        HttpResponse: Страница профиля.

    Raises:
        Http404: Если пользователь не найден.
    """
    profile_user = get_object_or_404(User, pk=user_id)
    return render(request, "users/user-details.html", {"user": profile_user})


@login_required
def edit_profile(request):
    """Редактирует профиль текущего пользователя.

    Args:
        request (HttpRequest): Запрос, POST с данными формы и файлами.

    Returns:
        HttpResponse: Форма профиля или редирект на страницу профиля.
    """
    form = ProfileEditForm(
        request.POST or None, request.FILES or None, instance=request.user
    )
    if request.method != "POST" or not form.is_valid():
        return render(request, "users/edit_profile.html", {"form": form, "from": form})
    form.save()
    return redirect("users:detail", user_id=request.user.pk)


@login_required
def change_password(request):
    """Меняет пароль текущего пользователя, не разлогинивая его.

    Args:
        request (HttpRequest): Запрос, POST с данными формы смены пароля.

    Returns:
        HttpResponse: Форма смены пароля или редирект на страницу профиля.
    """
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method != "POST" or not form.is_valid():
        return render(
            request, "users/change_password.html", {"form": form, "from": form}
        )
    user = form.save()
    update_session_auth_hash(request, user)
    return redirect("users:detail", user_id=user.pk)


def user_list(request):
    """Показывает список участников с пагинацией.

    Args:
        request (HttpRequest): Запрос, необязательный GET-параметр ``page``.

    Returns:
        HttpResponse: Страница со списком пользователей.
    """
    users = User.objects.all()
    page_obj = get_page(
        users,
        request.GET.get("page", DEFAULT_PAGE_NUMBER),
        settings.USERS_PER_PAGE,
    )
    return render(
        request,
        "users/participants.html",
        {"participants": users, "page_obj": page_obj, "query_prefix": ""},
    )
