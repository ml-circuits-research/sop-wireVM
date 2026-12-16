// Explicit controls supply typed values, independently of the learned policy.
// The VM still resolves handles, checks the arguments, stages changes and validates the SVG.
import {str,ref,wire,handle} from './editor-wires.mjs'
import {lookup,nodes,layouts,requireThat as check} from './editor-scene.mjs'

export function direct(session,control){
  const {scene}=session
  const {kind,target,fields={}}=typeof control==='string'?{kind:control}:control
  const sources=new Map(),steps=[]
  const add=(name,args)=>steps.push({type:'tool.draw-'+name,args})
  const value=v=>{
    const text=String(v),id='form.value.'+handle(text)
    if(!sources.has(id))sources.set(id,wire(id,'draw.value',str('text',text),ref('source','user')))
    return id
  }
  if(kind==='help'||kind==='examples')add(kind,{source:'user'})
  else if(kind==='cancel')add(kind,{source:'user'})
  else if(kind==='undo'||kind==='redo')add(kind,{revision:'rev'})
  else if(kind==='layout'){
    const ids=nodes(scene).map(o=>o.id)
    check(scene.layout||ids.length>1,'Add at least two nodes to arrange them.')
    check(layouts.includes(control.preset),'Choose a listed layout.')
    const first=control.preset==='hub'?control.first||session.focus:null
    if(first&&ids.includes(first))ids.unshift(...ids.splice(ids.indexOf(first),1))
    sources.set('form.nodes',wire('form.nodes','draw.selection',ref('source','user'),...ids.map(k=>ref('member',k))))
    add('layout',{members:'form.nodes',axis:value(control.preset)})
  }else if(kind==='node'){
    add('node',{name:value(control.label)})
    if(control.shape&&control.shape!=='rounded')add('set',{target:'obj'+(scene.serial+1),property:'p.shape',value:value(control.shape)})
  }else{
    const o=lookup(scene,target)
    if(kind==='arrow')add(kind,{from:target,to:control.to})
    else if(kind==='select'||kind==='delete'||kind==='copy'||kind==='ungroup')add(kind,{target})
    else if(kind==='reverse')add(kind,{edge:target})
    else if(kind==='properties'){
      const has=k=>Object.hasOwn(fields,k)
      const set=(key,val)=>add('set',{target,property:['font','route','tail','tip'].includes(key)?value(key):'p.'+key,value:value(val)})
      for(const key of ['label','shape','colour','background','style','font']){
        if(has(key))set(key,fields[key])
      }
      if(has('x')||has('y'))add('at',{target,x:value(fields.x??o.x),y:value(fields.y??o.y)})
      if(has('width')||has('height')){
        check(has('width')&&has('height'),'Set both dimensions.')
        add('dimensions',{target,width:value(fields.width),height:value(fields.height)})
      }
      if(has('start')&&has('end')&&fields.start===o.end&&fields.end===o.start)add('reverse',{edge:target})
      else{
        const moveStart=()=>add('reconnect',{edge:target,start:fields.start})
        const moveEnd=()=>add('redirect',{edge:target,to:fields.end})
        if(has('start')&&fields.start!==o.end)moveStart()
        if(has('end'))moveEnd()
        if(has('start')&&fields.start===o.end)moveStart()
      }
      for(const k of ['route','tail','tip'])if(has(k))set(k,fields[k])
      check(steps.length,'Change a property before applying.')
    }else throw Error('Unknown board control.')
  }
  return {provided:[...sources.values()],steps}
}
