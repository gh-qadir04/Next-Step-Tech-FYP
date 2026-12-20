"""Payment API (UC-11): manual NayaPay payment + verification,
history, invoice and refund (admin)."""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from core.audit import log_audit
from notifications.utils import notify
from .models import Payment
from .serializers import PaymentSerializer


class PaymentViewSet(viewsets.ModelViewSet):
    serializer_class = PaymentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = Payment.objects.select_related("service", "user").order_by("-payment_date")
        if user.role != "admin":
            qs = qs.filter(user=user)
        status_filter = self.request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)
        return qs

    @action(detail=False, methods=["get"], url_path="nayapay-info")
    def nayapay_info(self, request):
        """Receiving account for manual transfer — logged-in customers only."""
        return Response({"account_name": settings.NAYAPAY_ACCOUNT_NAME,
                         "account_number": settings.NAYAPAY_ACCOUNT_NUMBER,
                         "method": "nayapay_manual"})

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # Amount is locked to the service price (Rs 1 in v4.2) — the client
        # cannot tamper with it.
        service = serializer.validated_data.get("service")
        if service is not None:
            serializer.validated_data["amount"] = service.price
        if serializer.validated_data.get("method") == "nayapay_manual":
            payment = serializer.save(user=request.user, status="pending_verification")
            log_audit(request.user, "payment.nayapay_submit", "Payment",
                      payment.pk, payment.reference)
            notify(request.user,
                   f"NayaPay payment {payment.reference} submitted — pending verification.",
                   "payment", link="/payments")
            for admin in get_user_model().objects.filter(role="admin", is_active=True):
                notify(admin,
                       f"New NayaPay payment {payment.reference} "
                       f"(Rs {payment.amount}) awaiting verification.", "payment", link="/payments")
            return Response(PaymentSerializer(payment).data,
                            status=status.HTTP_201_CREATED)
        return Response(
            {"detail": "Payment is by manual NayaPay transfer only. "
                       "Submit method=nayapay_manual with a transaction ID."},
            status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=["post"])
    def verify(self, request, pk=None):
        """Admin approves (completed) or rejects a manual NayaPay payment."""
        if request.user.role != "admin":
            return Response({"detail": "Only admins can verify payments."},
                            status=status.HTTP_403_FORBIDDEN)
        payment = self.get_object()
        if payment.method != "nayapay_manual" or payment.status != "pending_verification":
            return Response({"detail": "This payment is not awaiting verification."},
                            status=status.HTTP_400_BAD_REQUEST)
        decision = request.data.get("decision")
        if decision not in ("approve", "reject"):
            return Response({"detail": "Decision must be approve or reject."},
                            status=status.HTTP_400_BAD_REQUEST)
        payment.status = "completed" if decision == "approve" else "rejected"
        payment.verified_by = request.user
        payment.verified_at = timezone.now()
        payment.admin_note = (request.data.get("admin_note") or "").strip()
        payment.save()
        log_audit(request.user, f"payment.nayapay_{decision}", "Payment",
                  payment.pk, payment.reference)
        notify(payment.user,
               f"NayaPay payment {payment.reference} "
               f"{'verified — payment completed' if decision == 'approve' else 'rejected'}."
               + (f" Note: {payment.admin_note}" if payment.admin_note else ""),
               "payment", link=f"/payments/{payment.pk}/invoice")
        return Response(PaymentSerializer(payment).data)

    @action(detail=True, methods=["post"])
    def refund(self, request, pk=None):
        payment = self.get_object()
        if request.user.role != "admin":
            return Response({"detail": "Only admins can refund."},
                            status=status.HTTP_403_FORBIDDEN)
        payment.status = "refunded"
        payment.save()
        notify(payment.user, f"Payment {payment.reference} refunded.", "payment", link=f"/payments/{payment.pk}/invoice")
        return Response(PaymentSerializer(payment).data)

    @action(detail=True, methods=["get"])
    def invoice(self, request, pk=None):
        payment = self.get_object()
        manual = payment.method == "nayapay_manual"
        return Response({
            "reference": payment.reference,
            "customer": payment.user.name,
            "customer_email": payment.user.email,
            "service": payment.service.title if payment.service else "General payment",
            "amount": str(payment.amount),
            "currency": "PKR",
            "method": payment.method,
            "status": payment.status,
            "transaction_id": payment.transaction_id,
            "admin_note": payment.admin_note,
            "payment_date": payment.payment_date.isoformat(),
            "demo": not manual,
            "note": ("Manual NayaPay transfer — verified by admin."
                     if manual else
                     "Historical payment record from before NayaPay-only checkout."),
        })
