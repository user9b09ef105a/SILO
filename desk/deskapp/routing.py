from django.urls import re_path
from .consumers import DeskConsumer

websocket_urlpatterns = [re_path(r"^ws/desk/$", DeskConsumer.as_asgi())]
