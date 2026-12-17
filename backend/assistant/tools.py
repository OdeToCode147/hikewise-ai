"""The four things the assistant can do. They only read, and never change data.

Every tool returns a list of Source, so every fact reaches the AI together with
the place it came from.
"""

from dataclasses import dataclass

from django.utils import timezone

from trails.fire_history import get_fire_history
from trails.models import Dataset, Trail

from .search import search_passages


@dataclass(frozen=True)
class Source:
    title: str
    url: str
    facts: list[str]  # each one gets its own ID


class ToolError(Exception):
    """Something the AI can fix, such as a wrong trail_id."""


LIMITS = Source(
    title="What Hikewise does not know",
    url="/about",
    facts=[
        "Hikewise has no weather forecast, no live fire warnings and no live closure "
        "updates, so it cannot say what conditions will be like on a given day.",
        "Hikewise cannot judge whether a walk is safe.",
        "Hikewise only covers 194 walks in Victoria's state forests. Walks in "
        "national parks are not included.",
    ],
)


def find_trail(name):
    words = name.split()
    trails = Trail.objects.select_related("dataset")
    for word in words:
        trails = trails.filter(name__icontains=word)
    matches = list(trails[:5]) if words else []
    if not matches:
        return [LIMITS]
    return [
        Source(
            title=f"Walks matching “{name}”",
            url=matches[0].dataset.source_url,
            facts=[f"{trail.name} (trail_id {trail.source_id})" for trail in matches],
        )
    ]


def get_trail_facts(trail_id):
    trail = get_trail(trail_id)
    distance = f"{trail.stated_distance_km:g} km {trail.distance_basis}".strip()
    details = [
        ("Distance", distance),
        ("Time", trail.duration.lower()),
        ("Grade", trail.grade),
        ("Experience", trail.experience),
        ("Gradient", trail.gradient),
        ("Steps", trail.steps),
        ("Track", trail.track_quality),
        ("Signs", trail.signage),
        ("Description", trail.walk_description),
        ("Getting there", trail.access_description),
        ("Notes", trail.comments),
        ("Heritage", trail.heritage_description),
    ]
    return [
        Source(
            title=f"{trail.name}, official walk record",
            url=trail.dataset.source_url,
            facts=[
                closure_fact(trail),
                *(f"{label}: {value}" for label, value in details if value),
            ],
        )
    ]


def closure_fact(trail):
    """The notice as it was published, plus what its dates mean today."""
    copied = long_date(timezone.localdate(trail.dataset.fetched_at))
    if not trail.closure_status:
        return (
            f"There was no closure notice in the copy downloaded on {copied}. "
            "This does not mean the walk is open."
        )
    parts = [
        f"Official notice: {trail.closure_status}.",
        f"Reason: {trail.closure_reason.lower()}." if trail.closure_reason else "",
        trail.closure_description,
        f"Started {long_date(trail.closure_start)}." if trail.closure_start else "",
    ]
    end = trail.closure_expected_end
    if end:
        parts.append(f"Expected to end {long_date(end)}.")
        if end < timezone.localdate():
            parts.append(
                "That date has passed, but the notice was still in the copy "
                f"downloaded on {copied}. Hikewise does not know if the walk has "
                "reopened."
            )
    return " ".join(part for part in parts if part)


def get_fire_history_of_trail(trail_id):
    trail = get_trail(trail_id)
    fires = get_fire_history(trail)
    if fires:
        count = len(fires)
        facts = [
            f"{count} recorded {'fire crosses' if count == 1 else 'fires cross'} "
            f"{trail.name}. Records can have gaps, especially for older fires.",
            "Each fire area is a mapped outline. It does not mean everything inside it "
            "burnt.",
            *(describe_fire(fire) for fire in fires),
        ]
    else:
        facts = [
            f"No recorded fire crosses {trail.name}. Records can have gaps, "
            "especially for older fires."
        ]
    return [
        Source(
            title=f"{trail.name}, fire history",
            url=Dataset.objects.get(key="fires").source_url,
            facts=facts,
        )
    ]


FIRE_TYPES = {
    "bushfire": "bushfire",
    "burn": "planned burn",
    "unknown": "fire, type not recorded",
}


def describe_fire(fire):
    when = (
        f"started {long_date(fire['start_date'])}"
        if fire["start_date"]
        else "start date not recorded"
    )
    name = f"named {fire['name']}" if fire["name"] else "no name recorded"
    return (
        f"Fire season {fire['season']} (July {fire['season'] - 1} to June "
        f"{fire['season']}): {FIRE_TYPES[fire['type']]}, {name}, {when}. Its mapped "
        f"area covers {fire['overlap_m'] / 1000:.1f} km of the track "
        f"({fire['overlap_percent']:g}%)."
    )


def search_documents(query):
    passages = search_passages(query)
    if not passages:
        return [LIMITS]
    return [
        Source(
            title=": ".join(
                part for part in (passage.document.title, passage.heading) if part
            ),
            url=passage.document.url,
            facts=[passage.text],
        )
        for passage in passages
    ]


def get_trail(trail_id):
    trail = Trail.objects.select_related("dataset").filter(source_id=trail_id).first()
    if trail is None:
        raise ToolError(
            f"There is no walk with trail_id {trail_id}. Use find_trail to look it up."
        )
    return trail


def long_date(date):
    return f"{date.day} {date:%B %Y}"


TOOLS = {
    "find_trail": find_trail,
    "get_trail_facts": get_trail_facts,
    "get_fire_history": get_fire_history_of_trail,
    "search_documents": search_documents,
}


def describe_tool(name, description, argument, argument_description):
    return {
        "name": name,
        "description": description,
        "strict": True,  # the API then guarantees the argument is there
        "input_schema": {
            "type": "object",
            "properties": {
                argument: {"type": "string", "description": argument_description}
            },
            "required": [argument],
            "additionalProperties": False,
        },
    }


# What the AI is told about each tool.
TOOL_DESCRIPTIONS = [
    describe_tool(
        "find_trail",
        "Find a walk's trail_id from its name. Only needed when the question is about "
        "a different walk from the one on screen.",
        "name",
        "All or part of the walk's name, such as Beeripmo",
    ),
    describe_tool(
        "get_trail_facts",
        "Get the official record of a walk: closure notice, distance, time, grade, "
        "experience needed and description.",
        "trail_id",
        "The walk's trail_id, such as 2250",
    ),
    describe_tool(
        "get_fire_history",
        "Get every recorded bushfire and planned burn that crossed a walk, newest "
        "first, with how much of the track each one covered.",
        "trail_id",
        "The walk's trail_id, such as 2250",
    ),
    describe_tool(
        "search_documents",
        "Search Parks Victoria pages by meaning. They cover hiking safety, what to "
        "pack, bushfire, storms and floods, campfires, track grades, and the fire "
        "recovery of Mount Buangor National Park, which Beeripmo Walk passes through.",
        "query",
        "What the person wants to know, in their own words. Search once for each topic, "
        "and do not add words such as hiking or walk, which match almost everything.",
    ),
]
