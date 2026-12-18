import uuid

from django.contrib.gis.db import models
from django.core.files.storage import storages

from trails.models import Trail


# Chosen by us. The official list only gives the ratings.
INVASIVE_RATINGS = {"High Risk", "Very High Risk"}


class Plant(models.Model):
    """One plant that VicFlora accepts as found in Victoria."""

    vicflora_id = models.UUIDField(primary_key=True)
    name = models.CharField(max_length=200)
    common_name = models.CharField(max_length=200, blank=True)
    family = models.CharField(max_length=100, blank=True)
    # VicFlora's own words, such as "introduced" and "naturalised". They do not say
    # which introduced plants do harm. The weed rating does.
    establishment = models.CharField(max_length=30, blank=True)
    degree = models.CharField(max_length=30, blank=True)
    # Listed as threatened under Victorian law (ffg) or national law (epbc).
    ffg = models.CharField(max_length=50, blank=True)
    epbc = models.CharField(max_length=50, blank=True)
    # The plant itself is not listed, but one of its subspecies is. A photo cannot
    # tell them apart, so we treat it as possibly rare.
    has_threatened_form = models.BooleanField(default=False)
    # From Victoria's advisory list of environmental weeds. Empty when not on it.
    weed_rating = models.CharField(max_length=30, blank=True)
    # Declared a noxious weed under the Catchment and Land Protection Act.
    is_declared_weed = models.BooleanField(default=False)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def is_threatened(self):
        return bool(self.ffg or self.epbc)

    @property
    def status(self):
        if self.is_threatened:
            return "threatened"
        if self.establishment == "introduced" and self.weed_rating in INVASIVE_RATINGS:
            return "invasive"
        if self.establishment in ("native", "introduced"):
            return self.establishment
        return "uncertain"


class PlantName(models.Model):
    """Every name a plant goes by, so an older name still finds it."""

    name = models.CharField(max_length=200, unique=True)  # lower case
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, related_name="names")


def private_storage():
    return storages["private_photos"]


class Photo(models.Model):
    """A photo someone sent in. Nobody else sees it until it is approved."""

    class Status(models.TextChoices):
        WAITING = "waiting", "Waiting for review"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    trail = models.ForeignKey(Trail, on_delete=models.PROTECT, related_name="photos")
    image = models.ImageField(storage=private_storage)
    caption = models.CharField(max_length=300, blank=True)
    contributor = models.CharField(max_length=60, blank=True)
    taken_on = models.DateField(null=True)
    # Where it was taken, if the person shared it. Private when hides_location.
    location = models.PointField(srid=4326, null=True)
    section = models.PositiveIntegerField(null=True)  # which 1 km piece of the walk

    status = models.CharField(
        max_length=10, choices=Status, default=Status.WAITING, db_index=True
    )
    identified = models.BooleanField(default=False)  # did PlantNet answer?
    uploaded_at = models.DateTimeField(auto_now_add=True)
    # Only the person who uploaded the photo has the matching key.
    delete_key_hash = models.CharField(max_length=64)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self):
        return f"{self.trail}, {self.uploaded_at:%d %b %Y}"

    @property
    def hides_location(self):
        """Rare plants can be dug up or trampled, so never say exactly where."""
        return any(sighting.may_be_rare for sighting in self.sightings.all())


class Sighting(models.Model):
    """One plant that PlantNet thinks the photo may show."""

    photo = models.ForeignKey(Photo, on_delete=models.CASCADE, related_name="sightings")
    rank = models.PositiveIntegerField()  # 1 is the best match
    name = models.CharField(max_length=200)  # exactly what PlantNet said
    common_name = models.CharField(max_length=200, blank=True)
    score = models.FloatField()  # PlantNet's confidence, 0 to 1
    # Empty when VicFlora does not list this name.
    plant = models.ForeignKey(Plant, on_delete=models.SET_NULL, null=True)

    class Meta:
        ordering = ["photo", "rank"]

    def __str__(self):
        return f"{self.name} ({self.score:.0%})"

    @property
    def may_be_rare(self):
        plant = self.plant
        return bool(plant and (plant.is_threatened or plant.has_threatened_form))


class Vote(models.Model):
    """Someone agreeing or disagreeing with an identification."""

    sighting = models.ForeignKey(
        Sighting, on_delete=models.CASCADE, related_name="votes"
    )
    # A scrambled form of the visitor's address. It stops double votes, and the
    # address itself cannot be read back from it.
    visitor = models.CharField(max_length=64)
    agrees = models.BooleanField()
    voted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["sighting", "visitor"], name="one_vote_per_visitor"
            )
        ]
