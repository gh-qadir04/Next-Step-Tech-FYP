from django.urls import path
from . import views
urlpatterns=[
 path("home-preview/",views.home_preview), path("people/",views.people), path("people/<int:user_id>/",views.person_detail),
 path("me/profile/",views.my_profile), path("connections/",views.connections),
 path("connect/<int:user_id>/",views.connect),
 path("connections/<int:conn_id>/<str:action>/",views.connection_action),
 path("endorse/<int:user_id>/",views.endorse), path("recommend/<int:user_id>/",views.recommend),
 path("jobs/",views.jobs), path("jobs/my-applications/",views.my_applications),
 path("jobs/<int:job_id>/apply/",views.apply_job), path("jobs/<int:job_id>/save/",views.save_job), path("jobs/<int:job_id>/applicants/",views.applicants),
 path("feed/",views.feed), path("feed/<int:post_id>/like/",views.like_post),
 path("feed/<int:post_id>/comment/",views.comment_post), path("feed/<int:post_id>/save/",views.save_post), path("feed/<int:post_id>/share/",views.share_post), path("feed/<int:post_id>/react/",views.react_post), path("feed/<int:post_id>/repost/",views.repost_post), path("follow/<int:user_id>/",views.follow_user), path("search/",views.global_search), path("feed/<int:post_id>/",views.post_detail),
]
