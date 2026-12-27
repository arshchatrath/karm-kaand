// A static two-channel displacement map bends the background inward at the rim.
// Flat centre and unfiltered foreground keep the dialogue legible.
function prepareLens() {
  const canvas=document.createElement('canvas')
  const size=canvas.width=canvas.height=192
  const ctx=canvas.getContext('2d')
  const map=ctx.createImageData(size,size)
  for(let i=0; i<size*size; ++i) {
    const x=(i%size+.5)*2/size-1
    const y=(Math.floor(i/size)+.5)*2/size-1
    const k=4*i
    map.data[k]=128-116*x**13
    map.data[k+1]=128-116*y**13
    map.data[k+3]=255
  }
  ctx.putImageData(map,0,0)
  document.querySelector('#lens-map').setAttribute('href',canvas.toDataURL())
}

// The room paints its signs once, so the font faces must be ready first.
async function start() {
  prepareLens()
  await Promise.allSettled(['48px Kalam','48px "Yatra One"','48px Hind','600 48px Hind']
    .map(font=>document.fonts.load(font,'कक्षा ABC')))
  await import('./main')
}
start().catch(error=>{setTimeout(()=>{throw error},0)})
