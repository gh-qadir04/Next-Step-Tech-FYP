import os

from rest_framework import serializers

from .models import Payment

PROOF_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf"}
PROOF_MAX = 5 * 1024 * 1024


class PaymentSerializer(serializers.ModelSerializer):
    service_title = serializers.CharField(source="service.title", read_only=True)
    user_name = serializers.CharField(source="user.name", read_only=True)
    proof_url = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = ["id", "user", "user_name", "service", "service_title", "ticket",
                  "amount", "method", "status", "reference", "payment_date",
                  "transaction_id", "proof", "proof_url", "verified_by",
                  "verified_at", "admin_note"]
        read_only_fields = ["user", "status", "reference", "payment_date",
                            "verified_by", "verified_at", "admin_note"]

    def get_proof_url(self, obj):
        return obj.proof.url if obj.proof else None

    def validate_proof(self, value):
        if not value:
            return value
        ext = os.path.splitext(value.name)[1].lower()
        if ext not in PROOF_EXTS:
            raise serializers.ValidationError("Proof must be an image or PDF.")
        if value.size > PROOF_MAX:
            raise serializers.ValidationError("Proof must be 5 MB or smaller.")
        return value

    def validate(self, attrs):
        if attrs.get("method") == "nayapay_manual":
            txn = (attrs.get("transaction_id") or "").strip()
            if not txn:
                raise serializers.ValidationError(
                    {"transaction_id": "Enter the NayaPay transaction ID."})
            attrs["transaction_id"] = txn
            if Payment.objects.filter(transaction_id=txn).exists():
                raise serializers.ValidationError(
                    {"transaction_id": "This transaction ID has already been submitted."})
        else:
            attrs["transaction_id"] = None
            attrs["proof"] = None
        return attrs
