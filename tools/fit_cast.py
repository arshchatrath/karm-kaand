"""Transfer the two Studio sculpts onto the animated leads without changing any vertex IDs."""
import argparse
import json
import shutil
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image
from complexion import LANDMARKS, samples
from portraits import ROOT, ORIGINAL, digest, file_lock

BASE = ROOT/"qa/base-cast"
FROM = ROOT/"qa/portraits"
TO = BASE/"playable"
CAST = {"kabir":"male", "ira":"female", "ira-father":"male"}


def resample(name,sex):
    # Smooth projected depth fields at millimetre spacing. Occluded surfaces
    # (mouth interior and eyeballs) keep their original shape and weighting.
    from scipy.ndimage import gaussian_filter, map_coordinates
    eye,front,lip=LANDMARKS[name]
    path=FROM/(name+".babylon")
    data=json.loads(path.read_bytes())
    blob=bytearray(path.with_suffix(".bin").read_bytes())
    originally=bytes(blob)
    mesh=next(m for m in data["meshes"] if m["name"]==("solid" if name=="kabir" else "face"))
    def packed(key):
        start,count=mesh[key]
        return np.frombuffer(blob,"<f4",count,offset=start).reshape(-1,3)
    p=packed("positions")
    n=packed("normals")
    x,h,z=((p.astype(float)-[0,eye,front])*1000).T
    sx=.91 if name=="ira" else .96
    sy=lip/(.066 if name=="ira" else .070)
    def depth(points):
        grid=np.full((280,240),np.inf)
        valid=(abs(points[:,0])<119)&(abs(points[:,1])<139)
        a,b,c=points[valid].T
        np.minimum.at(grid,((b+140).round().astype(int),(a+120).round().astype(int)),c)
        weight=np.isfinite(grid)
        num=gaussian_filter(np.where(weight,grid,0.),3.7)
        return num/np.maximum(gaussian_filter(weight.astype(float),3.7),.0001)
    reference=np.load(BASE/(sex+"-sculpt.npy"))*1000*[sx,sy,sx]
    diff=depth(reference)-depth(np.column_stack((x,h,z)))
    # Preserve lid closure, the lip seam, nostril holes and the theatre of the brows.
    def region(cx,cy,w,r):
        return np.exp(-((abs(x)-cx)/w)**2-((h-cy)/r)**2)
    weight=np.clip((63-abs(x))/20,0,1)*np.clip((52-h)/26,0,1)*np.clip((h+112*sy)/20,0,1)
    weight*=np.clip((32-z)/25,0,1)*(1-region(30,0,24,12))*(1-region(0,-lip*1000,28,11))
    weight*=.45 if name=="ira-father" else .65
    field=gaussian_filter(np.clip(diff,-4.2,4.2),2.)
    coords=np.array([h+140,x+120])
    change=map_coordinates(field,coords,order=1)*weight
    p[:,2]+=change*.001
    dzdy,dzdx=np.gradient(field)
    # Transform authored normals by the inverse transpose of the local depth warp.
    for i,d in enumerate((dzdx,dzdy)):
        n[:,i]-=n[:,2]*map_coordinates(d,coords,order=1)*weight
    active=weight>0
    n[active]/=np.maximum(1e-6,np.linalg.norm(n[active],axis=1)[:,None])
    assert np.isfinite(p).all() and np.isfinite(n).all()
    assert 0 < np.max(abs(change)) < 3
    print(name, "moved vertices",int((abs(change)>.01).sum()),"max mm",round(abs(change).max(),2))
    (TO/(name+".bin")).write_bytes(blob)
    shutil.copy2(path, TO/path.name)
    return originally


def paint(name):
    # Keep all pigments in the skin mask. No eye whites, facial hair cards or clothing.
    key=name+("-face" if name.startswith("ira") else "")
    path=FROM/(key+"-colour.webp")
    pixels=np.array(Image.open(path))
    w,h=pixels.shape[1],pixels.shape[0]
    mask=np.asarray(Image.open(FROM/(key+"-surface.webp")).resize((w,h)))[:,:,2]
    cols,rows,x,y,z=samples(ORIGINAL,name,(w,h))
    i,j=rows.astype(int),cols.astype(int)
    gain=np.clip((mask[i,j].astype(float)-88)/100,0,1)
    gain*=np.clip((.041-z)/.024,0,1)*np.clip((.066-abs(x))/.014,0,1)
    gain*=np.clip((.106-abs(y))/.027,0,1)
    u=x/(.91 if name=="ira" else .96)
    v=y/(LANDMARKS[name][2]/(.066 if name=="ira" else .070))
    study=np.asarray(Image.open(BASE/(name+"-pigment.png")))
    s=study[np.clip(((.115-v)/.256*1280).astype(int),0,1279),
            np.clip(((u+.128)/.256*1280).astype(int),0,1279)].astype(float)
    old=pixels[i,j,:3].astype(float)
    gain*=np.clip((old.mean(axis=1)-48)/46,0,1)
    gain*=1-.93*np.exp(-((abs(u)-.033)/.02)**2-(v/.008)**2)
    tint=(.51 if name=="kabir" else .36)*gain[:,None]
    pixels[i,j,:3]=np.rint(old*(1-tint)+s*tint).clip(0,255)
    Image.fromarray(pixels).save(TO/path.name,quality=96,method=5,exact=True)


def make():
    TO.mkdir(exist_ok=True)
    originals={name:resample(name,sex) for name,sex in CAST.items()}
    paint("kabir")
    paint("ira")
    subprocess.run(["node","tools/order_cast.mjs"],cwd=ROOT,check=True)
    for name,raw in originals.items():
        path=TO/(name+".babylon")
        new=bytearray(path.with_suffix(".bin").read_bytes())
        for m in json.loads(path.read_bytes())["meshes"]:
            for key in ["positions","normals","indices"]:
                start,size=m[key]
                end=start+size*4
                new[start:end]=raw[start:end]
        assert new==raw,"Unexpected change to skinning, UVs or expression data"


def ship():
    lib=ORIGINAL.parent.parent
    def stamp(p):
        return dict(path=str(p.relative_to(ROOT) if p.is_relative_to(ROOT) else p).replace(chr(92),"/"),
                    sha256=digest(p),bytes=p.stat().st_size)
    record=dict(author="Blender Studio and community contributors",license="CC0-1.0",
        source="https://www.blender.org/download/demo-files/",version="Human Base Meshes v1.4.1",
        original=stamp(next((lib/"base-meshes").glob("*/*.blend"))),
        edits="Clothed male and female bases, 22-bone rigs, multires face sculpt, wardrobe, eyes, procedural hair and skin controls.",
        build=["tools/base_skin.py","tools/base_cast_blender.py","tools/base_rig.py"],
        maps=[stamp(BASE/f) for f in ("kabir-pigment.png","ira-pigment.png","iris.png")],
        masters={s:stamp(lib/"masters"/(s+".blend")) for s in ("male","female")},
        studies=[stamp(ROOT/"qa/character-sheets"/(n+".png")) for n in ("ira","kabir")],
        studyAuthor="Karm Kaand via OpenAI GPT Image 2",studyLicense="project-original",
        glasses="See characterModels.kabir.accessories")
    with file_lock("asset-manifest"):
        manifest=ROOT/"docs/assets.json"
        data=json.loads(manifest.read_bytes())
        data["blenderMasters"]=record
        cache=json.loads((BASE/"cache.json").read_bytes())
        for name,sex in CAST.items():
            model=data["characterModels"][name]
            model["transfer"]=dict(master=sex,script="tools/fit_cast.py",indexOrder="tools/order_cast.mjs",
                tool="meshoptimizer 1.3.0 (MIT)",source="https://github.com/zeux/meshoptimizer",
                edits="Transfer the Studio face depth to the existing rig, retaining vertex indices, weights, UVs and facial actions. Reorder opaque triangles only.",cache=cache[name])
            for item in model["files"]:
                p=TO/Path(item["path"]).name
                item.update(sha256=digest(p),shippedBytes=p.stat().st_size)
        for item in data["assets"]:
            if not item["path"].startswith("public/people/"):continue
            who=item.get("person")
            if who not in CAST:continue
            item["companionFiles"]=data["characterModels"][who]["files"]
            p=TO/Path(item["path"]).name
            if p.is_file() and p.suffix==".webp":
                item.update(sha256=digest(p),shippedBytes=p.stat().st_size,
                            pigmentTransfer="tools/fit_cast.py from blenderMasters")
        for p in TO.iterdir():
            if p.name in ("kabir-colour.webp","ira-face-colour.webp") or p.stem in CAST and p.suffix==".bin":
                shutil.copy2(p, ROOT/"public/people"/p.name)
        tmp=manifest.with_suffix(".cast.tmp")
        tmp.write_text(json.dumps(data,indent=2),encoding="utf8")
        tmp.replace(manifest)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ship",action="store_true")
    if parser.parse_args().ship:ship()
    else:make()

