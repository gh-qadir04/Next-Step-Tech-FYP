from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (TechnicianListView, UserViewSet, change_password,
                    email_code_request, email_code_verify, forgot_password,
                    google_login, login, me, register, reset_password)

router = DefaultRouter()
router.register("users", UserViewSet, basename="admin-users")

urlpatterns = [
    path("register", register, name="register"),
    path("login", login, name="login"),
    path("refresh", TokenRefreshView.as_view(), name="token-refresh"),
    path("google", google_login, name="google-login"),
    path("email-code/request", email_code_request, name="email-code-request"),
    path("email-code/verify", email_code_verify, name="email-code-verify"),
    path("me", me, name="me"),
    path("change-password", change_password, name="change-password"),
    path("forgot-password", forgot_password, name="forgot-password"),
    path("reset-password", reset_password, name="reset-password"),
    path("technicians", TechnicianListView.as_view(), name="technicians"),
    path("", include(router.urls)),
]
