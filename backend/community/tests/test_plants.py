import pytest

from community.plants import find_plant, load_plants

from .conftest import ROWS


@pytest.mark.parametrize(
    ("name", "status"),
    [
        ("Acacia dealbata", "native"),
        ("Ulex europaeus", "introduced"),
        ("Caladenia rosella", "threatened"),
    ],
)
def test_status_comes_from_the_official_list(plants, name, status):
    assert find_plant(name).status == status


def test_older_names_and_untidy_text_still_find_the_plant(plants):
    assert find_plant("Racosperma dealbatum").name == "Acacia dealbata"
    assert find_plant("  ACACIA   dealbata ").name == "Acacia dealbata"


@pytest.mark.parametrize(
    "name",
    [
        "Acacia dealbatum",  # nearly right. The first version accepted 60% alike.
        "Acacia",  # only the genus. The first version accepted this too.
        "Caladenia unknownii",  # a rare plant's relative is not itself rare
        "Acacia decurrens",  # a name once used for this plant by mistake
        "Old name",  # could mean two different plants
        "",
    ],
)
def test_uncertain_names_are_not_matched(plants, name):
    assert find_plant(name) is None


def test_a_species_with_a_threatened_form_is_marked(plants):
    plant = find_plant("Grevillea rosmarinifolia")

    assert (plant.status, plant.has_threatened_form) == ("native", True)
    assert find_plant("Acacia dealbata").has_threatened_form is False


def test_loading_again_updates_and_does_not_duplicate(plants):
    changed = [{**ROWS[0], "ffg": "Vulnerable"}, *ROWS[1:]]

    assert load_plants(changed) == (4, 5)
    assert find_plant("Acacia dealbata").status == "threatened"
