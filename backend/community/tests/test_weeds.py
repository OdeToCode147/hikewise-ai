import pytest

from community.plants import find_plant, load_plants
from community.weeds import load_weeds

from .conftest import ROWS, row


def weed(name, rating="High Risk", declared="no"):
    return {"name": name, "rating": rating, "declared": declared}


@pytest.mark.parametrize(
    ("rating", "status"),
    [
        ("Very High Risk", "invasive"),
        ("High Risk", "invasive"),
        ("Moderately High Risk", "introduced"),
        ("Lower Risk", "introduced"),
    ],
)
def test_only_high_ratings_count_as_invasive(plants, rating, status):
    load_weeds([weed("Ulex europaeus", rating, "yes")])

    gorse = find_plant("Ulex europaeus")
    assert (gorse.status, gorse.weed_rating) == (status, rating)
    assert gorse.is_declared_weed is True


def test_native_and_threatened_plants_are_never_called_invasive(plants):
    # Some native plants spread outside their own area, so they are on the list too.
    load_weeds([weed("Acacia dealbata"), weed("Caladenia rosella")])

    assert find_plant("Acacia dealbata").status == "native"
    assert find_plant("Caladenia rosella").status == "threatened"


def test_matches_older_names_but_the_plants_own_name_wins(plants):
    load_weeds([weed("Racosperma dealbatum", "Medium Risk")])
    assert find_plant("Acacia dealbata").weed_rating == "Medium Risk"

    load_weeds([weed("Racosperma dealbatum", "Lower Risk"), weed("Acacia dealbata")])
    assert find_plant("Acacia dealbata").weed_rating == "High Risk"


def test_a_rating_for_one_form_uses_the_milder_one(plants):
    matched = load_weeds(
        [
            weed("Ulex europaeus subsp. latebracteatus", "Very High Risk"),
            weed("Ulex europaeus subsp. europaeus", "Medium Risk"),
            weed("Plant that is not in Victoria"),
        ]
    )

    assert matched == 1
    assert find_plant("Ulex europaeus").weed_rating == "Medium Risk"


def test_hybrid_signs_are_ignored(plants):
    load_plants([*ROWS, row(20, "Salix ×sepulcralis", establishmentMeans="introduced")])
    load_weeds([weed("Salix X sepulcralis")])

    assert find_plant("Salix sepulcralis").status == "invasive"


def test_loading_again_clears_old_ratings(plants):
    load_weeds([weed("Ulex europaeus")])
    load_weeds([])

    assert find_plant("Ulex europaeus").weed_rating == ""


def test_the_common_name_for_blackberries_is_understood(plants):
    blackberry = row(21, "Rubus anglocandicans", establishmentMeans="introduced")
    load_plants([*ROWS, blackberry])
    load_weeds([weed("Rubus anglocandicans")])

    assert find_plant("Rubus fruticosus").status == "invasive"
