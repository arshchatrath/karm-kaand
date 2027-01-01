"""docs/assets.json must describe exactly the images and models shipped in public/."""
import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "docs" / "assets.json").read_text(encoding="utf-8"))
ASSETS = MANIFEST["assets"]
MAPS = [a for a in ASSETS if a["license"] == "CC0-1.0"]
BAKED = [a for a in ASSETS if a["channel"] == "baked light"]
PLACES = sorted({a.get("place", "exterior") for a in BAKED})
PREVIEW = "public/classroom-preview.jpg"
LOOSE = [a for a in ASSETS if a["channel"] == "loose model"]
CARRIED = [a for a in ASSETS if a["channel"] == "carried prop"]
DIALOGUE = [a for a in ASSETS if a["channel"] == "dialogue"]
CITY_MAP = [a for a in ASSETS if a["channel"] == "city map"]
MIXAMO = [a for a in ASSETS if a["license"] == "Mixamo royalty-free"]
SKY = json.loads((ROOT / "docs" / "sky.json").read_text(encoding="utf-8"))["assets"]


def test_website_credits_match_the_project_manifest():
    credits = json.loads((ROOT / "website" / "credits.json").read_text(encoding="utf-8"))
    assert credits["assets"] == MANIFEST["websiteAssets"]


@pytest.mark.parametrize("key,base,folder", [
    ("websiteAssets", ROOT / "website", "assets"),
    ("reelAssets", ROOT, "src/reel/assets"),
])
def test_website_and_game_reel_have_independent_verified_assets(key, base, folder):
    entries = MANIFEST[key]
    shipped = [p.relative_to(base).as_posix() for p in (base / folder).rglob("*") if p.is_file()]
    assert sorted(item["path"] for item in entries) == sorted(shipped)
    for item in entries:
        assert item["license"] and item["source"] and item["author"]
        assert hashlib.sha256((base / item["path"]).read_bytes()).hexdigest() == item["sha256"], item["path"]


def test_website_walk_frames_match_their_record_and_index():
    walk = MANIFEST["websiteWalk"]
    assert json.loads((ROOT / "website/credits.json").read_text(encoding="utf-8"))["walk"] == walk
    index = json.loads((ROOT / "website/walk/walk.json").read_text(encoding="utf-8"))
    for name, record in walk["frames"].items():
        frames = sorted((ROOT / "website/walk" / name).glob("*.webp"))
        assert [f.stem for f in frames] == [f"{i:03d}" for i in range(index[name]["count"])]
        assert hashlib.sha256(b"".join(f.read_bytes() for f in frames)).hexdigest() == record["sha256"]


def test_mixamo_people_are_recorded_and_never_cleared_for_redistribution():
    people = {a["person"] for a in MIXAMO}
    cast = (ROOT / "src/people.js").read_text(encoding="utf-8")
    assert len(people) == 14 and all(name in cast for name in people)
    assert all(a["redistribution"] is False for a in MIXAMO)
    for name in people:
        for file in MANIFEST["characterModels"][name]["files"]:
            assert hashlib.sha256((ROOT / file["path"]).read_bytes()).hexdigest() == file["sha256"], file["path"]


def test_manifest_lists_every_shipped_texture_once():
    listed = sorted(a["path"] for a in ASSETS + SKY)
    shipped = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "public").rglob("*")
                     if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".glb", ".ktx2", ".hdr", ".env", ".wav", ".ogg"}
                     or (p.parent.name == "traffic" and p.suffix == ".babylon")
                     or p.name == "kabir-backpack.json")
    assert MANIFEST["version"] == 1
    assert listed == shipped


def test_preview_is_project_original_and_not_cleared_for_distribution():
    [preview] = [a for a in ASSETS if a["path"] == PREVIEW]
    guide = [a for a in ASSETS if a["channel"] == "guide still"]
    assert {a["path"] for a in guide} == {f"public/guide/{place}.webp" for place in
        ("classroom", "street", "basti", "rooftop", "house", "site", "junkyard", "office", "basti-night", "hall",
         "road", "platform", "studio")}
    for still in guide:
        assert still["license"] == "project-original" and still["redistribution"] is False
        assert hashlib.sha256((ROOT / still["source"]).read_bytes()).hexdigest() == still["sourceSha256"]
    assert {a["path"] for a in ASSETS if a not in MAPS and a["license"] != "CC-BY-4.0"
            and a not in BAKED + LOOSE + CARRIED + CITY_MAP + guide + MIXAMO + DIALOGUE
            and not (a.get("person") == "ira" and a["license"].startswith("Maker's direct permission"))} <= {PREVIEW, "public/room-light.webp", "public/map-icons.webp", "public/stairs-door.webp"}
    assert preview["path"] == PREVIEW
    assert preview["license"] == "project-original"
    assert preview["underlyingLicense"] == "CC0-1.0"
    assert preview["redistribution"] is False
    assert preview["source"] == "qa/room.jpg"


def test_dialogue_has_matching_captions_and_release_provenance():
    lines = json.loads((ROOT / "src" / "voiced-lines.json").read_text(encoding="utf-8"))
    assert {asset["name"] for asset in DIALOGUE} == set(lines)
    assert all(line["speaker"] and line["text"] for line in lines.values())
    for asset in DIALOGUE:
        assert not asset["redistribution"]
        if asset["license"] != "release rights unconfirmed":
            assert asset["license"] == "Gnani account plan terms not on file"
            assert asset["releaseDecision"] and asset["terms"].startswith("https://")


def test_city_map_is_one_recorded_project_original():
    [city] = CITY_MAP
    source = (ROOT / city["source"]).read_bytes()

    assert city["path"] == "public/guide/city-map.webp"
    assert city["source"] == "docs/reference/karm-kaand-city-map-drawn.png"
    assert city["license"] == "project-original" and city["redistribution"] is False
    assert hashlib.sha256(source).hexdigest() == city["sourceSha256"]
    assert len(source) == city["sourceBytes"] == city["originalBytes"]
    assert (ROOT / city["prompt"]).is_file() and city["terms"]


@pytest.mark.parametrize("asset", ASSETS, ids=[a["path"] for a in ASSETS])
def test_asset_hash_size_and_metadata(asset):
    data = (ROOT / asset["path"]).read_bytes()

    assert hashlib.sha256(data).hexdigest() == asset["sha256"]
    assert len(data) == asset["shippedBytes"]
    if asset["modifications"] == "none":
        assert asset["originalBytes"] == asset["shippedBytes"]
    assert asset["name"] and asset["channel"] and asset["authors"]
    assert isinstance(asset["attribution"], bool)


@pytest.mark.parametrize("asset", MAPS, ids=[a["path"] for a in MAPS])
def test_cc0_map_provenance(asset):
    assert asset["redistribution"] is True
    assert asset["source"].startswith("https://")
    assert asset["url"].startswith("https://")


def test_sky_hdri_is_verified_cc0_and_used_by_the_game():
    [sky] = SKY
    data = (ROOT / sky["path"]).read_bytes()

    assert data.startswith(b"#?RADIANCE")
    assert hashlib.sha256(data).hexdigest() == sky["sha256"]
    assert hashlib.md5(data).hexdigest() == sky["upstreamMd5"]
    assert len(data) == sky["originalBytes"] == sky["shippedBytes"]
    assert sky["license"] == "CC0-1.0" and sky["redistribution"] is True
    assert all(sky["permissions"][key] for key in ("commercialUse", "modification", "redistribution"))
    assert sky["source"].startswith("https://polyhaven.com/a/")
    assert sky["url"].startswith("https://dl.polyhaven.org/")
    assert Path(sky["path"]).name in (ROOT / "src" / "sky.js").read_text(encoding="utf-8")


def test_room_light_bake_is_complete():
    info = json.loads((ROOT / "public" / "room-light.json").read_text(encoding="utf-8"))
    size = (ROOT / "public" / "room-light.bin").stat().st_size
    end = 0
    for mesh in info["meshes"]:
        assert mesh["offset"] == end
        end += (mesh["vertices"] * 2 + mesh["indices"]) * 4
    assert end == size and info["range"] > 0


def test_every_cc_by_author_is_credited_in_the_game():
    credits = (ROOT / "public" / "CREDITS.txt").read_text(encoding="utf-8")
    models = [a for a in ASSETS if a["license"] == "CC-BY-4.0"]
    assert models
    for asset in models:
        assert asset["attribution"] is True
        assert asset["source"] in credits and all(author in credits for author in asset["authors"])
    for asset in ASSETS:  # models and textures inside a baked place or person
        for used in asset.get("underlyingSources", []):
            if "Attribution" in used["license"] or "BY" in used["license"]:
                assert used["url"] in credits and used["author"] in credits, used
    assert "CREDITS.txt" in (ROOT / "src" / "menu.js").read_text(encoding="utf-8")


def test_loose_models_are_project_original_and_used():
    places = (ROOT / "src" / "place.js").read_text(encoding="utf-8")
    for asset in LOOSE:
        assert asset["license"] == "project-original" and (ROOT / asset["source"]).is_file()
        assert Path(asset["path"]).name in places


@pytest.mark.parametrize("prefix", PLACES)
def test_baked_place_data_is_complete(prefix):
    public = ROOT / "public"
    info = json.loads((public / f"{prefix}.json").read_text(encoding="utf-8"))
    size = (public / f"{prefix}.bin").stat().st_size
    extra = {"floors", "climbs", "drops", "cameras", "siteBoards"} if prefix == "site" else set()
    assert set(info) - {"detail"} - extra == {"version", "parts", "spawn", "walk", "obstacles", "entrance", "sky"}
    if prefix == "site" and "floors" in info:
        assert extra <= set(info)
        assert [floor["y"] for floor in info["floors"]] == [0, 3.62, 6.42]
        assert info["floors"][0]["walk"] == info["walk"]
        assert info["floors"][0]["obstacles"] == info["obstacles"]
        assert [(route["from"], route["to"]) for route in info["climbs"]] == [(0, 1), (1, 2)]
        assert [(route["from"], route["to"]) for route in info["drops"]] == [(2, 1), (1, 0)]
    names = {part["name"] for part in info["parts"]}
    for name, detail in info.get("detail", {}).items():  # optional close-up grain, read by src/street.js
        assert name in names and set(detail) == {"metres", "strength", "fade"}
        assert all(value > 0 for value in detail.values())
    assert info["version"] == 1
    end = 0
    for part in info["parts"]:
        assert part["positionsOffset"] == end
        assert part["uvsOffset"] == end + part["vertices"] * 12
        assert part["indicesOffset"] == part["uvsOffset"] + part["vertices"] * 8
        end = part["indicesOffset"] + part["indices"] * 4
        assert (public / part["texture"]).is_file()
    assert end == size
    assets = [a for a in BAKED if a.get("place", "exterior") == prefix]
    assert sorted(a["path"] for a in assets) == sorted(f"public/{part['texture']}" for part in info["parts"])
    assert all(a["license"] == "project-original" and a["redistribution"] is False for a in assets)
    assert all("place" in a or a["source"] == "tools/coaching.py" for a in assets)


def test_street_building_is_credited():
    assert "exterior" in PLACES
    assert "mirzaev3d" in (ROOT / "public" / "CREDITS.txt").read_text(encoding="utf-8")
