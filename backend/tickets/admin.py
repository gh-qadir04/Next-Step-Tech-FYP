from django.contrib import admin

from .models import Ticket, TicketComment


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "user", "status", "priority",
                    "auto_category", "assigned_to", "created_at")
    list_filter = ("status", "priority", "auto_category")
    search_fields = ("title", "description")


@admin.register(TicketComment)
class TicketCommentAdmin(admin.ModelAdmin):
    list_display = ("id", "ticket", "author", "created_at")
