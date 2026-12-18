"""Official weed ratings, from Victoria's advisory list of environmental weeds (2022).

VicFlora says whether a plant is native or introduced. This list says how much harm
it can do, which is what "invasive" should mean.
"""

import re

from django.db import transaction

from .models import Plant, PlantName
from .plants import clean_name

# From least to most harmful. "Potential" means not found growing wild here yet.
RATINGS = [
    "Potential Risk",
    "Lower Risk",
    "Medium Risk",
    "Moderately High Risk",
    "High Risk",
    "Very High Risk",
]
LOWER_RANK = re.compile(r"\s(subsp|var|f|nothovar)\.\s.*$")


def weed_name(name):
    """The list writes a hybrid sign as a capital X."""
    return clean_name(re.sub(r"\bX\b", " ", name))


@transaction.atomic
def load_weeds(rows):
    """Save a rating on every plant we can match by name. Returns how many."""
    known = dict(PlantName.objects.values_list("name", "plant_id"))
    accepted = {
        clean_name(name): plant_id
        for plant_id, name in Plant.objects.values_list("vicflora_id", "name")
    }

    # How good each match is: 0 is the plant's own name, 1 an older name, and 2 a
    # rating that was given to one form of the plant only.
    best = {}
    for row in rows:
        name = weed_name(row["name"])
        species = LOWER_RANK.sub("", name)
        if name in accepted:
            quality, plant_id = 0, accepted[name]
        elif name in known:
            quality, plant_id = 1, known[name]
        elif species != name and species in accepted:
            quality, plant_id = 2, accepted[species]
        else:
            continue
        # When two ratings match equally well, the milder one is used, so that we
        # never call a plant worse than the list does.
        match = (quality, RATINGS.index(row["rating"]))
        if plant_id not in best or match < best[plant_id][0]:
            best[plant_id] = (match, row)

    Plant.objects.update(weed_rating="", is_declared_weed=False)
    plants = Plant.objects.in_bulk(best)
    for plant_id, plant in plants.items():
        _, row = best[plant_id]
        plant.weed_rating = row["rating"]
        plant.is_declared_weed = row["declared"] == "yes"
    Plant.objects.bulk_update(
        plants.values(), ["weed_rating", "is_declared_weed"], batch_size=500
    )
    return len(plants)
