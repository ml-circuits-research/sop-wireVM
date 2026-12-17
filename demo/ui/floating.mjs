// The inspector is independent of canvas layout, zoom and scroll.
export function floating(panel,surface){
  let moving,pinned=false
  const fit=(x,y)=>{
    const w=panel.offsetWidth,h=panel.offsetHeight
    panel.style.left=Math.max(6,Math.min(x,innerWidth-w-6))+'px'
    panel.style.top=Math.max(6,Math.min(y,innerHeight-h-6))+'px'
  }
  function place(target,reset){
    if(reset)panel.classList.remove('folded')
    if(panel.hidden){pinned=false;return}
    const header=panel.querySelector('.inspect-head')
    const collapse=document.createElement('button')
    collapse.className='fold'
    const sync=()=>{
      const folded=panel.classList.contains('folded')
      collapse.textContent=folded?'+':'−'
      collapse.setAttribute('aria-label',folded?'Expand panel':'Minimize panel')
      collapse.setAttribute('aria-expanded',String(!folded))
    }
    collapse.onclick=()=>{
      panel.classList.toggle('folded')
      sync()
      fit(panel.offsetLeft,panel.offsetTop)
    }
    sync()
    header.append(collapse)
    const b=surface.getBoundingClientRect(),w=panel.offsetWidth,h=panel.offsetHeight
    if(pinned)return fit(panel.offsetLeft,panel.offsetTop)
    const left=b.left-w-12,right=b.right-w-12
    const t=target?.getBoundingClientRect()
    const obstructs=t&&t.right>right-25
    const x=obstructs?(left>0?left:b.left+10):right
    fit(x,Math.min(b.top+10,innerHeight-h-10))
  }
  panel.addEventListener('pointerdown',e=>{
    if(e.button!==0||!e.target.closest('.inspect-head')||e.target.closest('button'))return
    const b=panel.getBoundingClientRect()
    moving={id:e.pointerId,x:e.clientX-b.left,y:e.clientY-b.top}
    panel.setPointerCapture(e.pointerId)
    e.preventDefault()
  })
  panel.addEventListener('pointermove',e=>{
    if(moving?.id!==e.pointerId)return
    pinned=true
    fit(e.clientX-moving.x,e.clientY-moving.y)
  })
  panel.addEventListener('lostpointercapture',()=>{moving=null})
  window.addEventListener('resize',()=>{if(!panel.hidden)fit(panel.offsetLeft,panel.offsetTop)})
  return place
}
