// Identical public board, evidence checks, tool contracts and transaction boundaries for all three strategies.
import {unpack,network} from './editor-network.mjs'
import {guide,shortcut} from './editor-guide.mjs'
import {compareGesture} from './editor-intent.mjs'
import {direct} from './editor-controls.mjs'
import {initial,start,dimensions,layouts,requireThat as check} from './editor-scene.mjs'
import {render,verifyImage} from './editor-svg.mjs'
import {represent,reading,get,serialize,handle} from './editor-wires.mjs'
import {checkMenu} from './tool-contract.mjs'
import {begin,parseProgram,program,control} from './editor-vm.mjs'

import {dump,restore,clock,openState} from './editor-state.mjs'
import {activeMemory} from './editor-state.mjs'

export function sceneText(s){
  const bits=[]
  for(const o of s.scene.objects){
    let desc=o.shape+' '+o.size+' '+o.x+','+o.y+(o.width?' '+o.width+'x'+o.height:'')
    if(o.font)desc+=' font '+o.font
    if(o.kind==='edge')desc=o.start+'->'+o.end+' '+o.style
    if(o.kind==='edge')for(const k of ['tail','tip','route'])if(o[k]!=null&&o[k]!=='')desc+=' '+k+' '+o[k]
    if(o.kind==='group')desc='group '+o.members.join(' ')
    bits.push(o.id+' '+JSON.stringify(o.label)+' '+desc+' '+o.colour+(o.background?' fill '+o.background:''))
  }
  if(s.scene.bars.length)bits.push('bars '+s.scene.bars.map(([k,v])=>k+' '+v+(Number.isInteger(v)?'.0':'')).join(', '))
  if(s.focus)bits.push('selected '+s.focus)
  if(s.pending)bits.push('waiting '+s.pending[0]+' '+s.pending[1]+' '+s.pending[2].join(' '))
  if(s.current)bits.push(...activeMemory(s).map(serialize))
  bits.push('rev '+s.scene.revision+' undo '+s.back.length+' redo '+s.forward.length)
  if(s.last)bits.push('last edit '+s.last)
  return bits.join('\n')
}
export function prompt(session,text){
  const clean=s=>s.replaceAll('<','‹').replaceAll('>','›')
  // A copy aid made only from the request. The VM still checks each ID
  // against the reader's actual evidence. Nothing here selects a role.
  const words=[...new Set(text.match(/[\p{L}\p{M}\p{N}]+/gu)??[])]
  const copies=words.map(word=>'$literal.'+handle(word)).join(' ')
  return '<start_of_turn>user\nBoard\n'+clean(sceneText(session))+'\nRequest '+clean(text)+'\nSpelling '+copies+'<end_of_turn>\n<start_of_turn>model\n'
}

function trace(vm){
  const result=[]
  for(const w of vm.events){
    if(w.type.startsWith('tool.'))result.push({action:serialize(w),result:''})
    else{
      const last=result.at(-1)
      if(['vm.result','draw.result','draw.outcome'].includes(w.type))last.result=get(w,'text')||get(w,'status')
      else if(['draw.node','draw.selection','draw.edge','draw.group','draw.svg'].includes(w.type))last.result=w.id
    }
  }
  return result
}
// Display summaries are derived only from committed state and executed calls.
// The transcript is UI-only. The last edit summary belongs to the drawing history.
function summary(vm){
  if(!vm.changed){
    if(vm.requested.at(-1).type==='tool.draw-select'){
      const {scene,focus}=vm.session
      const item=scene.objects.find(o=>o.id===focus)
      if(item?.kind==='edge'){
        const label=id=>scene.objects.find(o=>o.id===id).label
        return 'Selected '+(item.label?item.label+' · ':'')+label(item.start)+' → '+label(item.end)+'.'
      }
    }
    return vm.response
  }
  const {scene}=vm.session
  const labels=k=>scene.objects.find(o=>o.id===k)?.label||k
  const changed=vm.events.filter(w=>w.type==='draw.result'&&get(w,'status')==='changed')
  const notes=[]
  const created=new Set(vm.events.filter(w=>w.type==='draw.node').map(w=>w.id))
  for(const w of changed){
    const o=scene.objects.find(q=>q.id===get(w,'object'))
    const op=vm.requested.find(v=>v.id===get(w,'by')).type.slice(10)
    if(op==='layout'){
      const count=scene.objects.filter(o=>o.kind==='node').length
      notes.push('Updated the layout. '+count+' nodes on the board.')
    }else if(o){
      if(o.kind==='edge')notes.push(labels(o.start)+' → '+labels(o.end)+(o.label?' · '+o.label:'')+(o.style==='solid'?'':' · '+o.style))
      else if(o.kind==='group')notes.push(o.label+' · '+o.members.map(labels).join(', '))
      else notes.push((created.has(o.id)?'Added ':'')+o.label+' · '+[o.colour,o.width?'':o.size,o.shape].filter(Boolean).join(' ')+(o.width?' · '+o.width+' × '+o.height:'')+(o.font?' · text '+o.font+' px':'')+' · ('+o.x+', '+o.y+')')
    }else if(op==='bar')notes.push(scene.bars.map(([k,v])=>k+' '+v).join(' · '))
    else if(op==='clear')notes.push('Cleared the board.')
    else if(op==='clear-chart')notes.push('Cleared the chart.')
    else if(op==='reset')notes.push('Restored the starting board.')
    else if(op==='undo')notes.push('Undid the last edit.')
    else if(op==='redo')notes.push('Restored the edit.')
    else{
      const removed=w.slots.filter(s=>s[0]==='removed').map(s=>s[2])
      if(removed.length)notes.push('Removed '+removed.map(k=>vm.before.scene.objects.find(q=>q.id===k)?.label||k).join(', ')+'.')
    }
  }
  if(!changed.some(w=>get(w,'text')===vm.response))notes.push(vm.response)
  return [...new Set(notes)].join('\n')||vm.response
}

export async function createEditor({mode,catalog,model,wasm,parse,generate,seed=[]}){
  const c=(await unpack(catalog)).get('catalog.json')
  checkMenu(c)
  const policy=mode==='toolLLM'?null:await network(model,wasm,c)
  check(policy?policy.mode===mode:typeof generate==='function','Missing or incompatible model')
  let s
  function snapshot(){
    const svg=render(c,s.scene)
    verifyImage(c,s.scene,svg)
    const objects=s.scene.objects.map(o=>o.kind==='node'?{...o,extent:dimensions(c,o),primitive:c.book.primitives[o.shape]}:o)
    return {svg,objects,focus:s.focus,layouts,layout:s.scene.layout?.axis,manualLayout:s.scene.layout?.manual,ink:c.ink,outlines:c.book.outline,details:c.book.detail,shapes:Object.keys(c.book.primitives),styles:Object.keys(c.cat.style),bars:s.scene.bars,revision:s.scene.revision,canUndo:!!(s.back.length||s.pending),
      canRedo:!!s.forward.length&&!s.pending,pending:s.pending?.[0]||''}
  }
  function reset(nodes=seed){
    s=start(initial(nodes))
    s.current=openState(c,s)
    return snapshot()
  }
  function undo(){
    if(s.pending||s.back.length)applyControl('undo')
    return snapshot()
  }
  function applyControl(action){
    const next=control(s,action)
    s={...next,current:openState(c,next)}
  }
  function redo(){
    if(!s.pending&&s.forward.length)applyControl('redo')
    return snapshot()
  }
  async function respond(input,text,command){
    let vm,raw='',bindings=[]
    try{
      const plan=command?direct(s,command):null
      bindings=plan?.provided.map(serialize)??[]
      vm=begin(c,parse,s,input.map(sop=>reading(parse,sop)),plan?.provided)
      if(plan){
        for(const action of plan.steps)vm.step(action)
      }else if(policy){
        const rep=represent(c,vm.state,vm.inputs),choose=policy.begin()
        for(;;){
          const action=choose(rep)
          if(!action)break
          rep.add(vm.step(action))
        }
      }else{
        raw=await generate(prompt(s,text))
        for(const action of parseProgram(raw))vm.step(action)
      }
      const result=vm.finish()
      const answer=summary({...result,before:s}),output=result.reply?[result.reply]:[]
      const last=result.requested.at(-1).type
      const lesson=last==='tool.draw-help'||last==='tool.draw-examples'?guide(s.scene,text,command?.topic):null
      const status=result.changed?'changed':result.reply?'chat':s.pending&&!result.session.pending?'resolved':result.session.pending?'question':'answer'
      if(command&&(result.changed||command.kind==='select'||command.kind==='cancel')){
        // Explicit UI actions update the board and selection but are not dialogue demonstrations.
        s={...result.session,index:s.index}
        s.current=s.current.replace('clock',[clock(s)])
      }
      if(!command)s=result.session
      const shown=lesson?lesson.parts.map(p=>p.body).join('\n'):command?.kind==='layout'?'Applied the '+command.preset+' layout.':answer
      return {text:shown,bindings,rawResponse:result.response,status,trace:trace(vm),board:snapshot(),lesson,
        program:program(result.requested),output,sentences:output.length?[result.response]:[],wires:result.calls.length}
    }catch(error){
      // Keep a rejected proposal visible. Never replace it with a different plan.
      return {bindings,text:'No change. '+error.message,status:'refused',trace:vm?trace(vm):[],program:raw||(vm?program(vm.calls):''),
        board:snapshot(),output:[],sentences:[],wires:vm?.calls.length??0}
    }
  }
  function evaluateGesture(gesture){
    const before=s
    let reference
    if(gesture.via==='translated'){
      // Dry run against the same immutable parent. No results enter the selected model or history.
      try{
        const {provided,steps}=direct(before,gesture)
        const vm=begin(c,parse,before,[],provided)
        for(const action of steps)vm.step(action)
        reference=vm.finish()
      }catch(error){reference={error:error.message}}
    }
    return result=>compareGesture(c,gesture.via,before,s,result,reference)
  }
  reset()
  const saveWorld=()=>dump(c,s)
  function loadWorld(text){
    s=restore(c,text)
    return snapshot()
  }
  return {snapshot,reset,undo,redo,respond,shortcut,evaluateGesture,saveWorld,loadWorld}
}
