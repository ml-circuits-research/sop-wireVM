// No hidden state, tool errors, system logs or target wires appear in the display.
export function display({scene,focus}){
  const objects=scene.objects
  const label=id=>objects.find(item=>item.id===id)?.label||''
  const item=o=>({
    kind:o.kind,label:o.label,selected:o.id===focus,colour:o.colour,
    ...(o.background?{background:o.background}:{}),style:o.style,
    ...(o.kind==='node'?{shape:o.shape,size:o.size,x:o.x,y:o.y,
       ...(o.width?{width:o.width}:{}),...(o.height?{height:o.height}:{}),
       ...(o.font?{font:o.font}:{})}:{}),
    ...(o.kind==='edge'?{from:label(o.start),to:label(o.end)}:{}),
    ...(o.members?.length?{members:o.members.map(label)}:{})
  })
  return {objects:objects.map(item),bars:scene.bars,layout:scene.layout?.axis}
}

export function visibleReply(turn){
  if(turn.error||turn.readerError)return "I couldn't complete that request. Nothing changed."
  return turn.response
}
