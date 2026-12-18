from django.urls import path

from . import views

urlpatterns = [
    path("trails/<str:source_id>/photos/", views.upload_photo),
    path("photos/<uuid:photo_id>/", views.my_photo),
    path("sightings/<int:sighting_id>/votes/", views.vote),
]
