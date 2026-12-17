from django.urls import path

from . import views

urlpatterns = [
    path("trails/<str:source_id>/questions/", views.ask_about_trail),
]
