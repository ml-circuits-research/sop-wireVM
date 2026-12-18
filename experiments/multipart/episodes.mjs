// Private simulator specifications. Nothing here inspects user text or feeds
// extra observations to the policy. Every prerequisite is an executed turn.
import assert from 'node:assert/strict'
import {get,handle} from '../../browser/editor-wires.mjs'
const literal=value=>'literal.'+handle(String(value))
const fact=(subject,field,value,act='write')=>({subject,field,value:String(value),act})
const ask=(subject,field,value)=>({subject,field,value:String(value)})

export function episode(sample){
  const {v,context,text,family,donor}=sample
  const u='user',bot='assistant',peer='relative'
  const known={
    person:fact(u,'name',v.person),alias:fact(bot,'name',v.alias),city:fact(u,'city',v.city),
    former:fact(u,'city',v.former),base:fact(bot,'city',v.base),job:fact(u,'work',v.job),
    age:fact(u,'age',v.age),peer:fact(peer,'name',v.peer),
    peercity:fact(peer,'city',v.peercity),peerjob:fact(peer,'work',v.peerjob)
  }
  const askFor=k=>{const f=known[k];return ask(f.subject,f.field,f.value)}
  const history=[],board=label=>({action:'node',label})
  function prior(...keys){
    for(const k of keys){
      const line=context[k]
      assert(line,'Missing context template '+k)
      history.push(known[k]?{text:line,write:[known[k]]}:{text:line,edit:board(v[k])})
    }
  }
  const target=(read,write=[],extra={})=>[...history,{text,read:read.map(askFor),write,...extra}]
  switch(family){
    case 'homeWork':prior('job','person');return target(['job'],[known.city])
    case 'correction':prior('former','alias','job');return target(['alias'],[fact(u,'city',v.city,'correct')])
    case 'kinHome':prior('peer','city');return target(['peer'],[known.peercity])
    case 'places':prior('base','city','job');return target(['city','base'])
    case 'players':prior('person','alias','age');return target(['alias','person'])
    case 'byName':
      prior('peer','peerjob','peercity','city')
      return target(['peercity','peerjob'],[],{find:v.peer})
    case 'employment':prior('age','job','city');return target(['job','age'])
    case 'details':prior('person','job');return target(['person'],[known.age,known.city])
    case 'introduce':prior('alias','city');return target(['alias'],[known.person,known.job])
    case 'kinJob':prior('peer','job');return target(['peer'],[known.peercity,known.peerjob])
    case 'greetName':prior('alias');return target(['alias'],[known.person],{greet:true})
    case 'greetCity':prior('base');return target(['base'],[known.person,known.city],{greet:true})
    case 'greetWork':prior('job');return target(['job'],[known.person],{greet:true})
    case 'recolour':
      prior('box','city','second')
      return target(['city'],[],{edit:{action:'set',label:v.box,value:v.colour}})
    case 'rename':
      prior('job','box','second')
      return target(['job'],[],{edit:{action:'rename',label:v.second,value:v.rename}})
    case 'arrow':
      prior('peer','box','second')
      return target(['peer'],[],{edit:{action:'arrow',label:v.box,value:v.second}})
    case 'shift':
      prior('person','box','city','second')
      return target(['person','city'],[],{edit:{action:'shift',label:v.second,value:v.distance}})
    case 'draw':prior('age','box');return target(['age'],[],{edit:board(v.third)})
    case 'continued':{
      const role=donor.role
      history.push({text:donor.text,donor,write:donor.facts,role})
      prior('city','box')
      return [...history,{text,read:donor.facts.map(f=>ask(peer,f.field,f.value)),role,kind:donor.kind}]
    }
    default:throw Error('Unknown fixture family')
  }
}

// Bind a prescribed logical plan only to current public object IDs and returned
// wires. Use the same public frame-link, find, lookup and report as a policy.
export async function propose(goal,v,state,send){
  const targets=new Map([['user','party.user'],['assistant','party.assistant']])
  async function subject(key){
    if(!targets.has(key)){
      const rows=goal.find?
        await send('frame-find',{field:'field.name',value:literal(goal.find)}):
        await send('frame-link',{parent:'party.user',relation:'relation.role',role:literal(goal.role??v.role),
          kind:'kind.'+(goal.donor?.kind??goal.kind??v.kind??'person')})
      const found=rows.filter(w=>w.type==='dialog.subject')
      assert.equal(found.length,1)
      targets.set(key,found[0].id)
    }
    return targets.get(key)
  }
  if(goal.greet)await send('dialog-reply',{choice:'speech.greet',source:'user'})
  for(const f of goal.write??[]){
    await send('frame-set',{subject:await subject(f.subject),field:'field.'+f.field,
      act:'act.'+f.act,value:literal(f.value)})
  }
  for(const f of goal.read??[]){
    const rows=await send('frame-lookup',{subject:await subject(f.subject),field:'field.'+f.field})
    const found=rows.filter(w=>w.type==='dialog.finding')
    assert.equal(found.length,1)
    assert.equal(get(found[0],'status'),'known')
    await send('dialog-report',{finding:found[0].id})
  }
  // A final drawing receipt remains visible alongside all earlier dialogue
  // receipts. No destructive action is included in these plans.
  if(goal.edit){
    const {action,label,value}=goal.edit
    const id=name=>state.scene.objects.find(o=>o.label===name)?.id
    const options={
      node:()=>({name:literal(label)}),
      set:()=>({target:id(label),property:'p.colour',value:literal(value)}),
      rename:()=>({target:id(label),name:literal(value)}),
      arrow:()=>({from:id(label),to:id(value)}),
      shift:()=>({target:id(label),direction:'p.left',distance:literal(value)})
    }
    await send('draw-'+action,options[action]())
  }
}
