from django.urls import path
from shortener.api import api

urlpatterns = [
    path("", api.urls),  # 要件どおり /api/ を付けず、/shorten をそのまま置く
]
