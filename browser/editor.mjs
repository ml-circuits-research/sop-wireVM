// Identical public board, evidence checks, tool contracts and transaction boundaries for all three strategies.
import {unpack,network} from './editor-network.mjs'
import {initial,start,requireThat as check} from './editor-scene.mjs'
import {render,verifyImage} from './editor-svg.mjs'
import {represent,reading,get,serialize} from './editor-wires.mjs'
import {begin,parseProgram,program,control} from './editor-vm.mjs'

export function sceneText(s){
  const bits=[]
  for(const o of s.scene.objects){
    let desc=o.shape+' '+o.size+' '+o.x+','+o.y+(o.width?' '+o.width+'x'+o.height:'')
    if(o.kind==='edge')desc=o.start+'->'+o.end+' '+o.style
    if(o.kind==='group')desc='group '+o.members.join(' ')
    bits.push(o.id+' '+JSON.stringify(o.label)+' '+desc+' '+o.colour+(o.background?' fill '+o.background:''))
  }
  if(s.scene.bars.length)bits.push('bars '+s.scene.bars.map(([k,v])=>k+' '+v+(Number.isInteger(v)?'.0':'')).join(', '))
  if(s.focus)bits.push('selected '+s.focus)
  if(s.pending)bits.push('waiting '+s.pending[0]+' '+s.pending[1]+' '+s.pending[2].join(' '))
  for(const [owner,name] of s.names)bits.push(owner+' named '+name)
  bits.push('rev '+s.scene.revision+' undo '+s.back.length+' redo '+s.forward.length)
  if(s.last)bits.push('last edit '+s.last)
  return bits.join('\n')
}
export function prompt(session,history,text){
  const clean=s=>s.replaceAll('<','‹').replaceAll('>','›')
  const prior=history.map(([a,b])=>'User '+clean(a)+'\nAssistant '+clean(b)+'\n').join('')
  return '<start_of_turn>user\n'+prior+'Board\n'+sceneText(session)+'\nRequest '+clean(text)+'<end_of_turn>\n<start_of_turn>model\n'
}

function trace(vm){
  const result=[]
  for(const w of vm.events){
    if(w.type.startsWith('tool.'))result.push({action:serialize(w),result:''})
    else{
      const last=result.at(-1)
      if(['draw.result','draw.outcome'].includes(w.type))last.result=get(w,'text')||get(w,'status')
      else if(['draw.node','draw.selection','draw.edge','draw.group','draw.svg'].includes(w.type))last.result=w.id
    }
  }
  return result
}
// Display summaries are derived only from committed state and executed calls.
// The raw tool replies remain in the trace and in the text policy's context.
function summary(vm){
  if(!vm.changed)return vm.response
  const {scene}=vm.session
  const labels=k=>scene.objects.find(o=>o.id===k)?.label||k
  const changed=vm.events.filter(w=>w.type==='draw.result'&&get(w,'status')==='changed')
  const notes=[]
  const created=new Set(vm.events.filter(w=>w.type==='draw.node').map(w=>w.id))
  for(const w of changed){
    const o=scene.objects.find(q=>q.id===get(w,'object'))
    const op=vm.requested.find(v=>v.id===get(w,'by')).type.slice(10)
    if(o){
      if(o.kind==='edge')notes.push(labels(o.start)+' → '+labels(o.end)+(o.label?' · '+o.label:'')+(o.style==='solid'?'':' · '+o.style))
      else if(o.kind==='group')notes.push(o.label+' · '+o.members.map(labels).join(', '))
      else notes.push((created.has(o.id)?'Added ':'')+o.label+' · '+[o.colour,o.width?'':o.size,o.shape].filter(Boolean).join(' ')+(o.width?' · '+o.width+' × '+o.height:'')+' · ('+o.x+', '+o.y+')')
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
  const policy=mode==='toolLLM'?null:await network(model,wasm,c)
  check(policy?policy.mode===mode:typeof generate==='function','Missing or incompatible model')
  let s,history
  function snapshot(){
    const svg=render(c,s.scene)
    verifyImage(c,s.scene,svg)
    return {svg,objects:s.scene.objects,bars:s.scene.bars,revision:s.scene.revision,canUndo:!!(s.back.length||s.pending),
      canRedo:!!s.forward.length&&!s.pending,pending:s.pending?.[0]||''}
  }
  function reset(nodes=seed){
    s=start(initial(nodes))
    history=[]
    return snapshot()
  }
  function undo(){
    if(s.pending||s.back.length)s=control(s,'undo')
    return snapshot()
  }
  function redo(){
    if(!s.pending&&s.forward.length)s=control(s,'redo')
    return snapshot()
  }
  async function respond(input,text,command){
    let vm,raw=''
    try{
      vm=begin(c,parse,s,input.map(sop=>reading(parse,sop)))
      if(command){
        check(['help','examples'].includes(command),'Unsupported control')
        vm.step({type:'tool.draw-'+command,args:{source:'user'}})
      }else if(policy){
        const rep=represent(c,vm.state,vm.inputs),choose=policy.begin()
        for(;;){
          const action=choose(rep)
          if(!action)break
          rep.add(vm.step(action))
        }
      }else{
        raw=await generate(s,history,text)
        for(const action of parseProgram(raw))vm.step(action)
      }
      const result=vm.finish()
      const answer=summary({...result,before:s}),output=result.reply?[result.reply]:[]
      const last=result.requested.at(-1).type
      const catalog=last==='tool.draw-help'?c.book.help:last==='tool.draw-examples'?c.book.example:null
      const status=result.changed?'changed':result.reply?'chat':s.pending&&!result.session.pending?'resolved':result.session.pending?'question':'answer'
      if(!command){
        s=result.session
        history.push([text,result.response])
      }
      return {text:answer,rawResponse:result.response,status,trace:trace(vm),board:snapshot(),catalog,exampleList:last==='tool.draw-examples',
        program:program(result.requested),output,sentences:output.length?[result.response]:[],wires:result.calls.length}
    }catch(error){
      // Keep a rejected proposal visible. Never replace it with a different plan.
      if(!command)history.push([text,''])
      return {text:'No change. '+error.message,status:'refused',trace:vm?trace(vm):[],program:raw||(vm?program(vm.calls):''),
        board:snapshot(),output:[],sentences:[],wires:vm?.calls.length??0}
    }
  }
  reset()
  return {snapshot,reset,undo,redo,respond}
}
