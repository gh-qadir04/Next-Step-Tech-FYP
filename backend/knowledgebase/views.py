"""Knowledge base API (UC-7): public search (?q=), admin write."""
from django.core.cache import cache
from django.db.models import Q
from rest_framework.response import Response
from rest_framework import permissions, viewsets

from .models import KnowledgeArticle
from .serializers import KnowledgeArticleSerializer


class IsAdminOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.is_authenticated and request.user.role == "admin"


class KnowledgeArticleViewSet(viewsets.ModelViewSet):
    queryset = KnowledgeArticle.objects.all()
    serializer_class = KnowledgeArticleSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.query_params.get("q")
        category = self.request.query_params.get("category")
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(body__icontains=q)
                           | Q(tags__icontains=q))
        if category:
            qs = qs.filter(category=category)
        return qs.order_by("-updated_at")

    def list(self, request, *args, **kwargs):
        key = "knowledge:list:" + request.get_full_path()
        hit = cache.get(key)
        if hit is not None:
            resp = Response(hit); resp["Cache-Control"] = "public, max-age=60"; return resp
        resp = super().list(request, *args, **kwargs)
        cache.set(key, resp.data, 60); resp["Cache-Control"] = "public, max-age=60"
        return resp
