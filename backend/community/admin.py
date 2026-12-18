"""The private page where photos are approved or rejected."""

from django.contrib import admin
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.urls import path, reverse
from django.utils.html import format_html

from .gallery import publish, remove
from .models import Photo, Sighting
from .plantnet import identify


class SightingInline(admin.TabularInline):
    model = Sighting
    fields = readonly_fields = ["rank", "name", "score", "plant", "official_status"]
    extra = 0
    can_delete = False

    def official_status(self, sighting):
        return sighting.plant.status if sighting.plant else "not in VicFlora"

    def has_add_permission(self, request, photo):
        return False


@admin.register(Photo)
class PhotoAdmin(admin.ModelAdmin):
    list_display = ["preview", "trail", "status", "plants", "rare", "uploaded_at"]
    list_filter = ["status"]
    list_select_related = ["trail"]
    fields = [
        "large_preview", "status", "trail", "caption", "contributor", "taken_on",
        "section", "rare", "uploaded_at",
    ]  # fmt: skip
    readonly_fields = [
        "large_preview", "trail", "taken_on", "section", "rare", "uploaded_at",
    ]  # fmt: skip
    inlines = [SightingInline]
    actions = ["approve", "reject", "identify_again"]

    def get_queryset(self, request):
        photos = super().get_queryset(request)
        return photos.prefetch_related("sightings__plant")

    def has_add_permission(self, request):
        return False

    @admin.display(description="photo")
    def preview(self, photo, height=90):
        address = reverse("admin:photo-image", args=[photo.id])
        return format_html('<img src="{}" height="{}" alt="">', address, height)

    @admin.display(description="photo")
    def large_preview(self, photo):
        return self.preview(photo, height=420)

    def plants(self, photo):
        return ", ".join(str(sighting) for sighting in photo.sightings.all()) or "-"

    @admin.display(boolean=True, description="may be rare")
    def rare(self, photo):
        return photo.hides_location

    def get_urls(self):
        image = path(
            "<uuid:photo_id>/image/",
            self.admin_site.admin_view(self.send_image),
            name="photo-image",
        )
        return [image, *super().get_urls()]

    def send_image(self, request, photo_id):
        photo = get_object_or_404(Photo, id=photo_id)
        return FileResponse(photo.image.open("rb"), content_type="image/jpeg")

    @admin.action(description="Approve and publish")
    def approve(self, request, photos):
        self.set_status(request, photos, Photo.Status.APPROVED)

    @admin.action(description="Reject and hide")
    def reject(self, request, photos):
        self.set_status(request, photos, Photo.Status.REJECTED)

    def set_status(self, request, photos, status):
        for photo in photos:
            photo.status = status
            photo.save(update_fields=["status"])
            publish(photo)
        self.message_user(request, f"{len(photos)} photos are now {status}.")

    @admin.action(description="Ask Pl@ntNet again")
    def identify_again(self, request, photos):
        for photo in photos.filter(sightings=None):
            identify(photo, photo.image.open("rb").read())
            publish(photo)
        self.message_user(request, "Done. Photos that already have a plant name were skipped.")

    def save_model(self, request, photo, form, change):
        super().save_model(request, photo, form, change)
        publish(photo)

    def delete_model(self, request, photo):
        remove(photo)

    def delete_queryset(self, request, photos):
        for photo in photos:
            remove(photo)
