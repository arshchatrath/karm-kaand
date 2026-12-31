"""Fitted CC0 spectacles and original curls and wired earbuds, in the existing character's rest space."""
import math
import random
from mathutils import Vector
import numpy as np

TINT = {
    "frames": ((.009, .007, .006), .32),
    "earphones": ((.83, .81, .76), .45),
    "curls": ((.008, .005, .004), .82),
    "moustache": ((.022, .013, .008), .68),
}


class Piece:
    def __init__(self, name):
        self.name = name
        self.vertices, self.faces = [], []

    def tube(self, path, radii, sides=6):
        first = len(self.vertices)
        path = list(map(Vector, path))
        u = None
        for i, (p, radius) in enumerate(zip(path, radii, strict=True)):
            tangent = (path[min(i+1,len(path)-1)]-path[max(0,i-1)]).normalized()
            if u is None:
                u = tangent.orthogonal()
            u = (u - tangent*u.dot(tangent)).normalized()
            v = tangent.cross(u)
            for j in range(sides):
                a = math.tau*j/sides
                self.vertices.append(list(p + radius*(math.cos(a)*u+math.sin(a)*v)))
                if i:
                    x = first+(i-1)*sides+j
                    y = first+(i-1)*sides+(j+1)%sides
                    self.faces.extend(((x,y,x+sides),(x+sides,y,y+sides)))

    def export(self, template, bones):
        p = np.asarray(self.vertices)
        t = np.asarray(self.faces)
        normals = np.zeros_like(p)
        # Coordinates swap Y/Z when entering Blender.
        t = t[:, [0,2,1]]
        f = np.cross(p[t[:,2]]-p[t[:,0]], p[t[:,1]]-p[t[:,0]])
        for k in range(3):
            np.add.at(normals, t[:,k], f)
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1.e-12)
        idx = {bone["name"]:i for i,bone in enumerate(bones)}
        joints, weights = [], []
        for _, y, _ in p:
            if self.name != "earphones" or y > 1.68:
                a, b, blend = "head", "head", 0
            else:
                chain = [(1.68,"head"),(1.56,"neck_01"),(1.43,"spine_03"),
                         (1.29,"spine_02"),(1.12,"spine_01"),(.93,"pelvis")]
                for (top, a), (bottom, b) in zip(chain,chain[1:]):
                    if y >= bottom:
                        break
                blend = min(1,max(0,(top-y)/(top-bottom)))
            joints.extend((idx[a],idx[b],0,0))
            weights.extend((1-blend,blend,0,0))
        return dict(template,name=self.name,id=self.name,positions=p.ravel().tolist(),
                    normals=normals.ravel().tolist(),uvs=[0.]*(len(p)*2),indices=t.ravel().tolist(),
                    matricesIndices=joints,matricesWeights=weights)


def spectacles(library):
    # TBM Glasses Frames 01 by spamrakuen. The lens openings are left clear.
    file = next((library/"glasses01/clothes/spamrakuen_tbm_glasses_frames_01").glob("*.obj"))
    frame = Piece("frames")
    for line in file.read_text().splitlines():
        if line.startswith("v "):
            x,y,z = map(float,line.split()[1:4])
            frame.vertices.append([x*.098,1.729+(y-7.24)*.087,-.17+(1.46-z)*.108])
        elif line.startswith("f "):
            vs = [int(s.split("/")[0])-1 for s in line.split()[1:]]
            for i in range(1,len(vs)-1):
                frame.faces.append([vs[0],vs[i+1],vs[i]])
    return frame


def earphones():
    part = Piece("earphones")
    for sign in [-1,1]:
        part.tube([(sign*x,1.709,-.057) for x in (.072,.076,.081,.084,.085)],
                  [.001,.006,.0065,.005,.0005],12)
        part.tube([(sign*.082,y,-.058) for y in (1.712,1.707,1.694,1.69)],
                  [.002,.003,.002,.001],8)
        path = [(.082*sign,1.693,-.058),(.082*sign,1.645,-.082),(.076*sign,1.58,-.119),
                (.063*sign,1.519,-.148),(.042*sign,1.46,-.168),(.02,1.403,-.18)]
        part.tube(path,[.00095]*len(path))
    part.tube([(.02,1.406,-.18),(.022,1.38,-.183),(.029,1.31,-.177),(.051,1.24,-.17),
               (.089,1.16,-.166),(.113,1.09,-.162),(.117,1.055,-.133)], [.0012]*7)
    part.tube([(.02,1.406,-.18),(.02,1.401,-.18),(.022,1.381,-.183),(.022,1.378,-.183)],
              [.0015,.003,.003,.0015],8)
    return part


def curls(rng, highlights=None):
    part = Piece("curls")
    # Overlapping helical locks grow out of a fitted ellipsoid. Shorter at the temples.
    for i in range(415):
        a = i*2.39996
        v = (i+.5)/415
        r = math.sqrt(1-v*v)
        n = Vector((r*math.cos(a),v,r*math.sin(a)))
        anchor = Vector((n.x*.076,1.797+n.y*.071,-.050+n.z*.105))
        u = n.orthogonal().normalized()
        w = n.cross(u)
        size = rng.uniform(.007,.016)
        sweep = rng.uniform(3.25,6.3)
        phase = rng.random()*math.tau
        path, widths = [], []
        for j in range(14):
            t = j/13
            angle = phase+sweep*t
            coil = (u*math.cos(angle)+w*math.sin(angle))*size
            point = anchor + coil + n*(.007*t+size*math.sin(t*math.pi))
            point += u*(.012*t-.004)
            point.y -= .017*t*(1-v)
            path.append(point)
            widths.append((.0002+.0034*(1-t**2))*(.77+.23*math.cos(3*angle)))
        if highlights:
            highlights(path,u,w)
        else:
            part.tube(path,widths,5)
    return part


def moustache(rng):
    part = Piece("moustache")
    for sign in (-1,1):
        for _ in range(83):
            f = rng.random()
            x = .002+.021*f
            y = 1.68-.009*f*f+rng.uniform(-.002,.001)
            z = -.166+.010*f**1.6+rng.uniform(-.001,.001)
            part.tube([(sign*x,y,z),(sign*(x+.002),y-.002,z-.0019),
                       (sign*(x+.004),y-.0045,z-.0013)], [.00029,.00023,.00004],3)
    return part


def pieces(library, template, bones):
    rng = random.Random(813)
    return [part.export(template,bones) for part in
            (spectacles(library),earphones(),curls(rng),moustache(rng))]

