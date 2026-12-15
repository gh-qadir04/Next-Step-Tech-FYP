from django.contrib import admin

from .models import Appointment


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("id", "consultant", "user", "date", "time_slot", "status")
    list_filter = ("status", "consultant", "date")
