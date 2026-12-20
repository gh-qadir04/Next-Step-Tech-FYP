"""Root URL configuration: Django admin + /api/ for every app."""
from django.conf import settings
from django.urls import re_path
from django.views.static import serve
from django.contrib import admin
from django.urls import include, path

from core.views import health

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health, name="health"),
    path("api/auth/", include("users.urls")),
    path("api/services/", include("services.urls")),
    path("api/tickets/", include("tickets.urls")),
    path("api/service-requests/", include("services.request_urls")),
    path("api/appointments/", include("appointments.urls")),
    path("api/payments/", include("payments.urls")),
    path("api/knowledge/", include("knowledgebase.urls")),
    path("api/chat/", include("chat.urls")),
    path("api/notifications/", include("notifications.urls")),
    path("api/contact/", include("core.contact_urls")),
    path("api/reviews/", include("core.review_urls")),
    path("api/dashboard/", include("core.dashboard_urls")),
    path("api/ai/", include("ai_assistant.urls")),
    path("api/proposals/", include("services.proposal_urls")),
    path("api/audit/", include("core.audit_urls")),
    path("api/network/", include("network.urls")),
]

# Serve uploaded media (avatars, attachments, payment proof).
# Render free disk is temporary, but files must load while they exist.
urlpatterns += [re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT})]
