import test from 'node:test'
import assert from 'node:assert/strict'
import { createCheckpoints, HISTORY, isNewGame } from '../src/checkpoints.js'
import { saveChoice, rememberMeeting, rememberGuardCall } from '../src/story.js'
import { writeProgress } from '../src/stealth.js'
import { saveJourney } from '../src/city-route.js'
import { connectGoogle } from '../website/player-account.js'

function device() {
  const mem = new Map()
  return { getItem:k => mem.get(k) ?? null, setItem:(k,v) => mem.set(k,v), removeItem:k => mem.delete(k) }
}
const setup = (storage,scene='classroom',navigate=()=>{}) => createCheckpoints({
  storage, scene, navigate, pose:()=>[1,2,.1,.5]
})
test('manual checkpoints remember the road entrance and an unfinished walk to Ira', () => {
  const storage=device()
  const street=createCheckpoints({storage, scene:'street', meeting:true, fromRoad:true, pose:()=>[3,-15,0,.12]})
  assert.ok(street.save())
  const entry=street.list()[0]
  assert.equal(entry.fromRoad,true)
  assert.equal(entry.meet,true)
  assert.deepEqual(entry.pose,[3,-15,0,.12])
  const direct=setup(storage,'street')
  assert.ok(direct.arrive())
  assert.equal(direct.list()[0].fromRoad,undefined)
  assert.equal(direct.importSave({...entry,fromRoad:'street:1'}),false)
  assert.ok(direct.restore(entry.id))
})
test('only persisted milestones announce a checkpoint', () => {
  const storage=device(), notices=[]
  const cp=createCheckpoints({storage,scene:'house',onCheckpoint:label=>notices.push(label)})
  cp.arrive()
  cp.save()
  assert.deepEqual(notices,[])
  writeProgress(cp.storage,'margin.mission.house',{progress:1,checkpoint:0},false)
  assert.deepEqual(notices,[cp.list()[0].label])
  const save=storage.setItem
  storage.setItem=(k,v)=>{ if (k===HISTORY) throw Error('full'); save(k,v) }
  writeProgress(cp.storage,'margin.mission.house',{progress:2,checkpoint:1},false)
  assert.equal(notices.length,1)
})
test('Continue survives restarting at the classroom and rolls all later story flags back',()=>{
  const s=device()
  const first=setup(s)
  first.arrive()
  saveChoice(first.storage,'truth')
  const choice=first.list()[0]
  rememberMeeting(setup(s,'street').storage,'street')
  rememberMeeting(setup(s,'rooftop').storage,'rooftop')
  const house=setup(s,'house')
  writeProgress(house.storage,'margin.mission.house',{progress:2,checkpoint:1},false)
  const middle=house.list()[0]
  writeProgress(house.storage,'margin.mission.house',{progress:5,checkpoint:2},true)
  rememberGuardCall(setup(s,'street').storage)
  saveJourney(setup(s,'site').storage,{job:true})
  let destination
  const menu=setup(s,'classroom',entry=>{ destination=entry })
  menu.arrive()
  assert.equal(menu.list()[0].scene,'site')
  assert.ok(menu.restore(middle.id))
  assert.equal(destination.scene,'house')
  assert.equal(JSON.parse(s.getItem('margin.mission.house')).progress,2)
  assert.equal(s.getItem('karm-kaand:guard-call'),null)
  assert.equal(s.getItem('karm-kaand:journey'),null)
  assert.ok(setup(s).restore(choice.id))
  assert.equal(s.getItem('margin.mission.house'),null)
  assert.equal(s.getItem('karm-kaand:ira'),null)
})
test('manual saves survive auto rotation and new game keeps settings and history',()=>{
  const s=device(), cp=setup(s)
  s.setItem('margin.panels','solid')
  s.setItem('karm-kaand:life','{"v":1}')
  for(let i=0;i<10;i++) assert.ok(cp.save())
  for(let i=0;i<57;i++) saveChoice(cp.storage,i%2?'lie':'truth')
  assert.equal(cp.list().length,56)
  assert.equal(cp.list().filter(x=>x.manual).length,8)
  assert.ok(cp.newGame())
  assert.equal(s.getItem('margin.panels'),'solid')
  assert.equal(s.getItem('karm-kaand:life'),null)
  assert.ok(isNewGame(cp.list()[0].id))
  assert.equal(s.getItem('karm-kaand:story'),null)
  assert.equal(cp.list().length,56)
  assert.deepEqual(cp.list().at(-1).pose,[1,2,.1,.5])
})
test('rejects corrupt and untrusted saves, blocked storage, and rolls back quota failures',()=>{
  const s=device(), cp=setup(s)
  s.setItem(HISTORY,'{')
  assert.deepEqual(cp.list(),[])
  assert.equal(cp.restore('missing'),false)
  assert.equal(setup(null).save(),false)
  saveChoice(cp.storage,'truth')
  const entry=cp.list()[0]
  assert.equal(cp.importSave({...entry,data:{'margin.panels':'wrong'}}),false)
  assert.equal(cp.importSave({...entry,scene:'invalid'}),false)
  assert.equal(cp.importSave({...entry,data:{'margin.mission.house':{version:1,progress:1,checkpoint:33}}}),false)
  const write=s.setItem
  s.setItem=(k,v)=>{ if(k===HISTORY) throw Error('quota'); write(k,v) }
  assert.equal(cp.newGame(),false)
  assert.equal(JSON.parse(s.getItem('karm-kaand:story')).choice,'truth')
})
test('Google cloud slot is explicit and scoped to the authenticated UID',async()=>{
  let value
  const session={authStateReady: async()=>{}, currentUser:null}
  const load=async key=>({
    app:{getApps:()=>[],initializeApp:()=>({})},
    auth:{getAuth:()=>session,GoogleAuthProvider:class {},signInWithPopup:()=>{session.currentUser={uid:'player'}},signOut:()=>{session.currentUser=null}},
    'firestore-lite':{getFirestore:()=>null,doc:(_,group,id)=>group+'/'+id,serverTimestamp:()=>1,
      setDoc:(ref,v)=>{assert.equal(ref,'players/player'); value=v},
      getDoc:()=>({exists:()=>!!value,data:()=>value})}
  })[key]
  const account=await connectGoogle({},load)
  await assert.rejects(account.saveSlot())
  await account.login()
  const slot=await account.saveSlot()
  assert.equal(await slot.read(),null)
  await slot.write({v:1})
  assert.deepEqual(await slot.read(),{v:1})
  await account.logout()
  await assert.rejects(slot.read())
})
