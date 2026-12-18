import hashlib
import hmac
import secrets

from django.conf import settings
from django.contrib.gis.geos import Point
from django.core.files.base import ContentFile
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.response import Response

from config.visitors import VisitorLimit, visitor_address
from trails.models import Trail

from .gallery import describe_sighting, remove, write_gallery
from .images import BadImage, clean_image
from .models import Photo, Sighting, Vote
from .plantnet import identify
from .sections import MAX_DISTANCE_M, place_on_walk
from .votes import verdict, visitor_id

MAX_FILE_BYTES = 10 * 1024 * 1024


class PhotoInput(serializers.Serializer):
    image = serializers.FileField()
    caption = serializers.CharField(max_length=300, required=False, allow_blank=True)
    contributor = serializers.CharField(max_length=60, required=False, allow_blank=True)
    taken_on = serializers.DateField(required=False)
    latitude = serializers.FloatField(required=False, min_value=-90, max_value=90)
    longitude = serializers.FloatField(required=False, min_value=-180, max_value=180)
    # The person took the photo and agrees to share it.
    agreed = serializers.BooleanField()

    def validate_image(self, file):
        if file.size > MAX_FILE_BYTES:
            raise serializers.ValidationError("Please choose a photo under 10 MB.")
        return file

    def validate_taken_on(self, date):
        if date > timezone.localdate():
            raise serializers.ValidationError("This date is in the future.")
        return date

    def validate_agreed(self, agreed):
        if not agreed:
            raise serializers.ValidationError("Please agree to share your photo first.")
        return agreed

    def validate(self, data):
        if ("latitude" in data) != ("longitude" in data):
            raise serializers.ValidationError("Send both latitude and longitude.")
        return data


@api_view(["POST"])
def upload_photo(request, source_id):
    """Take in one photo, name the plant in it, and keep it private for review."""
    trail = get_object_or_404(Trail, source_id=source_id)
    form = PhotoInput(data=request.data)
    if not form.is_valid():
        return problem(next(iter(form.errors.values()))[0])
    data = form.validated_data

    location = section = None
    if "latitude" in data:
        location = Point(data["longitude"], data["latitude"], srid=4326)
        metres_away, section = place_on_walk(trail, location)
        if metres_away > MAX_DISTANCE_M:
            return problem(
                f"This photo was taken {metres_away / 1000:.1f} km from {trail.name}. "
                "Choose another walk, or share it without a location."
            )
    try:
        image = clean_image(data["image"])
    except BadImage as error:
        return problem(str(error))

    today = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
    if Photo.objects.filter(uploaded_at__gte=today).count() >= settings.PHOTOS_PER_DAY:
        return problem("We have enough photos for today. Please try tomorrow.", 429)
    if not VisitorLimit("photos", settings.PHOTOS_PER_VISITOR).allows(request):
        return problem("You have shared all your photos for today.", 429)

    delete_key = secrets.token_urlsafe(24)
    photo = Photo(
        trail=trail,
        caption=data.get("caption", ""),
        contributor=data.get("contributor", ""),
        taken_on=data.get("taken_on"),
        location=location,
        section=section,
        delete_key_hash=hash_key(delete_key),
    )
    photo.image.save(f"{photo.id}.jpg", ContentFile(image), save=False)
    photo.save()
    identify(photo, image)
    return Response({**describe_own(photo), "delete_key": delete_key}, status=201)


@api_view(["GET", "DELETE"])
def my_photo(request, photo_id):
    """Lets the person who sent a photo check on it or delete it, with their key."""
    photo = get_object_or_404(Photo, id=photo_id)
    key = request.headers.get("X-Delete-Key", "")
    if not hmac.compare_digest(hash_key(key), photo.delete_key_hash):
        # The same answer as for a photo that does not exist, to give nothing away.
        return Response(status=404)
    if request.method == "DELETE":
        remove(photo)
        return Response(status=204)
    return Response(describe_own(photo))


@api_view(["POST"])
def vote(request, sighting_id):
    """Agree or disagree with the plant name on a published photo."""
    sighting = get_object_or_404(
        Sighting, id=sighting_id, photo__status=Photo.Status.APPROVED
    )
    agrees = request.data.get("agrees")
    if not isinstance(agrees, bool):
        return problem("Send agrees as true or false.")
    if not VisitorLimit("votes", settings.VOTES_PER_VISITOR).allows(request):
        return problem("You have voted enough for today.", 429)
    # Voting again changes your vote. It never adds a second one.
    Vote.objects.update_or_create(
        sighting=sighting,
        visitor=visitor_id(visitor_address(request)),
        defaults={"agrees": agrees},
    )
    write_gallery()
    return Response({"verdict": verdict(sighting), "votes": sighting.votes.count()})


def describe_own(photo):
    return {
        "id": str(photo.id),
        "trail": photo.trail.name,
        "status": photo.status,
        "identified": photo.identified,
        "location_hidden": photo.hides_location,
        "section": photo.section,
        "plants": [
            describe_sighting(sighting)
            for sighting in photo.sightings.select_related("plant")
        ],
    }


def hash_key(key):
    return hashlib.sha256(key.encode()).hexdigest()


def problem(message, status=400):
    return Response({"message": str(message)}, status=status)
