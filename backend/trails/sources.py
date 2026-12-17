"""Downloads walks and nearby fires from the Victorian Government map server."""

import requests

WFS_URL = "https://opendata.maps.vic.gov.au/geoserver/wfs"

WALKS = {
    "key": "walks",
    "title": "Recreation Tracks",
    "layer": "open-data-platform:recweb_tracks",
    "source_url": "https://discover.data.vic.gov.au/dataset/recreation-tracks",
    "licence": "CC BY 4.0",
    "attribution": (
        "Recreation Tracks © State of Victoria (Department of Energy, "
        "Environment and Climate Action), CC BY 4.0"
    ),
}

FIRES = {
    "key": "fires",
    "title": "Fire History Scar",
    "layer": "open-data-platform:fire_history_scar",
    "source_url": (
        "https://discover.data.vic.gov.au/dataset/"
        "fire-history-scar-records-of-fires-across-victoria-showing-the-fire-scars"
    ),
    "licence": "CC BY 4.0",
    "attribution": (
        "Fire History Scar © State of Victoria (Department of Energy, "
        "Environment and Climate Action), CC BY 4.0"
    ),
}

# About 500 m, so fires beside a walk are included as well.
PADDING_DEGREES = 0.005
WALKS_PER_REQUEST = 10


def fetch_features(layer, cql_filter):
    response = requests.post(
        WFS_URL,
        data={
            "service": "WFS",
            "version": "2.0.0",
            "request": "GetFeature",
            "typeNames": layer,
            "outputFormat": "application/json",
            "srsName": "EPSG:4326",
            "cql_filter": cql_filter,
        },
        timeout=180,
    )
    response.raise_for_status()
    # The server reports mistakes as XML with a success code, so .json() is
    # also our check that we really got data.
    body = response.json()
    features = body["features"]
    if body["numberMatched"] != len(features):
        raise RuntimeError(
            f"{layer}: expected {body['numberMatched']} rows, got {len(features)}"
        )
    return features


def fetch_walks():
    return fetch_features(WALKS["layer"], "w_activity='Y'")


def bounding_box(feature):
    points = [
        point for line in feature["geometry"]["coordinates"] for point in line
    ]
    longitudes = [point[0] for point in points]
    latitudes = [point[1] for point in points]
    return (
        min(longitudes) - PADDING_DEGREES,
        min(latitudes) - PADDING_DEGREES,
        max(longitudes) + PADDING_DEGREES,
        max(latitudes) + PADDING_DEGREES,
    )


def fetch_fires_near(walks):
    """Fetch fires around the walks instead of all 109,000 in the state."""
    fires = {}
    for start in range(0, len(walks), WALKS_PER_REQUEST):
        boxes = [bounding_box(walk) for walk in walks[start : start + WALKS_PER_REQUEST]]
        cql_filter = " OR ".join(
            f"BBOX(geom,{west},{south},{east},{north},'EPSG:4326')"
            for west, south, east, north in boxes
        )
        # Walks share fires, so key by ID to drop repeats.
        for fire in fetch_features(FIRES["layer"], cql_filter):
            fires[fire["id"]] = fire
    return list(fires.values())
