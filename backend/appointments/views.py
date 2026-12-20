"""Appointment API (UC-4): book, list, confirm, cancel, availability."""
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from core.audit import log_audit
from notifications.utils import notify
from .models import CONSULTANTS, TIME_SLOTS, Appointment
from .serializers import AppointmentSerializer


class AppointmentViewSet(viewsets.ModelViewSet):
    serializer_class = AppointmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = Appointment.objects.select_related("service", "user").order_by("-date")
        if user.role in ("admin", "technician"):
            return qs
        return qs.filter(user=user)

    def perform_create(self, serializer):
        appt = serializer.save(user=self.request.user)
        log_audit(self.request.user, "appointment.create", "Appointment", appt.pk, f"{appt.consultant} {appt.date} {appt.time_slot}")
        notify(appt.user,
               f"Appointment booked with {appt.consultant} on {appt.date} at {appt.time_slot}.",
               "appointment", link="/appointments")

    @action(detail=False, methods=["get"])
    def availability(self, request):
        """GET ?consultant=...&date=YYYY-MM-DD -> free time slots."""
        consultant = request.query_params.get("consultant")
        date = request.query_params.get("date")
        taken = set()
        if consultant and date:
            taken = set(Appointment.objects.filter(
                consultant=consultant, date=date).exclude(status="cancelled")
                .values_list("time_slot", flat=True))
        return Response({
            "consultants": [c[0] for c in CONSULTANTS],
            "slots": [{"slot": s[0], "label": s[1], "available": s[0] not in taken}
                      for s in TIME_SLOTS],
        })

    @action(detail=True, methods=["post"])
    def confirm(self, request, pk=None):
        appt = self.get_object()
        if request.user.role not in ("admin", "technician"):
            return Response({"detail": "Only staff can confirm appointments."},
                            status=status.HTTP_403_FORBIDDEN)
        appt.status = "confirmed"
        appt.save()
        notify(appt.user, f"Appointment on {appt.date} confirmed.", "appointment", link="/appointments")
        return Response(AppointmentSerializer(appt).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        appt = self.get_object()
        appt.status = "cancelled"
        appt.save()
        log_audit(request.user, "appointment.cancel", "Appointment", appt.pk, f"{appt.date} {appt.time_slot}")
        notify(appt.user, f"Appointment on {appt.date} cancelled.", "appointment", link="/appointments")
        return Response(AppointmentSerializer(appt).data)

    @action(detail=True, methods=["post"])
    def reschedule(self, request, pk=None):
        """Owner/staff reschedule with the same double-booking check."""
        appt = self.get_object()
        if request.user.role == "user" and appt.user_id != request.user.pk:
            return Response({"detail": "Not your appointment."},
                            status=status.HTTP_403_FORBIDDEN)
        if appt.status == "cancelled":
            return Response({"detail": "A cancelled appointment cannot be rescheduled."},
                            status=status.HTTP_400_BAD_REQUEST)
        data = {"consultant": request.data.get("consultant", appt.consultant),
                "date": request.data.get("date", appt.date),
                "time_slot": request.data.get("time_slot", appt.time_slot)}
        serializer = AppointmentSerializer(appt, data=data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save(status="pending")
        log_audit(request.user, "appointment.reschedule", "Appointment",
                  appt.pk, f"{appt.consultant} {appt.date} {appt.time_slot}")
        notify(appt.user, f"Appointment rescheduled to {appt.date} at {appt.time_slot}.",
               "appointment", link="/appointments")
        return Response(AppointmentSerializer(appt).data)
