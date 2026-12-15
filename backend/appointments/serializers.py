from rest_framework import serializers

from .models import Appointment


class AppointmentSerializer(serializers.ModelSerializer):
    service_title = serializers.CharField(source="service.title", read_only=True)
    user_name = serializers.CharField(source="user.name", read_only=True)

    class Meta:
        model = Appointment
        fields = ["id", "user", "user_name", "consultant", "service",
                  "service_title", "date", "time_slot", "status", "notes",
                  "created_at"]
        read_only_fields = ["user"]

    def validate(self, attrs):
        # Friendly double-booking error (the DB constraint is the backstop).
        consultant = attrs.get("consultant", getattr(self.instance, "consultant", None))
        date = attrs.get("date", getattr(self.instance, "date", None))
        slot = attrs.get("time_slot", getattr(self.instance, "time_slot", None))
        qs = Appointment.objects.filter(consultant=consultant, date=date,
                                        time_slot=slot).exclude(status="cancelled")
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                "That consultant is already booked for this date and time slot.")
        return attrs
