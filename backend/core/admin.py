from django.contrib import admin

from .models import ContactMessage, Review


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("subject", "name", "email", "handled", "created_at")
    list_filter = ("handled",)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("service", "user", "rating", "created_at")
    list_filter = ("rating",)
