"""Prepare editable pigment and iris maps for Blender Studio bases, from the approved studies."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "qa" / "base-cast"
OUT.mkdir(parents=True, exist_ok=True)


def paint(woman):
    key = "ira" if woman else "kabir"
    ref = Image.open(ROOT/"qa"/"character-sheets"/(key+".png")).convert("RGB")
    rng = np.random.default_rng(777+woman)
    n = 1280
    z,x = np.mgrid[115:-141:n*1j,-128:128:n*1j].astype("f")
    lip = 66 if woman else 70
    cx,cy,eye,lower = (246,124,30,182) if woman else (240,148,30,207)
    u = ((cx + x*eye/32)*ref.width/540).astype(int).clip(0,ref.width-1)
    v = ((cy - z*(lower-cy)/lip)*ref.width/540).astype(int).clip(0,ref.height-1)
    def layer(r):
        return np.asarray(ref.filter(ImageFilter.GaussianBlur(r)))[v,u].astype('f')
    def area(a,b,w,h):
        return np.exp(-((abs(x)-a)/w)**2 - ((z-b)/h)**2)
    raw = layer(.2)
    micro = (raw-layer(2.3)).clip(-17,17)
    mid = (layer(2.3)-layer(12)).clip(-15,15)
    safe = (np.clip((62-abs(x))/14,0,1)*np.clip((58-z)/12,0,1)*np.clip((z+106)/12,0,1)
            *(1-area(29,0,35,18))*(1-area(1,-lip,25,9)))
    # Avoid projecting the outline of a cheek, spectacles, nostrils and fringe.
    safe *= np.clip((54-abs(x)-np.maximum(0,-z-37)*.42)/11,0,1)
    safe *= 1-area(10,-40,18,9)
    safe *= np.clip((12-z)/14,0,1) if woman else np.clip((-z-26)/13,0,1)
    safe *= 1-.72*area(25,-64,22,22)
    base = np.array([170,117,91] if woman else [152,101,76],dtype='f')
    skin = base+(micro*1.06 + mid*.78)*safe[:,:,None]
    def tint(region, rgb):
        skin[:] += region[:,:,None]*np.array(rgb,'f')
    tint(area(39,-24,22,15),[8,-6,-3])
    tint(area(1,-34,16,11),[8,-5,-2])
    tint(area(33,-8,18,5),[-18,-16,-11])
    tint(area(33,3,19,9),[-31,-33,-24])
    tint(area(32,17,22,6),[-23,-18,-12])
    tint(area(11,-41,5,3),[-31,-28,-20])
    tint(area(4,-lip+1,23,12),[6,-12,-3])
    if not woman:
        tint(area(16,-93,44,19),[-28,-18,-10])
        tint(area(12,-58,15,6),[-36,-23,-15])
    # Uneven vermilion border and a darker upper lip.
    t = np.minimum(1,abs(x)/25)
    line = z+lip-2.4*t**2
    radius = (7+2.4*np.exp(-((abs(x)-6)/4)**2))*(1-t**2)**.64
    mask = np.clip((radius-abs(line)+2.4)/5,0,1)*np.clip((1-t)*6,0,1)
    tint(mask,[6,-21,-6] if woman else [4,-13,-4])
    tint(mask*(line>0),[-22,-15,-10])
    for _ in range(145 if woman else 52):
        i,j = rng.normal(685,45),rng.uniform(400,880)
        a,b=int(i),int(j)
        rr,cc=np.mgrid[a-9:a+10,b-9:b+10]
        d=np.exp(-((rr-i)**2+(cc-j)**2)/rng.uniform(1,8))
        skin[rr,cc] -= d[:,:,None]*rng.uniform(10,43)*[1,.87,.75]
    skin += rng.normal(0,2.2,(n,n,1))
    Image.fromarray(skin.clip(0,255).astype('uint8')).save(OUT/(key+"-pigment.png"))


def iris():
    rng=np.random.default_rng(38)
    z,x=np.mgrid[14:-14:768j,-14:14:768j]
    r=np.hypot(x,z)
    a=np.arctan2(z,x)
    white=np.array([142,132,122])+np.clip((r-6)/6,0,1)[:,:,None]*[-18,-31,-27]
    fibres=np.interp((a+.035*np.sin(r*2+a*13))%np.pi,np.linspace(0,np.pi,723),rng.normal(0,1,723))
    f=(np.exp(-((r-3.4)/2.1)**2)*(.9+.24*fibres+.12*np.sin(a*104+r)))
    brown=np.array([24,15,12])+f[:,:,None]*[55,31,15]
    colour=np.where((r<5.92)[:,:,None],brown,white)
    colour[r<2.6]=[10,6,5]
    Image.fromarray(colour.clip(0,255).astype('uint8')).filter(ImageFilter.GaussianBlur(1.5)).save(OUT/"iris.png")


if __name__=="__main__":
    paint(False)
    paint(True)
    iris()

