from django.conf import settings
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import get_object_or_404, redirect, render

from team_finder.pagination import DEFAULT_PAGE_NUMBER, get_page

from .forms import LoginForm, ProfileEditForm, RegisterForm
from .models import User


def register(request):
    form = RegisterForm(request.POST or None)
    if request.method != "POST" or not form.is_valid():
        return render(request, "users/register.html", {"form": form})
    form.save()
    return redirect("/users/login/")


def login_view(request):
    form = LoginForm(request.POST or None, request=request)
    if request.method != "POST" or not form.is_valid():
        return render(request, "users/login.html", {"form": form})
    login(request, form.user)
    return redirect("/projects/list/")


def logout_view(request):
    logout(request)
    return redirect("/projects/list/")


def user_detail(request, user_id):
    profile_user = get_object_or_404(User, pk=user_id)
    return render(request, "users/user-details.html", {"user": profile_user})


@login_required
def edit_profile(request):
    form = ProfileEditForm(
        request.POST or None, request.FILES or None, instance=request.user
    )
    if request.method != "POST" or not form.is_valid():
        return render(request, "users/edit_profile.html", {"form": form, "from": form})
    form.save()
    return redirect("users:detail", user_id=request.user.pk)


@login_required
def change_password(request):
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method != "POST" or not form.is_valid():
        return render(
            request, "users/change_password.html", {"form": form, "from": form}
        )
    user = form.save()
    update_session_auth_hash(request, user)
    return redirect("users:detail", user_id=user.pk)


def user_list(request):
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
