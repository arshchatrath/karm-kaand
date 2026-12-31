// One hidden local Electron window, isolated saves, real WebGL. No browser tabs.
const {app, BrowserWindow, protocol, session, net} = require('electron')
const {pathToFileURL} = require('node:url')
const path = require('node:path')
const fs = require('node:fs')
const desktopPage = require('../desktop-page.cjs')
const assert = require('node:assert/strict')
const dir = path.resolve(process.argv[2] || 'node_modules/.margin-stages')
const out = path.resolve('qa/player')
const quality = process.env.QA_QUALITY || 'base'
const root = 'game://margin/index.html?quality='+quality
const wait = ms => new Promise(r=>setTimeout(r,ms))
fs.mkdirSync(out,{recursive:true})
app.setPath('userData',fs.mkdtempSync(path.join(app.getPath('temp'),'karm-qa-')))
app.commandLine.appendSwitch('force_high_performance_gpu')
app.commandLine.appendSwitch('disable-renderer-backgrounding')
app.commandLine.appendSwitch('disable-background-timer-throttling')
app.commandLine.appendSwitch('disable-backgrounding-occluded-windows')
app.commandLine.appendSwitch('force-device-scale-factor','1')
if (process.env.QA_SOFTWARE) {
  app.commandLine.appendSwitch('use-angle','swiftshader')
  app.commandLine.appendSwitch('enable-unsafe-swiftshader')
}
protocol.registerSchemesAsPrivileged([{scheme:'game',privileges:{standard:true,secure:true,supportFetchAPI:true,corsEnabled:true,stream:true}}])
app.whenReady().then(async()=>{
  protocol.handle('game',({url})=>{
    const request=new URL(url),file=path.resolve(dir,'.'+decodeURIComponent(request.pathname))
    if(request.host!=='margin'||!file.startsWith(dir+path.sep)) return new Response(null,{status:403})
    if (request.pathname==='/index.html') return desktopPage(file)
    if(path.basename(file).match(/^main-.*\.js$/)) {
      const code=fs.readFileSync(file,'utf8').replace(/new ([\w$]+)\("scout"/,'window.__cam=new $1("scout"')
      if (!code.includes('window.__cam=')) throw Error('Could not instrument player camera')
      const log='addEventListener("unhandledrejection",e=>console.error(String(e.reason?.stack).slice(0,1100)));\n'
      const patched=path.join(app.getPath('userData'),path.basename(file))
      fs.writeFileSync(patched,log+code)
      return net.fetch(pathToFileURL(patched).href)
    }
    return net.fetch(pathToFileURL(file).href)
  })
  session.defaultSession.webRequest.onBeforeRequest({urls:['http://*/*','https://*/*']},(_,cb)=>cb({cancel:true}))
  const win=new BrowserWindow({width:1280,height:720,useContentSize:true,show:false,
    webPreferences:{sandbox:true,backgroundThrottling:false,offscreen:true,contextIsolation:true,nodeIntegration:false}})
  const page=win.webContents, run=js=>page.executeJavaScript(js)
  const problems=[]
  page.on('console-message',m=>{
    if(/error|warning/.test(m.level)) console.log(m.message.slice(0,1100),m.sourceId,m.lineNumber)
    if(m.level==='error'||/character unavailable|left out|Mission left/i.test(m.message)) problems.push(m.message.slice(0,180))
  })
  const until=async (test,ms=45000)=>{
    const end=Date.now()+ms
    while(Date.now()<end){
      try{if(await run('Boolean('+test+')')) return}catch{}
      await wait(80)
    }
    throw Error(test+' timed out at '+page.getURL()+' '+await run('[document.body.dataset.ready,typeof window.__cam,document.visibilityState,window.__cam?.getScene().getFrameId(),window.__cam?.getScene().getEngine().getDeltaTime(),window.pose?.(),document.body.innerText.slice(0,280)]'))
  }
  const go=async (scene,query='')=>{
    await win.loadURL(root+'&scene='+scene+query)
    await ready(scene)
  }
  const ready=async scene=>{
    await until('new URL(location.href).searchParams.get("scene")==='+JSON.stringify(scene))
    await until('document.body?.dataset.ready && window.__cam')
    await run(`document.querySelector('header').style.display='none'
      document.querySelector('#stage-goal')?.getAnimations().forEach(a=>a.finish())
      window.actor=__cam.getScene().getTransformNodeByName('Kabir')
      window.tele=(x,z,yaw,pitch=0)=>{__cam.position.x=x;__cam.position.z=z;__cam.rotation.set(pitch,yaw,0)}
      window.pose=()=>[__cam.position.x,__cam.position.z,actor.position.y,actor.rotation.y,__cam.getScene().activeCamera.name]
      true`)
    await until('__cam.getScene().getFrameId()>4',12000)
    await wait(250)
    console.log(scene,await run('pose()'))
    assert.equal(await run('!!actor'),true)
    if (quality === 'cinema') {
      assert.equal(await run("!!actor.getChildMeshes().find(m=>m.name==='fine hair' && m.getTotalVertices()>0)"), true)
      const profile = await run(`(()=>{
        const s=__cam.getScene()
        return [!!s.environmentTexture, s.imageProcessingConfiguration.colorCurvesEnabled,
          s.meshes.some(m=>m.name.startsWith('motes-')), s.textures.some(t=>t.name==='floor mirror')]
      })()`)
      console.log('Cinema HDR, grade, particles, reflection',profile)
      if (scene !== 'classroom') assert.deepEqual(profile,[true,true,true,true])
    }
  }
  const shot=async name=>fs.writeFileSync(path.join(out,name+'.jpg'),(await page.capturePage()).toJPEG(90))
  const key=(code,type='keydown')=>run('dispatchEvent(new KeyboardEvent("'+type+'",{code:"'+code+'",key:"'+code+'",bubbles:true,cancelable:true}))')
  const tap=async code=>{await key(code); await key(code,'keyup')}
  const set=async (key,data)=>run('localStorage.setItem('+JSON.stringify(key)+','+JSON.stringify(JSON.stringify(data))+')')
  const done=(name,progress)=>set('margin.mission.'+name,{version:1,progress,checkpoint:-1,done:true})
  const at=async (...pose)=>{
    const frame=await run('tele('+pose.join(',')+');__cam.getScene().getFrameId()')
    await until('__cam.getScene().getFrameId()>'+ (frame+3),5000)
    await wait(180)
  }
  const steps=process.argv.slice(3)
  const check=name=>!steps.length||steps.includes(name)
  await go('classroom')
  if(steps.includes('portraits')) {
    const photograph=async (asset, label, eye, distance, halfTurn=0) => {
      const result = await run(`(()=>{
        const s=__cam.getScene(),cam=s.activeCamera
        const root=s.getTransformNodeByName('${asset}')
        if(!root)throw Error('Missing ${asset}')
        const ui=document.createElement('style')
        ui.textContent='body > :not(canvas):not(style){visibility:hidden !important}'
        document.head.append(ui)
        const observer=s.onBeforeRenderObservable.add(()=>{
          const p=root.position.clone(), a=root.rotation.y+${halfTurn}
          p.y+=${eye}
          cam.position.set(p.x-Math.sin(a)*${distance},p.y+.025,p.z-Math.cos(a)*${distance})
          cam.setTarget(p)
          cam.fov=.57
        })
        window.endPhoto=()=>{s.onBeforeRenderObservable.remove(observer);ui.remove();return true}
        return root.getChildMeshes().map(m=>[m.name,m.getTotalIndices()/3])
      })()`)
      console.log(label, JSON.stringify(result))
      await wait(800)
      await shot(label)
      await run('endPhoto()')
    }
    await set('karm-kaand:story',{v:1,choice:'truth'})
    await go('street','&meet=ira')
    await at(-1,-17,0)
    await photograph('Kabir','kabir-detail',1.715,.99,.14)
    await photograph('Kabir','kabir-outfit',1.19,3.1,-.28)
    await photograph('ira','ira-detail',1.373,.88,.12)
    await set('karm-kaand:ira',{v:1,stage:'roof'})
    await go('house')
    await photograph('ira-father','father-detail',1.55,1.01)
    await done('house',5)
    await set('karm-kaand:guard-call',{v:1})
    await go('site')
    await photograph('guard','security-detail',1.56,1.2)
    await go('road')
    await photograph('guard','police-detail',1.53,1.42)
    assert.deepEqual(problems,[])
    return app.exit(0)
  }
  if (steps.includes('story')) {
    // Use the real story UI. The timed stealth routes are tested separately.
    const click=async selector=>{
      const element='document.querySelector('+JSON.stringify(selector)+')'
      await until(element+'?.getClientRects().length',5000)
      await run(element+'.click()')
    }
    const follow=async chapter=>{
      await tap('KeyM')
      await until('document.querySelector("#city-guide[open]")',3000)
      assert.equal(await run('document.querySelector(".guide-chapters [aria-current]")?.textContent'),String(chapter))
      await click('.guide-continue')
    }
    const missionExit=async(name,count)=>{
      await ready(name)
      assert.ok(await run('!!document.querySelector(".mission-ui")'))
      await tap('KeyM')
      assert.ok(await run('!document.querySelector("#city-guide[open]")'))
      await done(name,count)
      await go('street')
    }
    const guard=async chapter=>{
      await ready('site')
      await at(-.8,2.3,-1.2)
      await tap('KeyF')
      await until('document.querySelector("#guard-meeting[open]")',3000)
      await run('for(let i=0;i<12&&document.querySelector("#guard-meeting[open]");i++) document.querySelector("#guard-next").click()')
      await follow(chapter)
    }
    await follow(1)
    await click('[data-choice=truth]')
    await click('#story-ira-match')
    await click('#story-ira-meet')
    for (const [name,x,z,yaw] of [['street',4.48,-13.55,0],['rooftop',-5.2,-4.5,-1.57]]) {
      await ready(name)
      await at(x,z,yaw)
      await tap('KeyE')
      await until('document.querySelector("#ira-meet[open]")',3000)
      await run('for(let i=0;i<24;i++){const b=document.querySelector("#ira-meet nav button:last-child");if(b.textContent!=="Next")break;b.click()}')
      await click('#ira-meet nav button:last-child')
    }
    await missionExit('house',5)
    await follow(3)
    await click('#story-call-guard')
    await click('#story-visit-site')
    await guard(4)
    await missionExit('junkyard',3)
    await follow(5)
    await guard(6)
    await missionExit('office',6)
    await follow(7)
    for (const [name,x,z,n] of [['basti-night',-.9,3.4,11],['hall',-.42,1.8,8]]) {
      await ready(name)
      await at(x,z,-1.5)
      for (let i=0;i<n;i++) await tap('KeyN')
      assert.ok(await run('!document.querySelector("#exam-morning")'))
      if (name!=='hall') await follow(7)
    }
    await tap('KeyM')
    await until('document.querySelectorAll(".guide-chapters .cleared").length===7',3000)
    assert.equal(await run('document.querySelectorAll(".guide-card:enabled").length'),12)
    await wait(320)
    await shot('chapters-cleared')
    assert.deepEqual(problems,[])
    console.log('STORY UI OK (three mission completion fixtures)')
    return app.exit(0)
  }
  if(check('classroom')) {
    await shot('classroom')
    await key('KeyW')
    await until('__cam.position.z>-2.2',6000)
    await key('KeyW','keyup')
    await wait(300)
    await shot('classroom-walk')
    await tap('Space')
    await until('actor.position.y>.295',2500)
    await shot('jump')
    await until('actor.position.y<.02',2000)
    await tap('KeyM'); await wait(260); await shot('stage-guide')
    assert.equal(await run("document.querySelectorAll('.guide-card:disabled').length>=8"),true)
    await until("document.querySelectorAll('.guide-photo img').length===13 && [...document.querySelectorAll('.guide-photo img')].every(i=>i.naturalWidth===320)")
    await tap('KeyM')
    await run("document.querySelector('#pause-trigger').click()")
    if (await run('__cam.getScene().metadata.motionBlur.supported')) {
      for (const enabled of [false,true]) {
        await run("document.querySelector('[data-act=blur]').click()")
        assert.equal(await run('__cam.getScene().metadata.motionBlur.enabled'),enabled)
        assert.equal(await run('localStorage.getItem("margin.motionBlur")'), enabled ? 'on' : 'off')
      }
    }
    const toggle="document.querySelector('[data-act=sound]')"
    await run(toggle+'.click()')
    assert.equal(await run("localStorage.getItem('margin.sound')"),'off')
    await run(toggle+'.click()')
    assert.equal(await run("localStorage.getItem('margin.sound')"),'on')
    await run("document.querySelector('[data-act=resume]').click()")
    await tap('KeyV')
    await until('!actor.isEnabled()')
    await tap('KeyV')
    await until('actor.isEnabled()')
  }
  await set('karm-kaand:story',{v:1,choice:'truth'})
  if(check('basti')){await go('basti');await shot('basti')}
  if(check('street')) {
    await go('street','&meet=ira')
    await shot('street')
    await tap('KeyE')
    assert.equal(await run("!!document.querySelector('#ira-meet[open]')"),false)
    await at(4.48,-13.55,0)
    await shot('chai-approach')
    await tap('KeyE')
    await until("document.querySelector('#ira-meet[open]')",2000)
    await wait(350); await shot('chai-dialog')
  }
  await set('karm-kaand:ira',{v:1,stage:'met'})
  if(check('rooftop')) {
    await go('rooftop','&meet=ira')
    await at(4.15,.35,-Math.PI/2)
    await shot('rooftop')
    await key('KeyW')
    await until('__cam.position.x<3.65',2500)
    await shot('laundry')
    await until('__cam.position.x<.7',4000)
    await key('KeyW','keyup')
    await wait(320)
    await shot('after-laundry')
    await at(-5.2,-4.5,-Math.PI/2)
    await tap('KeyE')
    await until("document.querySelector('#ira-meet[open]')",2000)
    await wait(300);await shot('roof-dialog')
  }
  await set('karm-kaand:ira',{v:1,stage:'roof'})
  if(check('house')) {
    await go('house')
    await at(.95,-1.9,.24)
    await shot('house')
    await key('ShiftLeft'); await wait(400); await shot('crouch'); await key('ShiftLeft','keyup')
  }
  await done('house',5)
  await set('karm-kaand:guard-call',{v:1})
  if(check('site')) {
    await go('site')
    await shot('site')
    await tap('KeyF')
    assert.equal(await run("!!document.querySelector('#guard-meeting[open]')"),false)
    await at(6.77,3.03,.27)
    await shot('vault-before')
    await tap('Space')
    await until('actor.position.y>1.07',3000)
    await shot('vault')
    await until('actor.position.y<.01 && __cam.position.z>4.8',2200)
    await shot('vault-after')
    await at(-.8,2.3,-1.2)
    await tap('KeyF')
    await until("document.querySelector('#guard-meeting[open]')",2000)
    await wait(450)
    await shot('guard')
  }
  await set('karm-kaand:journey',{v:1,job:true})
  if(check('junkyard')){await go('junkyard');await shot('junkyard')}
  await done('junkyard',3)
  await set('karm-kaand:journey',{v:1,job:true,deal:true})
  if(check('office')){await go('office');await shot('office')}
  await done('office',6)
  for (const [scene,x,z,n] of [['basti-night',-.9,3.4,11],['hall',-.42,1.8,8]]) {
    if(check('exam')){
      await go(scene)
      await tap('KeyN')
      assert.equal(await run('document.querySelector("#exam-morning").hidden'),true)
      await at(x,z,-1.5)
      await shot(scene)
      for(let i=0;i<n;i++) await tap('KeyN')
      assert.equal(await run('!document.querySelector("#exam-morning")'),true)
    }
  }
  await set('karm-kaand:exam-morning',{v:1,steps:{'basti-night':11,hall:8}})
  for(const name of ['road','studio','platform']) if(steps.includes(name)){
    await go(name)
    if(name==='road') await until('__cam.getScene().getTransformNodeByName("Station Road traffic pivot")',5000)
    if(name==='studio') await at(-2.3,-4.75,-.17)
    await shot(name)
  }
  if (steps.includes('doors')) {
    await go('street')
    const cross = async (x,z,to)=>{
      await at(x,z,0)
      await tap('KeyE')
      await ready(to)
    }
    await cross(21.1,-18.6,'road')
    const gates = JSON.parse(fs.readFileSync('tools/places/road-effects.json','utf8')).exits
    const back = {house:[-2.95,-3.08],site:[5.96,-7.36],office:[-14.3,0],junkyard:[0,-11.25]}
    for (const name of ['platform','studio','hall']) back[name]=JSON.parse(fs.readFileSync('tools/places/'+name+'-effects.json','utf8')).exits[0].at
    for (const gate of gates.slice(1)) {
      await cross(...gate.at,gate.to)
      await cross(...back[gate.to],'road')
      const [x,z]=await run('pose()')
      assert.ok(Math.hypot(x-gate.arrival[0],z-gate.arrival[1])<.06,gate.to)
    }
    await cross(...gates[0].at,'street')
  }
  assert.deepEqual(problems,[])
  console.log('PLAYER SMOKE OK')
  app.exit(0)
}).catch(error=>{console.error(error);app.exit(1)})
