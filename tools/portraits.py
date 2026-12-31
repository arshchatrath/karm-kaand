"""Stage character look development separately from the game. Use the shared Blender queue."""
import argparse
import copy
import hashlib
import json
import shutil
from pathlib import Path
from PIL import Image
from place import ROOT, SRC, blender, file_lock
from complexion import finish, LANDMARKS

CAST = ["kabir", "ira", "ira-father", "guard", "student-phone", "shopkeeper", "student-strap"]
ORIGINAL = SRC / "people" / "portraits" / "original"
STAGE = ROOT / "qa" / "portraits"
PUBLIC = ROOT / "public/people"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def proposals():
    qa = ROOT / "qa"
    wardrobe = json.loads((qa / "wardrobe-maps/provenance.json").read_bytes())
    for key, entry in wardrobe["outputs"].items():
        who = "ira-father" if key.startswith("ira-father") else "ira"
        materials = sorted(set(wardrobe["panel_materials"][who].values()))
        sources = [dict(wardrobe["fabric_sources"][m], title=m) for m in materials]
        channel = Path(key).stem.split("-")[-1]
        yield (qa/"wardrobe-maps"/key, entry["base_sha256"], entry["proposal_sha256"],
               "tools/wardrobe_maps.py", wardrobe["edits"][channel], sources)
    portraits = json.loads((qa / "portrait-maps/credits.json").read_bytes())
    for item in portraits["candidates"]:
        yield (ROOT/item["candidatePath"], item["baselineSha256"], item["sha256"],
               "tools/portrait_maps.py", item["modifications"],
               [s for s in item["underlyingSources"] if "license" in s])
    street = json.loads((qa / "street-faces/credits.json").read_bytes())
    for item in street["candidates"]:
        yield (qa/"street-faces"/item["path"], item["baselineSha256"], item["sha256"],
               "tools/street_faces.py", item["edit"], [street["sources"][k] for k in item["sources"]])


def stage():
    ORIGINAL.mkdir(parents=True, exist_ok=True)
    STAGE.mkdir(parents=True, exist_ok=True)
    for file in PUBLIC.iterdir():
        if file.name.startswith(("kabir", "police")):
            continue
        copy = ORIGINAL / file.name
        if not copy.exists():
            shutil.copy2(file, copy)
        if file.suffix == ".webp":
            shutil.copy2(copy, STAGE / file.name)
    for path, old, new, script, _, _ in proposals():
        if digest(ORIGINAL/path.name) != old or digest(path) != new:
            raise ValueError(f"Unexpected texture input for {path.name}")
        if script.endswith("wardrobe_maps.py"):
            with Image.open(path) as image:
                image.save(STAGE/path.name, quality=93, method=5, exact=True)
        else:
            shutil.copy2(path, STAGE/path.name)
    for folder, key in (("hair-maps","assets"),("kabir-wardrobe","assets"),("uniforms","outputs")):
        records = json.loads((ROOT/"qa"/folder/"credits.json").read_bytes())
        for record in records[key]:
            path = ROOT/record["path"]
            if path.suffix != ".webp":
                continue
            assert digest(path) == record["sha256"]
            if folder == "uniforms":
                with Image.open(path) as image:
                    image.save(STAGE/path.name, quality=92, method=5, exact=True)
            else:
                shutil.copy2(path, STAGE/path.name)
    for name in LANDMARKS:
        finish(ORIGINAL, STAGE, name)


def files(name):
    for f in STAGE.glob(name + "*"):
        if f.suffix not in (".babylon",".webp",".bin"):
            continue
        if name == "ira" and f.name.startswith("ira-father"):
            continue
        yield STAGE/f.name


def check(name):
    if name == "kabir":
        base = json.loads((ORIGINAL/"student-strap.babylon").read_bytes())
        actor = json.loads((STAGE/"kabir.babylon").read_bytes())
        assert base["skeletons"][0]["bones"] == actor["skeletons"][0]["bones"]
        assert len(actor["meshes"]) == 6
        size = sum(f.stat().st_size for f in files(name))
        assert size < 8_000_000, size
        print(name, size, "bytes")
        return
    before = json.loads((ORIGINAL/(name+".babylon")).read_bytes())
    after = json.loads((STAGE/(name+".babylon")).read_bytes())
    for m, n in zip(before["meshes"], after["meshes"], strict=True):
        for field in ("positions", "normals"):
            if "morphs" not in m:
                assert len(m.pop(field)) == len(n.pop(field))
            else:
                assert m[field] == n[field]
    guides = after["skeletons"][0]["metadata"].pop("fibres")
    assert guides and before == after, name
    if name.startswith("ira"):
        a = bytearray((ORIGINAL/(name+".bin")).read_bytes())
        b = (STAGE/(name+".bin")).read_bytes()
        for m in after["meshes"]:
            for field in ("positions", "normals"):
                offset, count = m[field]
                a[offset:offset+count*4] = b[offset:offset+count*4]
        assert a == b, "Only positions and normals may change"
    for f in files(name):
        if f.suffix == ".webp":
            with Image.open(f) as test, Image.open(ORIGINAL/f.name) as orig:
                test.load()
                assert test.size == orig.size
                if "A" in orig.getbands():
                    assert test.getchannel("A").tobytes() == orig.getchannel("A").tobytes()
    total = sum(f.stat().st_size for f in files(name))
    assert total <= (8_000_000 if name.startswith("ira") else 4_000_000), (name, total)
    print(name, total, "bytes", len(guides)//24, "guides")


def ship():
    for name in CAST:
        check(name)
    with file_lock("asset-manifest"):
        manifest = ROOT/"docs/assets.json"
        register = json.loads(manifest.read_bytes())
        edits = {p.name:(old, new, script, note, sources) for p,old,new,script,note,sources in proposals()}
        models = {}
        for name in CAST:
            blend = ORIGINAL.parent/(name+".blend")
            companions = [dict(path="public/people/"+p.name, shippedBytes=p.stat().st_size, sha256=digest(p))
                          for p in files(name) if p.suffix != ".webp"]
            models[name] = dict(source="tools/portraits_blender.py", author="Karm Kaand",
                license="See underlying character atlas licences and in-game credits",
                base={f["path"]:digest(ORIGINAL/Path(f["path"]).name) for f in companions} if name!="kabir"
                     else {"student-strap.babylon":digest(ORIGINAL/"student-strap.babylon")},
                modifications="Resculpted brow, cheek, nose and jaw volumes. Attached fine hair guides to the original rig.",
                files=companions, localBlendSha256=digest(blend),
                blenderTriangles=json.loads((STAGE/(name+".json")).read_bytes()))
        models["kabir"]["accessories"] = dict(script="tools/kabir_model.py",
            edits="Fitted TBM Glasses Frames 01, authored curls, wired earphones and young moustache.",
            author="spamrakuen", license="CC0-1.0", source="https://static.makehumancommunity.org/assets/assetpacks/glasses01.html",
            sha256=digest(next((SRC/"people/glasses01/clothes/spamrakuen_tbm_glasses_frames_01").glob("*.obj"))))
        register["assets"] = [r for r in register["assets"] if not r["path"].startswith(("public/people/kabir-", "public/people/police-"))]
        by_path = {r["path"]:r for r in register["assets"]}
        for photo in [*STAGE.glob("kabir-*.webp"), STAGE/"police-colour.webp"]:
            actor, suffix = photo.name.split("-",1)
            original = "student-strap" if actor=="kabir" else "guard"
            variant = copy.deepcopy(by_path["public/people/"+original+"-"+suffix])
            variant.update(name=photo.stem, person=actor, path="public/people/"+photo.name,
                           originalBytes=(ORIGINAL/(original+"-"+suffix)).stat().st_size)
            register["assets"].append(variant)
        additional = {}
        for folder, key, script in (("hair-maps","assets","hair_maps"),("kabir-wardrobe","assets","kabir_wardrobe"),("uniforms","outputs","uniforms")):
            records = json.loads((ROOT/"qa"/folder/"credits.json").read_bytes())
            for item in records[key]:
                additional[Path(item["path"]).name] = dict(script="tools/"+script+".py",
                    sha256=item["sha256"], source=item.get("source","qa/street-faces/guard-colour.webp"),
                    edits=item.get("modifications",records.get("edits")), sources=item.get("underlyingHairAndBrowSources",records.get("localSources",[])))
        for row in register["assets"]:
            path = Path(row["path"])
            if path.parent.as_posix() != "public/people":
                continue
            actor = row.get("person") or next(n for n in sorted(CAST, key=len, reverse=True) if path.name.startswith(n+"-"))
            row["companionFiles"] = models["guard" if actor=="police" else actor]["files"]
            file = STAGE/path.name
            row.update(sha256=digest(file), shippedBytes=file.stat().st_size)
            if path.name in additional:
                row["appearance"] = additional[path.name]
            if actor in LANDMARKS and path.name.endswith("colour.webp") and "strands" not in path.name:
                row["complexion"] = "tools/complexion.py, natural pigment variation on the original skin masks"
                if actor != "student-phone":
                    row["referenceStudy"] = dict(author="Karm Kaand via OpenAI GPT Image 2", license="project-original",
                        source="qa/character-sheets/"+actor+".png",
                        sha256=digest(ROOT/"qa/character-sheets"/(actor+".png")),
                        edits="Registered fine pigment detail on the skin mask, without global lighting.")
            if path.name in edits:
                old, new, script, note, sources = edits[path.name]
                file = STAGE/path.name
                row.update(sha256=digest(file), shippedBytes=file.stat().st_size,
                           portraitPass=dict(script=script, baseSha256=old, proposalSha256=new,
                                             edits=note, sources=sources, encoder="tools/portraits.py"))
        register["characterModels"] = models
        for name in CAST:
            for p in files(name):
                shutil.copy2(p, PUBLIC/p.name)
        shutil.copy2(STAGE/"police-colour.webp",PUBLIC/"police-colour.webp")
        tmp = manifest.with_suffix(".portrait.tmp")
        tmp.write_text(json.dumps(register, indent=2), encoding="utf8")
        tmp.replace(manifest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*", default=CAST)
    parser.add_argument("--samples", type=int, default=8)
    parser.add_argument("--size", type=int, default=640)
    parser.add_argument("--ship", action="store_true")
    args = parser.parse_args()
    if not set(args.names) <= set(CAST):
        parser.error("Unknown cast member")
    if args.ship:
        ship()
        raise SystemExit
    stage()
    for name in args.names:
        blender(Path(__file__).with_name("portraits_blender.py"), ORIGINAL, STAGE, args.samples, args.size, name)
        check(name)

