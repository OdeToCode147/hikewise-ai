from xml.etree import ElementTree

import pytest

from .conftest import load

NAMESPACE = {"g": "http://www.topografix.com/GPX/1/1"}


@pytest.mark.django_db
def test_gpx_has_the_mapped_line_and_credit(client, make_walk):
    load([make_walk(name="Salt & Pepper Track")], [])

    response = client.get("/api/trails/1/gpx/")

    assert response["Content-Type"] == "application/gpx+xml"
    assert 'filename="salt-pepper-track.gpx"' in response["Content-Disposition"]
    track = ElementTree.fromstring(response.content).find("g:trk", NAMESPACE)
    assert track.find("g:name", NAMESPACE).text == "Salt & Pepper Track"
    assert "CC BY 4.0" in track.find("g:desc", NAMESPACE).text
    points = track.findall("g:trkseg/g:trkpt", NAMESPACE)
    assert points[0].attrib == {"lat": "-37.500000", "lon": "145.000000"}


@pytest.mark.django_db
def test_gpx_for_unknown_walk_is_not_found(client):
    assert client.get("/api/trails/nope/gpx/").status_code == 404
