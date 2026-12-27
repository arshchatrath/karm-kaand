"""docs/assets.json must describe exactly the images and models shipped in public/."""
import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "docs" / "assets.json").read_text(encoding="utf-8"))
ASSETS = MANIFEST["assets"]
MAPS = [a for a in ASSETS if a["license"] == "CC0-1.0"]
PREVIEW = "public/classroom-preview.jpg"
SKY = json.loads((ROOT / "docs" / "sky.json").read_text(encoding="utf-8"))["assets"]


def test_manifest_lists_every_shipped_texture_once():
    listed = sorted(a["path"] for a in ASSETS + SKY)
    shipped = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "public").rglob("*")
                     if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".glb", ".ktx2", ".hdr", ".env"})
    assert MANIFEST["version"] == 1
    assert listed == shipped


def test_preview_is_project_original_and_not_cleared_for_distribution():
    [preview] = [a for a in ASSETS if a["path"] == PREVIEW]
    assert {a["path"] for a in ASSETS if a not in MAPS and a["license"] != "CC-BY-4.0"} <= {PREVIEW, "public/room-light.webp"}
    assert preview["path"] == PREVIEW
    assert preview["license"] == "project-original"
    assert preview["underlyingLicense"] == "CC0-1.0"
    assert preview["redistribution"] is False
    assert preview["source"] == "qa/room.jpg"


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
    assert "CREDITS.txt" in (ROOT / "src" / "menu.js").read_text(encoding="utf-8")
