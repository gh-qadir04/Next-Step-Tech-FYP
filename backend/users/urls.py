from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (TechnicianListView, UserViewSet, change_password,
                    forgot_password, login, me, register, reset_password)

router = DefaultRouter()
router.register("users", UserViewSet, basename="admin-users")

urlpatterns = [
    path("register", register, name="register"),
    path("login", login, name="login"),
    path("me", me, name="me"),
    path("change-password", change_password, name="change-password"),
    path("forgot-password", forgot_password, name="forgot-password"),
    path("reset-password", reset_password, name="reset-password"),
    path("technicians", TechnicianListView.as_view(), name="technicians"),
    path("", include(router.urls)),
]
