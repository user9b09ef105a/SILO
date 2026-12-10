from django.urls import include, path, re_path
from django.contrib.staticfiles.views import serve

# Desk is intentionally loopback-only. Serve registered static assets without DEBUG.
urlpatterns = [path("", include("deskapp.urls")), re_path(r"^static/(?P<path>.+)$", serve, {"insecure": True})]
