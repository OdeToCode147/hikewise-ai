from django.urls import path

from . import views

urlpatterns = [
    path("health/", views.health),
    path("assistant/", views.assistant_status),
    path("trails/<str:source_id>/questions/", views.ask_about_trail),
]
