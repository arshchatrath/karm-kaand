"""Exercise route transitions with completed mission fixtures. Real mission replays use smoke_house and smoke_missions."""
from functools import partial
from pathlib import Path
import sys
import threading
from playwright.sync_api import sync_playwright
from place import file_lock
from bake import expose_camera
from smoke_street import approach_story, registry
import smoke

build = Path(sys.argv[1])
out = smoke.ROOT / 'qa' / 'city-story'
out.mkdir(exist_ok=True)
assert (build/'index.html').is_file()
with file_lock('browser'), smoke.AssetServer(('127.0.0.1',0),partial(smoke.Handler,directory=str(build))) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}/index.html?quality=base'
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge',headless=True,args=['--force_high_performance_gpu'])
        p = browser.new_page(viewport=smoke.VIEWPORT)
        p.route('**/*.js', expose_camera)
        count = len(registry())
        p.set_default_timeout(45000)
        errors = []
        p.on('pageerror',lambda e: errors.append(str(e)))
        def arrive(name):
            p.wait_for_function("n=>new URLSearchParams(location.search).get('scene')===n && document.body.dataset.ready",arg=name)
            print(name,flush=True)
        def shot(name):
            p.wait_for_timeout(350)
            p.screenshot(path=out/(name+'.jpg'),quality=88)
        def guide():
            p.keyboard.press('m')
            p.wait_for_selector('#city-guide[open]')
            assert p.locator('.guide-card').count()==count
            print(p.locator('.guide-objective').inner_text(),flush=True)
        def follow():
            guide()
            p.click('.guide-continue')
        def completed(name,count):
            p.evaluate("([name,n])=>localStorage.setItem('margin.mission.'+name,JSON.stringify({version:1,progress:n,checkpoint:-1,done:true}))",[name,count])
            p.goto(url+'&scene=street')
            arrive('street')
        def guard():
            arrive('site')
            approach_story(p, build, 'site', (-1.05,2.75))
            p.keyboard.press('f')
            p.wait_for_selector('#guard-meeting[open]')
            shot('guard')
            for _ in range(12):
                if not p.locator('#guard-meeting[open]').count(): break
                p.click('#guard-next')
            assert not p.locator('#guard-meeting[open]').count()
        p.goto(url)
        p.wait_for_selector('body[data-ready]')
        guide()
        p.wait_for_function("n=>Array.from(document.querySelectorAll('.guide-photo img')).filter(i=>i.naturalWidth).length===n",arg=count)
        shot('classroom-guide')
        assert p.locator('.guide-card:enabled').count()==3
        assert p.locator('.guide-chapters [aria-current=step]').inner_text()=='1'
        p.keyboard.press('p')
        assert p.locator('#city-guide[open]').count()==1
        p.click('.guide-continue')
        p.click('[data-choice=truth]')
        p.keyboard.press('Escape')
        follow()
        p.wait_for_selector('#story-ira-meet')
        p.keyboard.press('Escape')
        completed('house',5)
        follow()
        p.click('#story-call-guard')
        p.click('#story-visit-site')
        guard()
        follow()
        arrive('junkyard')
        p.keyboard.press('m')
        assert not p.locator('#city-guide[open]').count()
        completed('junkyard',3)
        follow()
        guard()
        follow()
        arrive('office')
        completed('office',6)
        follow()
        for scene in ['basti-night','hall']:
            arrive(scene)
            approach_story(p, build, scene, (-.9,3.4) if scene=='basti-night' else (-.42,1.8))
            p.wait_for_selector('#exam-morning')
            shot(scene)
            for _ in range(15):
                if not p.locator('#exam-morning').count(): break
                p.keyboard.press('n')
            assert not p.locator('#exam-morning').count()
            if scene!='hall': follow()
        guide()
        assert p.locator('.guide-chapters .cleared').count()==7
        assert 'Chapter 7 complete' in p.locator('.guide-objective').inner_text()
        assert not errors, errors
        browser.close()
        print('CITY STORY OK')
    server.shutdown()
