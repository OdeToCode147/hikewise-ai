"""Turns raw source values into clean ones. No database work happens here."""

from datetime import datetime
from zoneinfo import ZoneInfo

MELBOURNE = ZoneInfo("Australia/Melbourne")


def clean_text(value):
    return (value or "").strip()


def clean_number(value):
    text = clean_text(value)
    return float(text) if text else None


def local_date(value):
    """The source stores Melbourne midnight as UTC, which looks a day early."""
    if not value:
        return None
    return datetime.fromisoformat(value).astimezone(MELBOURNE).date()


def fire_start_date(value):
    """Return None for 1 January, which the source uses for 'day unknown'."""
    start = datetime.strptime(str(value), "%Y%m%d").date()
    if (start.month, start.day) == (1, 1):
        return None
    return start


def clean_fire_type(value):
    fire_type = clean_text(value).lower()
    return fire_type if fire_type in ("bushfire", "burn") else "unknown"


def trail_fields(properties):
    return {
        "name": clean_text(properties["name"]),
        "stated_distance_km": clean_number(properties["w_distance"]),
        "stated_time_hours": clean_number(properties["w_time"]),
        "distance_basis": clean_text(properties["w_measure"]).lower(),
        "duration": clean_text(properties["w_durdesc"]),
        "grade": clean_text(properties["w_level"]),
        "experience": clean_text(properties["w_expert"]),
        "gradient": clean_text(properties["w_gradient"]),
        "steps": clean_text(properties["w_steps"]),
        "signage": clean_text(properties["qual_mark"]),
        "track_quality": clean_text(properties["qual_track"]),
        "walk_description": clean_text(properties["w_comment"]),
        "access_description": clean_text(properties["access_dsc"]),
        "comments": clean_text(properties["comments"]),
        "heritage_description": clean_text(properties["heritage_c"]),
        "closure_status": clean_text(properties["clos_stat"]),
        "closure_reason": clean_text(properties["clos_reas"]),
        "closure_description": clean_text(properties["clos_desc"]),
        "closure_start": local_date(properties["clos_start"]),
        "closure_expected_end": local_date(properties["clos_open"]),
    }


def fire_fields(properties):
    return {
        "fire_key": clean_text(properties["firekey"]),
        "name": clean_text(properties["name"]),
        "fire_type": clean_fire_type(properties["firetype"]),
        "treatment": clean_text(properties["treatment_type"]),
        "season": properties["season"],
        "start_date": fire_start_date(properties["start_date_int"]),
        "area_ha": properties["area_ha"],
    }
