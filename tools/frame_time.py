"""Time each place in the built game at 1080p. Usage: python tools/frame_time.py   (idle machine, nothing else on the GPU)

"draw" is the full cost of one frame, forced to finish by reading a pixel back. "interval" is the pace the browser showed.
"""
from functools import partial
import threading

from playwright.sync_api import sync_playwright

from bake import expose_camera
import smoke

DRAW = """async()=>{const gl=document.querySelector('canvas').getContext('webgl2'),px=new Uint8Array(4),s=window.__cam.getScene(),t=[];
for(let i=0;i<120;i++){window.__cam.rotation.y+=.05236;const a=performance.now();s.render();gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,px);
t.push(performance.now()-a);if(i%10==9)await new Promise(r=>setTimeout(r))}t.sort((a,b)=>a-b);return [t[60],t[114]].map(n=>+n.toFixed(1))}"""
PACE = """()=>new Promise(done=>{const t=[];let last=0;const f=n=>{if(last)t.push(n-last);last=n;window.__cam.rotation.y+=.01;
t.length<240?requestAnimationFrame(f):(t.sort((a,b)=>a-b),done([t[120],t[228]].map(n=>+n.toFixed(1))))};requestAnimationFrame(f)})"""

if __name__ == "__main__":
    server = smoke.AssetServer(("127.0.0.1", 0), partial(smoke.Handler, directory=str(smoke.DIST)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True, args=["--force_high_performance_gpu"])
        for place, query in (("classroom", ""), ("street", "?scene=street")):
            page = browser.new_page(viewport={"width": 1920, "height": 1080})
            page.route("**/*.js", expose_camera)
            page.goto(f"http://127.0.0.1:{server.server_port}/index.html{query}")
            page.wait_for_function("document.body.dataset.ready && window.__cam", timeout=60_000)
            load = page.evaluate("Math.round(performance.now())")
            page.wait_for_timeout(1500)
            print(place, "ready ms", load, "| draw median, p95", page.evaluate(DRAW), "| interval median, p95", page.evaluate(PACE), flush=True)
            page.close()
        browser.close()
    server.shutdown()
