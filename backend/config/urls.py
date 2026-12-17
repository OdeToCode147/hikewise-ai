from django.urls import include, path

urlpatterns = [
    path("api/", include("assistant.urls")),
    path("api/", include("trails.urls")),
]
