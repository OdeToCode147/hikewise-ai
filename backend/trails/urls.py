from django.urls import path

from . import views

urlpatterns = [
    path("trails/", views.trail_list),
    path("trails/<str:source_id>/", views.trail_detail),
    path("trails/<str:source_id>/fires/", views.trail_fires),
]
