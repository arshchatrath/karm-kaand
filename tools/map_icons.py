"""Paint the corner map's icons with p5.brush and save them as one picture: public/map-icons.webp, 128 px each, in ORDER.
Run by hand; the game only ships the picture. Needs the internet for the two libraries."""
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter
from playwright.sync_api import sync_playwright

ORDER = ["door", "home", "book", "auto", "train", "stairs", "goal"]  # src/minimap.js reads the same order
PAGE = """<!doctype html><style>body{margin:0}canvas{display:block}</style>
<script src="https://cdn.jsdelivr.net/npm/p5@2/lib/p5.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/p5.brush@2.0.0-beta"></script><script>
const INK='#2a140c', S=384
// p5.brush 2.0 trips over fills with fewer than eight corners, so each side is cut in four.
const fine=q=>q.flatMap(([x,y],i)=>{const [u,v]=q[(i+1)%q.length];return [0,.25,.5,.75].map(t=>[x+(u-x)*t,y+(v-y)*t])})
const shape=(points,colour,line=2.2)=>{ // two washes, then the outline by hand
  brush.noStroke(); brush.fillBleed(.03,'in'); brush.fillTexture(.35,.25)
  for(const a of [230,190]){brush.fill(colour,a);brush.polygon(fine(points))}
  brush.noFill()
  if(line){brush.set('marker',INK,line);for(let i=0;i<points.length;i++)brush.line(...points[i],...points[(i+1)%points.length])}
}
const box=(x,y,w,h)=>[[x,y],[x+w,y],[x+w,y+h],[x,y+h]]
const round=(x,y,r,n=20)=>Array.from({length:n},(_,i)=>[x+r*Math.cos(i*2*Math.PI/n),y+r*Math.sin(i*2*Math.PI/n)])
const dots=(list,colour,r)=>{for(const [x,y] of list)shape(round(x,y,r,10),colour,0)}
const scenes={
 door:()=>{shape([[122,310],[122,150],[150,104],[192,84],[234,104],[262,150],[262,310]],'#e4572e');shape([[148,310],[148,160],[192,118],[236,160],[236,310]],'#ffd166');brush.set('marker',INK,1.6);brush.line(192,122,192,308);dots([[178,222],[206,222]],'#7c1f2d',8)},
 home:()=>{shape(box(112,190,160,118),'#fff1cf');shape([[84,196],[192,88],[300,196]],'#d5273a');shape(box(170,232,44,76),'#1f8f86');shape(box(128,214,28,30),'#5cc3d6',1.4);shape(box(228,214,28,30),'#5cc3d6',1.4)},
 book:()=>{shape([[192,128],[96,104],[96,270],[192,296]],'#fff4d8');shape([[192,128],[288,104],[288,270],[192,296]],'#ffe3a0');brush.set('marker','#1f6f8f',1.3);for(let i=0;i<4;i++){brush.line(116,146+i*30,174,160+i*30);brush.line(210,160+i*30,268,146+i*30)}},
 auto:()=>{shape([[88,262],[88,176],[128,112],[242,112],[292,196],[300,262]],'#ffc928');shape([[92,174],[130,112],[242,112],[262,146],[108,150]],'#23854f');shape([[214,160],[260,160],[280,204],[214,204]],'#e9f6f2',1.5);shape(box(116,166,74,60),'#7c1f2d',1.5);dots([[136,272],[256,272]],INK,30);dots([[136,272],[256,272]],'#f3e3bd',12)},
 train:()=>{shape([[120,96],[264,96],[284,126],[284,262],[100,262],[100,126]],'#2467a8');shape(box(120,128,64,62),'#eaf7f4',1.6);shape(box(200,128,64,62),'#eaf7f4',1.6);shape(box(100,206,184,20),'#e4572e',1.2);dots([[132,244],[252,244]],'#fff1a8',11);brush.set('marker',INK,3);brush.line(136,266,104,314);brush.line(248,266,280,314);brush.line(114,298,270,298)},
 stairs:()=>{shape([[88,300],[88,254],[140,254],[140,208],[192,208],[192,162],[244,162],[244,116],[298,116],[298,300]],'#ffe3a0');brush.set('marker','#1f8f86',3.4);brush.line(90,250,138,250);brush.line(142,204,190,204);brush.line(194,158,242,158);brush.line(246,112,296,112)},
 goal:()=>{const p=[];for(let i=0;i<16;i++){const a=i*Math.PI/8-Math.PI/2,r=i%2?74:122;p.push([192+r*Math.cos(a),192+r*Math.sin(a)])}shape(p,'#ff9d1e');shape(round(192,192,54),'#ffe066');dots([[192,192]],'#d5273a',24)},
}
function setup(){pixelDensity(1);createCanvas(S,S,WEBGL);brush.load();brush.scaleBrushes(3)}
window.paint=name=>{randomSeed(7);push();const draw=scenes[name];background('#fff6e0');translate(-S/2,-S/2)
 draw();pop()}
function draw(){if(window.want&&!window.done){paint(window.want);window.done=1;noLoop()}}
</script>"""


def sticker(shot):
    """Cut the picture out of its paper, leaving a thin paper edge around it, and fill the square with it."""
    paint = ImageChops.difference(shot, Image.new("RGB", shot.size, shot.getpixel((2, 2)))).convert("L").point(lambda v: 255 * (v > 26))
    paint = paint.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(3))
    ImageDraw.floodfill(paint, (0, 0), 128)  # what the paper outside can reach is not the picture
    mask = paint.point(lambda v: 255 * (v != 128)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(1.2))
    shot = ImageEnhance.Contrast(ImageEnhance.Color(shot).enhance(1.35)).enhance(1.1)
    shot.putalpha(mask)
    x0, y0, x1, y1 = mask.getbbox()
    half = max(x1 - x0, y1 - y0) // 2 + 2
    x, y = (x0 + x1) // 2, (y0 + y1) // 2
    return shot.crop((x - half, y - half, x + half, y + half)).resize((128, 128), Image.LANCZOS)


def main():
    sheet = Image.new("RGBA", (128 * len(ORDER), 128))
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        for i, name in enumerate(ORDER):
            page = browser.new_page(viewport={"width": 384, "height": 384})
            page.on("pageerror", lambda error: print("ERROR", error))
            page.on("console", lambda line: line.type == "error" and print(line.text))
            page.set_content(PAGE)
            page.wait_for_function("!window.done && document.querySelector('canvas')")
            page.evaluate("n=>{window.want=n}", name)
            page.wait_for_function("window.done", timeout=240000)
            page.wait_for_timeout(300)
            shot = Image.open(BytesIO(page.screenshot())).convert("RGB")
            sheet.paste(sticker(shot), (i * 128, 0))
            page.close()
            print(name, flush=True)
        browser.close()
    sheet.save(Path(__file__).resolve().parents[1] / "public/map-icons.webp", quality=92, method=6)


if __name__ == "__main__":
    main()
