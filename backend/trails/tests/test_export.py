import json

from django.core.management import call_command


def test_site_files_match_the_api_and_old_walks_are_removed(
    client, loaded_beeripmo, settings, tmp_path
):
    settings.SITE_DATA_DIR = tmp_path
    removed = tmp_path / "trails" / "999" / "detail.json"
    removed.parent.mkdir(parents=True)
    removed.write_text("{}")

    call_command("export_site_data")

    walk = tmp_path / "trails" / "2250"
    for url, path in [
        ("/api/trails/", tmp_path / "trails.json"),
        ("/api/trails/2250/fires/", walk / "fires.json"),
        ("/api/trails/2250/", walk / "detail.json"),
    ]:
        assert json.loads(path.read_text(encoding="utf-8")) == client.get(url).json()
    assert b"<gpx" in (walk / "track.gpx").read_bytes()
    assert not removed.exists()
