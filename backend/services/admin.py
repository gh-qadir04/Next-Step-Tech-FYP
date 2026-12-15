from django.contrib import admin

from .models import Service, ServiceRequest


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "price", "created_at")
    list_filter = ("category",)
    search_fields = ("title", "description")


@admin.register(ServiceRequest)
class ServiceRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "service", "user", "priority", "status", "created_at")
    list_filter = ("status", "priority")
