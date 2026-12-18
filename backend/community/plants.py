"""The official list of Victoria's plants, from VicFlora.

PlantNet names the plant in a photo. This list says what that plant means here:
native, introduced or threatened.
"""

import re

import requests
from django.db import transaction

from .models import Plant, PlantName

VICFLORA_URL = "https://vicflora.rbg.vic.gov.au"
ROWS_PER_REQUEST = 1000
# PlantNet only names species. Lower ranks matter when one of them is threatened.
LOWER_RANKS = {"subspecies", "variety", "form"}

# "Rubus fruticosus" is what most people, and Pl@ntNet, call every blackberry. VicFlora
# splits it into many look-alike species, all introduced, so use the most common one.
GROUP_NAMES = {"rubus fruticosus": "rubus anglocandicans"}

QUERY = """
query ($input: SearchInput) {
  search(input: $input) {
    meta { pagination { lastPage total } }
    docs {
      id scientificName taxonRank taxonomicStatus acceptedId parentId
      occurrenceStatus establishmentMeans degreeOfEstablishment ffg epbc
      preferredVernacularName family
    }
  }
}
"""


def fetch_plants():
    rows = {}
    page = last_page = 1
    while page <= last_page:
        response = requests.post(
            f"{VICFLORA_URL}/graphql",
            json={
                "query": QUERY,
                "variables": {
                    "input": {"q": "*:*", "rows": ROWS_PER_REQUEST, "page": page}
                },
            },
            timeout=60,
        )
        response.raise_for_status()
        body = response.json()
        if "errors" in body:
            raise RuntimeError(body["errors"][0]["message"])
        search = body["data"]["search"]
        rows |= {row["id"]: row for row in search["docs"]}
        last_page = search["meta"]["pagination"]["lastPage"]
        page += 1
    total = search["meta"]["pagination"]["total"]
    if len(rows) != total:
        raise RuntimeError(f"Expected {total} names, got {len(rows)}")
    return sorted(rows.values(), key=lambda row: row["id"])


def clean_name(name):
    """Lower case, single spaces, and no hybrid sign, so names compare fairly."""
    return re.sub(r"\s+", " ", name.replace("×", " ")).strip().lower()


@transaction.atomic
def load_plants(rows):
    """Add or update every plant. Old ones stay, because sightings may use them."""
    accepted = {
        row["id"]: row
        for row in rows
        if row["taxonomicStatus"] == "accepted" and row["taxonRank"] == "species"
    }
    with_threatened_form = {
        row["parentId"]
        for row in rows
        if row["taxonRank"] in LOWER_RANKS
        and row["taxonomicStatus"] == "accepted"
        and (row["ffg"] or row["epbc"])
    }
    fields = {
        "name": "scientificName",
        "common_name": "preferredVernacularName",
        "family": "family",
        "establishment": "establishmentMeans",
        "degree": "degreeOfEstablishment",
        "ffg": "ffg",
        "epbc": "epbc",
    }
    Plant.objects.bulk_create(
        [
            Plant(
                vicflora_id=row["id"],
                has_threatened_form=row["id"] in with_threatened_form,
                **{field: row[source] or "" for field, source in fields.items()},
            )
            for row in accepted.values()
        ],
        update_conflicts=True,
        unique_fields=["vicflora_id"],
        update_fields=[*fields, "has_threatened_form"],
        batch_size=1000,
    )

    names = {clean_name(row["scientificName"]): row["id"] for row in accepted.values()}
    old_names = {}
    for row in rows:
        # "Misapplied" names really belong to a different plant, so leave them out.
        if row["taxonomicStatus"] == "synonym" and row["acceptedId"] in accepted:
            old_names.setdefault(clean_name(row["scientificName"]), set()).add(
                row["acceptedId"]
            )
    for name, plants in old_names.items():
        # An old name that could mean two plants cannot be trusted.
        if name not in names and len(plants) == 1:
            names[name] = plants.pop()
    for group, member in GROUP_NAMES.items():
        if member in names:
            names[group] = names[member]
    PlantName.objects.all().delete()
    PlantName.objects.bulk_create(
        [PlantName(name=name, plant_id=plant_id) for name, plant_id in names.items()],
        batch_size=2000,
    )
    return len(accepted), len(names)


def find_plant(name):
    """Only an exact name counts. A near match could call a common plant endangered,
    or a native plant a weed."""
    match = PlantName.objects.select_related("plant").filter(name=clean_name(name))
    entry = match.first()
    return entry.plant if entry else None
