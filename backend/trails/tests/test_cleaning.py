from datetime import date

from trails.cleaning import clean_fire_type, clean_number, fire_start_date, local_date


def test_utc_timestamp_becomes_the_melbourne_date():
    assert local_date("2025-09-18T14:00:00Z") == date(2025, 9, 19)


def test_missing_closure_date_stays_empty():
    assert local_date(None) is None


def test_first_of_january_means_the_day_is_unknown():
    assert fire_start_date(19830101) is None


def test_real_fire_date_is_kept():
    assert fire_start_date(20240222) == date(2024, 2, 22)


def test_blank_fire_type_is_unknown_not_a_burn():
    assert clean_fire_type(" ") == "unknown"
    assert clean_fire_type(None) == "unknown"
    assert clean_fire_type("BUSHFIRE") == "bushfire"


def test_blank_number_is_empty_not_zero():
    assert clean_number("") is None
    assert clean_number("2.2") == 2.2
