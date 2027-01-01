import './objective.css'
import { directions } from './directions.js'

/** guest: the website drops a guest's progress after the visit, so the notice must not say it is saved. */
export function mountSaveNotice(guest = () => false) {
  const notice=document.createElement('div')
  notice.id='stage-save'
  notice.hidden=true
  notice.setAttribute('role','status')
  document.body.append(notice)
  let timer
  return label=>{
    notice.textContent=guest() ? 'Not signed in  ·  progress is not kept' : '✓  Saved  ·  '+label
    notice.hidden=false
    clearTimeout(timer)
    timer=setTimeout(()=>{notice.hidden=true},3200)
  }
}

// Directions are relative to the player's look direction. Use the actual exit
// when there is one, so players can cross town without opening the guide.
export function mountObjective({name, camera, exits, guardAt, studyAt, meeting, map, floors, localGoal, directGoal}) {
  const card = document.createElement('aside')
  card.id='stage-goal'
  card.hidden=true
  card.innerHTML='<small></small><strong></strong><span><i aria-hidden="true">↑</i><b></b></span>'
  document.body.append(card)
  const [chapter,task,heading]=card.children
  const [arrow,range]=heading.children
  let last, lastFloor, near, point, guide, waypoint, lastX, lastZ
  return (route,hidden,floor = 0) => {
    if (card.hidden !== hidden) card.hidden=hidden
    if (hidden) return
    if (last!==route || lastFloor!==floor) {
      last=route
      lastFloor=floor
      const {mode,next}=route
      chapter.textContent='CHAPTER 0'+route.chapter+'   /   '+(next?'OBJECTIVE':'COMPLETE')
      task.textContent=route.objective
      point=null
      if (next===name && mode!=='travel') {
        if (meeting && (mode==='date'||mode==='walk')) {
          point=meeting.at
        } else if (mode==='guard') point=guardAt
        else if (mode === 'read' || mode === 'walk') point=studyAt()
        else if (mode==='match') task.textContent='Open your phone (P) and read Ira’s match.'
        else if (mode==='call') task.textContent='Open Ira’s message (P) and call the guard.'
        else if (mode==='manu') task.textContent='Reply to Manu on your phone (P).'
      } else if (next) {
        const exit=exits.find(e=>e.to===next || e.after?.office===next)
          ?? exits.find(e=>e.to==='road' && ['house','office','site','junkyard','hall','platform','studio'].includes(next))
          ?? exits.find(e=>e.to==='street') ?? exits.find(e=>e.rides)
        point=exit?.at
      }
      if (directGoal && next && !floor) point = directGoal(next, point, mode) ?? point
      near='Here'
      const local = localGoal?.(next, point, floor)
      if (local) {
        point=local.at
        near=local.near ?? near
        // On the street the story says what to do and the arrow says where. Indoors the stairs need words.
        if (floor || mode!=='date') task.textContent=local.text
      }
      heading.hidden=!point
      guide=point && (directGoal && !floor ? () => point : directions(floor ? floors[floor] : map, point))
      waypoint=null
    }
    if(point) {
      const {x,z}=camera.position
      if (!waypoint || Math.hypot(lastX-x,lastZ-z)>.12) {
        waypoint=guide(x,z)
        lastX=x
        lastZ=z
      }
      const dx=waypoint[0]-x, dz=waypoint[1]-z
      const dist=Math.hypot(point[0]-x,point[1]-z)
      const text=dist<1.3?near:Math.round(dist)+' m'
      if (range.textContent!==text) range.textContent=text
      arrow.style.transform='rotate('+ (Math.atan2(dx,dz)-camera.rotation.y) +'rad)'
    }
    return point
  }
}
