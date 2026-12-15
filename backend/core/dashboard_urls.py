from django.urls import path

from .views import (analytics_export, dashboard_analytics, dashboard_stats,
                    dashboard_summary, export_center, permissions_matrix)

urlpatterns = [path("stats", dashboard_stats, name="dashboard-stats"),
               path("analytics", dashboard_analytics, name="dashboard-analytics"),
               path("summary", dashboard_summary, name="dashboard-summary"),
               path("analytics/export.csv", analytics_export, name="analytics-export"),
               path("permissions", permissions_matrix, name="permissions-matrix"),
               path("exports/<str:kind>.csv", export_center, name="export-center")]
