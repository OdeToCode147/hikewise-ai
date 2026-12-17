from django.contrib.gis.db import models


class Dataset(models.Model):
    """Where a set of rows came from, so every fact can be traced and credited."""

    key = models.SlugField(unique=True)
    title = models.CharField(max_length=200)
    source_url = models.URLField()
    licence = models.CharField(max_length=50)
    attribution = models.TextField()
    fetched_at = models.DateTimeField()

    def __str__(self):
        return self.title


class Trail(models.Model):
    dataset = models.ForeignKey(Dataset, on_delete=models.PROTECT)
    source_id = models.CharField(max_length=20, unique=True)
    # False when the latest download no longer lists this walk. We keep the row
    # because some walks are moving to another land manager.
    in_latest_source = models.BooleanField(default=True)

    name = models.CharField(max_length=200)
    geometry = models.MultiLineStringField(srid=4326)
    mapped_length_m = models.FloatField()

    # What the official source says. Blank means the source does not say.
    stated_distance_km = models.FloatField(null=True)
    stated_time_hours = models.FloatField(null=True)
    distance_basis = models.CharField(max_length=20, blank=True)  # "return" or "one way"
    duration = models.CharField(max_length=50, blank=True)
    grade = models.CharField(max_length=50, blank=True)
    experience = models.CharField(max_length=100, blank=True)
    gradient = models.CharField(max_length=100, blank=True)
    steps = models.CharField(max_length=100, blank=True)
    signage = models.CharField(max_length=100, blank=True)
    track_quality = models.CharField(max_length=100, blank=True)

    walk_description = models.TextField(blank=True)
    access_description = models.TextField(blank=True)
    comments = models.TextField(blank=True)
    heritage_description = models.TextField(blank=True)

    # The official notice, copied as it is. An empty status does NOT mean open.
    closure_status = models.CharField(max_length=50, blank=True)
    closure_reason = models.CharField(max_length=50, blank=True)
    closure_description = models.TextField(blank=True)
    closure_start = models.DateField(null=True)
    closure_expected_end = models.DateField(null=True)

    fires = models.ManyToManyField("Fire", through="TrailFire", related_name="trails")

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Fire(models.Model):
    dataset = models.ForeignKey(Dataset, on_delete=models.PROTECT)
    source_id = models.CharField(max_length=50, unique=True)

    # One burn can be stored as many shapes that share a fire_key.
    # It is blank for more than half of the rows, so it cannot be the ID.
    fire_key = models.CharField(max_length=50, blank=True, db_index=True)

    name = models.CharField(max_length=200, blank=True)
    fire_type = models.CharField(max_length=20)  # "bushfire", "burn" or "unknown"
    treatment = models.CharField(max_length=100, blank=True)
    season = models.IntegerField(db_index=True)
    # Empty when the source only knows the year (it stores these as 1 January).
    start_date = models.DateField(null=True)
    area_ha = models.FloatField()
    geometry = models.MultiPolygonField(srid=4326)

    class Meta:
        ordering = ["-season", "name"]

    def __str__(self):
        return f"{self.name or 'Unnamed'} ({self.season})"


class TrailSection(models.Model):
    """Part of a walk, and the season it last burnt. Together, the sections of a
    walk cover all of it, so the map can colour the whole line."""

    trail = models.ForeignKey(Trail, on_delete=models.CASCADE, related_name="sections")
    last_burnt = models.IntegerField(null=True)  # None: no recorded fire
    geometry = models.MultiLineStringField(srid=4326)

    class Meta:
        ordering = ["trail_id", models.F("last_burnt").desc(nulls_last=True)]


class TrailFire(models.Model):
    """A fire shape that crosses a trail, and how much of the trail it covers."""

    trail = models.ForeignKey(Trail, on_delete=models.CASCADE)
    fire = models.ForeignKey(Fire, on_delete=models.CASCADE)
    overlap_m = models.FloatField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["trail", "fire"], name="unique_trail_fire")
        ]
