from rest_framework import serializers

from .models import Proposal, Service, ServiceRequest


class ServiceSerializer(serializers.ModelSerializer):
    average_rating = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()
    is_saved = serializers.SerializerMethodField()

    class Meta:
        model = Service
        fields = ["id", "title", "description", "price", "category",
                  "average_rating", "review_count", "is_saved", "created_at"]

    def get_average_rating(self, obj):
        avg = getattr(obj, "avg_rating", None)
        if avg is not None:
            return round(avg, 1)
        reviews = list(obj.reviews.all())
        return round(sum(r.rating for r in reviews) / len(reviews), 1) if reviews else None

    def get_review_count(self, obj):
        return getattr(obj, "reviews_count", None) if getattr(obj, "reviews_count", None) is not None else obj.reviews.count()

    def get_is_saved(self, obj):
        if getattr(obj, "saved_flag", None) is not None:
            return bool(obj.saved_flag)
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False
        return obj.saved_by.filter(user=request.user).exists()


class ServiceRequestSerializer(serializers.ModelSerializer):
    service_title = serializers.CharField(source="service.title", read_only=True)
    user_name = serializers.CharField(source="user.name", read_only=True)

    class Meta:
        model = ServiceRequest
        fields = ["id", "user", "user_name", "service", "service_title",
                  "description", "priority", "status", "created_at"]
        read_only_fields = ["user", "status"]


class ProposalSerializer(serializers.ModelSerializer):
    technician_name = serializers.CharField(source="technician.name", read_only=True)
    service_title = serializers.CharField(source="service_request.service.title", read_only=True)
    request_owner = serializers.IntegerField(source="service_request.user_id", read_only=True)
    request_description = serializers.CharField(source="service_request.description", read_only=True)
    class Meta:
        model = Proposal
        fields = ["id", "service_request", "service_title", "request_owner", "request_description",
                  "technician", "technician_name", "price", "estimated_days", "message", "status", "created_at"]
        read_only_fields = ["technician", "status"]
