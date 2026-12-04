from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="desk-index"),
    path("api/health", views.health),
    path("api/local-changes", views.local_changes),
    path("api/publication-history", views.publication_history),
    path("api/profile", views.profile_editor),
    path("api/public-studio", views.public_studio),
    path("api/soundtrack", views.soundtrack),
    path("api/space-studio", views.space_studio),
    path("api/bootstrap", views.bootstrap_view),
    path("api/language", views.set_language),
    path("api/sessions", views.sessions),
    path("api/sessions/<str:session_id>", views.session_detail),
    path("api/sessions/<str:session_id>/external", views.session_external),
    path("api/sessions/<str:session_id>/upload", views.session_upload),
    path("api/sessions/<str:session_id>/media/<str:media_id>", views.session_media),
    path("api/sessions/<str:session_id>/preview", views.session_preview),
    path("api/sessions/<str:session_id>/execute", views.session_execute),
    path("api/tasks/<str:task_id>", views.task_status),
    path("api/delete-entry", views.delete_entry),
    path("api/ops", views.operations),
    path("api/ops/<str:operation_id>", views.operation_status),
    path("api/host/heartbeat", views.host_heartbeat),
    path("api/host/jobs/next", views.host_next_job),
    path("api/host/jobs/<str:operation_id>", views.host_job_update),
]
