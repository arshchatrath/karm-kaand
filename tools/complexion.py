"""Paint in the rest frame so freckles and age details follow the animated skin."""
import json
import numpy as np
from PIL import Image, ImageFilter

# eye line, front of the eyes, lip centre below them (metres)
LANDMARKS = {"kabir": (1.737,-.153,.071), "ira": (1.3996,-.120,.058),
             "ira-father": (1.5902,-.136,.069), "student-phone": (1.451,-.124,.061),
             "guard": (1.633,-.142,.069), "police": (1.633,-.142,.069)}

# Centre of the frontal study, eye line, half eye spacing and lip line at 540px wide.
SHEETS = {"ira": (246,124,30,182), "ira-father": (233,140,28,202),
          "kabir": (240,148,30,207), "guard": (256,115,24,166),
          "police": (260,134,24,182)}


def samples(root, name, size):
    path = root/({"kabir":"student-strap","police":"guard"}.get(name,name)+".babylon")
    packed = name.startswith("ira")
    obj = next(m for m in json.loads(path.read_bytes())["meshes"]
               if m["name"] == ("face" if packed else "solid"))
    def data(key, cols, fmt="<f4"):
        a = obj[key]
        if packed:
            a = np.fromfile(path.with_suffix(".bin"), fmt, a[1], offset=a[0])
        return np.asarray(a).reshape(-1, cols)
    eye, front, _ = LANDMARKS[name]
    points = data("positions",3) - [0., eye, front]
    tex = (data("uvs",2)*[1.,-1.] + [0.,1.])*size - .5
    faces = data("indices",3,"<u4")
    centre = points[faces].mean(axis=1)
    near = (abs(centre[:,0])<.1) & (abs(centre[:,1])<.137) & (centre[:,2]<.077)
    rows = []
    for face in faces[near]:
        a,b,c = tex[face]
        d,e = b-a,c-a
        det = d[0]*e[1]-d[1]*e[0]
        if abs(det)<.001:
            continue
        x0,y0 = np.maximum(0,np.floor(tex[face].min(0))).astype(int)
        x1,y1 = np.minimum(size,np.ceil(tex[face].max(0))+1).astype(int)
        y,x = np.mgrid[y0:y1,x0:x1]
        u = ((x-a[0])*e[1]-(y-a[1])*e[0])/det
        v = ((y-a[1])*d[0]-(x-a[0])*d[1])/det
        ok = (u>=0)&(v>=0)&(u+v<=1)
        if ok.any():
            weights = np.stack((1-u[ok]-v[ok],u[ok],v[ok]),axis=1)
            rows.append(np.column_stack((x[ok],y[ok],weights@points[face])))
    return np.concatenate(rows).T


def finish(root, stage, name):
    prefix = name + ("-face" if name.startswith("ira") else "")
    path = stage/(prefix+"-colour.webp")
    colour = np.array(Image.open(path))
    h,w = colour.shape[:2]
    mask = np.asarray(Image.open(stage/(("guard" if name=="police" else prefix)+"-surface.webp")).resize((w,h)))[:,:,2]
    cols, rows, x, y, z = samples(root,name,(w,h))
    i,j = rows.astype(int),cols.astype(int)
    rng = np.random.default_rng(519+len(name))
    old = name == "ira-father"
    weight = np.clip((mask[i,j].astype(float)-64)/140,0,1)
    weight *= np.clip((.066-z)/.036,0,1) * np.clip((.12-np.abs(y))/.025,0,1)
    px = colour[i,j,:3].astype(float)
    def area(a,b,rx,ry):
        return np.exp(-((abs(x)-a)/rx)**2 - ((y-b)/ry)**2)
    cheeks = area(.038,-.022,.022,.014)
    nose = area(0,-.032,.016,.016)
    socket = area(.03,-.007,.017,.0055)
    lips = area(.004,-LANDMARKS[name][-1],.019,.009)
    tone = np.outer(cheeks+.72*nose,[5.,-4.2,-4.])
    tone -= np.outer(socket,[13,15,12])
    tone += np.outer(lips,[7.,-10.,-8.])
    if name in SHEETS:
        # Only transfer fine pigment variation. Keep the scene lighting, expression
        # and eyelids independent of shadows, glasses and makeup in the reference.
        ref = Image.open(stage.parent/"character-sheets"/(name+".png")).convert("L")
        cx,cy,spacing,lip = SHEETS[name]
        u = ((cx+x*spacing/.030)*ref.width/540).astype(int).clip(0,ref.width-1)
        v = ((cy-y*(lip-cy)/LANDMARKS[name][2])*ref.width/540).astype(int).clip(0,ref.height-1)
        def blur(r):
            return np.asarray(ref.filter(ImageFilter.GaussianBlur(r)))[v,u].astype(float)
        grain = np.clip(blur(.35)-blur(2.6),-12,12)
        mottling = np.clip(blur(2.6)-blur(8),-9,9)
        safe = (1-area(.028,0,.033,.021))*(1-lips)
        tone += np.outer((grain*.94 + mottling*.55)*safe, [1,.94,.85])
        if name in ("ira","ira-father"):
            tint = [.94,.88,.85] if name=="ira" else [.87,.81,.76]
            colour[:,:,:3] = np.rint(colour[:,:,:3]*(1.-(mask[:,:,None]/255.)*(1.-np.array(tint)))).astype("uint8")
            px = colour[i,j,:3].astype(float)
    if name == "kabir":
        # Match the arms and neck as well as the face.
        colour[:,:,:3] = np.rint(colour[:,:,:3]*(1.-(mask[:,:,None]/255.)*[.10,.15,.18])).astype('uint8')
        px = colour[i,j,:3].astype(float)
        tone -= np.outer(area(.02,-.089,.043,.017),[6.,5.,3.])
    if old:
        lines = np.zeros_like(x)
        for level in (.031,.042,.049):
            dist = y-level+.003*np.cos(79*x)+.0006*np.sin(307*x+.35)
            lines += np.exp(-(dist/.0007)**2) - .45*np.exp(-((dist-.001)/.0007)**2)
        tone -= np.outer(lines*area(0,.04,.042,.04),[13.,10.,9.])
        tone -= np.outer(area(.018,.01,.017,.01),[17.,14.,13.])
        beard = np.clip((-y-.081+.67*abs(x))/.014,0.,1.)*(1-lips)
        tone -= np.outer(beard,[49.,38.,32.])
    # Deterministic, sparse spots spread over the bridge of the nose and upper cheeks.
    if name in ("ira","kabir"):
        for _ in range(145 if name=="ira" else 56):
            a = rng.uniform(-.056,.056)
            b = rng.normal(-.019,.006)
            r = rng.uniform(.00024,.0009)
            sample = (np.abs(x-a)<r*2)&(np.abs(y-b)<r*2)
            val = np.exp(-((x[sample]-a)**2+(y[sample]-b)**2)/r**2)
            tone[sample] -= np.outer(val*rng.uniform(.3,1.),[47.,43.,36.])
    tone += rng.normal(0,3.4,(len(i),1))
    colour[i,j,:3] = np.clip(px+weight[:,None]*tone,0,255).round().astype('uint8')
    Image.fromarray(colour).save(path,quality=93,method=5,exact=True)
    if old:
        # Keep scattered silvers on the dark swept-back hair and moustache.
        strands = stage/"ira-father-strands-colour.webp"
        atlas = np.array(Image.open(strands))
        rgb = atlas[:,:,:3]
        rgb[:] = np.minimum(255, rgb.astype(np.float32)*.52+[3.,1.,0.]).astype(np.uint8)
        Image.fromarray(atlas).save(strands,quality=91,method=5,exact=True)

