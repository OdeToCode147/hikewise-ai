"""Publishes approved photos as plain files.

Like the map, the gallery is served without our server, so it works while the
server sleeps. Waiting and rejected photos are never copied here.
"""

import json

from django.core.files.base import ContentFile
from django.core.files.storage import storages

from .models import Photo
from .votes import verdict

GALLERY_FILE = "gallery.json"


def public_name(photo):
    return f"{photo.id}.jpg"


def publish(photo):
    """Make the public copy match the photo's status, then update the list."""
    public = storages["public_photos"]
    name = public_name(photo)
    if photo.status == Photo.Status.APPROVED:
        if not public.exists(name):
            with photo.image.open("rb") as file:
                public.save(name, ContentFile(file.read()))
    elif public.exists(name):
        public.delete(name)
    write_gallery()


def remove(photo):
    """Delete a photo everywhere, at the request of the person who sent it."""
    public = storages["public_photos"]
    if public.exists(public_name(photo)):
        public.delete(public_name(photo))
    photo.image.delete(save=False)
    photo.delete()
    write_gallery()


def write_gallery():
    photos = (
        Photo.objects.filter(status=Photo.Status.APPROVED)
        .select_related("trail")
        .prefetch_related("sightings__plant", "sightings__votes")
        .order_by("-taken_on", "-uploaded_at")
    )
    content = json.dumps({"photos": [describe(photo) for photo in photos]})
    public = storages["public_photos"]
    if public.exists(GALLERY_FILE):
        public.delete(GALLERY_FILE)
    public.save(GALLERY_FILE, ContentFile(content.encode()))


def describe(photo):
    """What the public may see about a photo."""
    hidden = photo.hides_location
    return {
        "id": str(photo.id),
        "trail_id": photo.trail.source_id,
        "image": f"/photos/{public_name(photo)}",
        "caption": photo.caption,
        "contributor": photo.contributor,
        "taken_on": photo.taken_on.isoformat() if photo.taken_on else None,
        "location": (
            [round(photo.location.x, 5), round(photo.location.y, 5)]
            if photo.location and not hidden
            else None
        ),
        "section": None if hidden else photo.section,
        "location_hidden": hidden,
        "plants": [describe_sighting(sighting) for sighting in photo.sightings.all()],
    }


def describe_sighting(sighting):
    plant = sighting.plant
    return {
        "id": sighting.id,
        "name": sighting.name,
        "common_name": (plant and plant.common_name) or sighting.common_name,
        "score": round(sighting.score, 2),
        "verdict": verdict(sighting),
        "votes": len(sighting.votes.all()),
        "official": plant
        and {
            "name": plant.name,
            "family": plant.family,
            "status": plant.status,
            "ffg": plant.ffg,
            "epbc": plant.epbc,
            "has_threatened_form": plant.has_threatened_form,
            "weed_rating": plant.weed_rating,
            "is_declared_weed": plant.is_declared_weed,
            "url": f"https://vicflora.rbg.vic.gov.au/flora/taxon/{plant.pk}",
        },
    }
