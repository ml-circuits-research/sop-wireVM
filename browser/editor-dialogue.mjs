// Typed conversation state. The caller commits this journal only after the entire program succeeds.
import {wire,atom,str,ref,get} from './editor-wires.mjs'
import {requireThat as check} from './editor-scene.mjs'

export const emptyWorld=()=>({journal:[],topic:'',mentions:[],waiting:[],clarification:[]})
const lower=x=>x.toLowerCase()
const slot=(key,field)=>JSON.stringify([key,field])
const fill=(pattern,vars)=>pattern.replace(/\{(\w+)\}/g,(_,name)=>vars[name])
const fmtKey=(value)=>JSON.stringify(value).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'))

export function view(world){
  const facts=new Map(),links=new Map()
  for(const f of world.journal){
    const k=slot(f.subject,f.field),old=facts.get(k)
    if(f.positive||!old?.positive||lower(old.value)===lower(f.value))facts.set(k,f)
    if(f.positive)links.set(f.subject,f)
  }
  return {facts,links}
}

export function dialogueText(world){
  const lines=[]
  const {facts,links}=view(world)
  for(const [key,f] of links)if(key.includes('/'))lines.push('relation '+key+' ('+f.category+') turn '+f.turn)
  for(const f of facts.values()){
    lines.push(f.subject+' ('+f.category+') '+f.field+(f.positive?' is ':' is not ')+fmtKey(f.value)+' turn '+f.turn+' speaker '+f.speaker)
  }
  if(world.topic)lines.push('topic '+world.topic)
  if(world.waiting.length)lines.push('question '+world.waiting.join(' '))
  if(world.clarification?.length)lines.push('clarify '+world.clarification[0]+' '+world.clarification[1].join(' '))
  return lines
}

export function dialogueContext(world){
  const {facts,links}=view(world),state=[]
  let i=0
  for(const [key,f] of links){
    const sep=key.lastIndexOf('/')
    if(sep>=0)state.push(wire('link'+i,'talk.relation',str('parent',key.slice(0,sep)),str('role',key.slice(sep+1)),
      str('target',key),str('category',f.category),atom('turn',f.turn)))
    i++
  }
  i=0
  for(const f of facts.values()){
    state.push(wire('fact'+i++,'talk.fact',str('subject',f.subject),str('category',f.category),
      str('field',f.field),str('content',f.value),atom('turn',f.turn),str('speaker',f.speaker),
      str('polarity',f.positive?'positive':'negative')))
  }
  if(world.topic)state.push(wire('topic','talk.topic',str('target',world.topic)))
  if(world.waiting.length){
    const [key,category,field]=world.waiting
    state.push(wire('open','talk.pending',str('subject',key),str('category',category),str('field',field)))
  }
  if(world.clarification?.length){
    const [field,keys]=world.clarification
    state.push(wire('clarification','talk.clarification',str('field',field),...keys.map(k=>str('candidate',k))))
  }
  return state
}

function pronouns(book,key){
  const [base,...roles]=key.split('/')
  const forms=book['talk-person'][base].split('|')
  if(!roles.length)return forms
  const subject=forms[1]+' '+roles.join('’s ')
  return fill(book['talk-person'].third,{subject}).split('|')
}

export function perform({book,op,args,mem,evidence,id,put,answer,index},world,names){
  const mention=(key,field)=>{
    const recent=world.mentions.filter(([subject])=>subject!==key)
    world={...world,topic:key,mentions:[...recent,[key,field,index]]}
  }
  const lastMention=key=>world.mentions.find(([k])=>k===key)?.[2]??links.get(key)?.turn
  const {facts,links}=view(world),responses=book['talk-report']
  const arg=k=>mem.get(args[k])
  const emit=(type,...slots)=>put(wire(id(),'talk.'+type,...slots)).id
  const entity=(key,category)=>emit('entity',str('key',key),str('category',category))
  const address=(who,property)=>emit('address',ref('subject',who),ref('field',property))
  function literal(k){
    const value=get(arg(k),'text').trim()
    check(evidence.has(args[k])&&value,'A value needs evidence in the current message')
    return value
  }
  function finding(subject,field,status,value,turn){
    emit('finding',str('subject',subject),str('field',field),str('status',status),
      ...(value===undefined?[]:[str('content',value)]),...(turn===undefined?[]:[atom('turn',turn)]))
  }
  function step(){
    if(op==='relate'){
      const parent=get(arg('parent'),'key'),role=lower(literal('role'))
      check(!role.includes('/')&&parent!=='?'&&parent!=='*','The relation needs one parent')
      const key=parent+'/'+role
      const types=book['talk-role-types']
      const lexical=types&&Object.hasOwn(types,role)?types[role]:undefined
      // WordNet supplies a grammatical distinction, not the situation's ontology.
      // If both roles license exactly the same pronouns, retain the explicit role.
      const proposed=get(arg('kind'),'name')
      const distinct=lexical&&lexical!==proposed&&Object.values(book['talk-reference']??{}).some(row=>{
        const kinds=row.split(' ')
        return kinds.includes(lexical)!==kinds.includes(proposed)
      })
      return entity(key,links.get(key)?.category??(distinct?lexical:proposed))
    }
    if(op==='find'){
      const match=lower(literal('mention'))
      const found=[...facts.values()].filter(f=>f.field==='name'&&f.positive&&lower(f.value)===match)
      if(found.length!==1)return entity(found.length?'*':'?','unknown')
      return entity(found[0].subject,links.get(found[0].subject).category)
    }
    if(op==='resolve'){
      const profile=book['talk-reference'][lower(literal('mention'))]
      check(typeof profile==='string','Not a supported pronoun')
      const kinds=profile.split(' ')
      let basis,selected,category='unknown',at,candidates=[]
      if(profile==='speaker'||profile==='listener'){
        basis=profile
        selected=get(mem.get('user'),profile)
        category='person'
        at=index
      }else{
        candidates=[...links.keys()].filter(k=>k.includes('/')&&kinds.includes(links.get(k).category))
        if(!candidates.length){selected='?';basis='missing'}
        else if(candidates.length===1){selected=candidates[0];basis='unique'}
        else if(candidates.includes(world.topic)&&candidates.filter(k=>lastMention(k)===lastMention(world.topic)).length===1){
          selected=world.topic
          basis='topic'
        }else{selected='*';basis='ambiguous'}
        if(links.has(selected)){
          category=links.get(selected).category
          at=links.get(selected).turn
        }
      }
      const person=entity(selected,category)
      return emit('binding',ref('entity',person),ref('mention',args.mention),str('basis',basis),
        ...candidates.map(k=>str('candidate',k)),...(at===undefined?[]:[atom('turn',at)]))
    }
    if(op==='pick'){
      check(world.clarification?.length,'No open reference')
      const [field,keys]=world.clarification,choice=lower(literal('choice'))
      const matches=keys.filter(k=>{
        const f=facts.get(slot(k,'name'))
        return k.split('/').at(-1)===choice||(f?.positive&&lower(f.value)===choice)
      })
      check(matches.length===1,'Choice does not identify one candidate')
      const key=matches[0]
      return address(entity(key,links.get(key).category),'field.'+field)
    }
    if(op==='resume')return entity(world.topic||'?',links.get(world.topic)?.category??'unknown')
    if(op==='pending'){
      check(world.waiting.length,'There is no open question')
      const [key,category,field]=world.waiting
      return address(entity(key,category),'field.'+field)
    }
    if(op==='field')return address(args.subject,args.field)
    if(op==='owner'){
      const key=get(arg('subject'),'key'),sep=key.lastIndexOf('/')
      if(!links.has(key)||sep<0)return finding(key,'parent',key==='*'?'ambiguous':'unknown')
      const parent=key.slice(0,sep),name=facts.get(slot(parent,'name'))
      if(name?.positive)return finding(key,'parent','known',name.value,name.turn)
      return finding(key,'parent','known',pronouns(book,parent)[4],links.get(key).turn)
    }
    if(op==='report'){
      const result=arg('finding'),status=get(result,'status')
      if(status==='known')return answer(get(result,'content')+'.')
      check(['ambiguous','unknown','yes','no'].includes(status),'The result cannot be reported')
      return answer(responses[status],status==='ambiguous'?'question':'answer')
    }
    const target=arg('address'),subject=mem.get(get(target,'subject')),pred=mem.get(get(target,'field'))
    const key=get(subject,'key'),category=get(subject,'category'),field=get(pred,'name')
    const old=facts.get(slot(key,field))
    if(op==='read'||op==='test'){
      if(key==='*'){
        if(op==='read'){
          const binding=[...mem.values()].find(w=>w.type==='talk.binding'&&get(w,'entity')===subject.id)
          if(binding)world={...world,clarification:[field,binding.slots.filter(t=>t[0]==='candidate').map(t=>t[2])]}
        }
        return finding(key,field,'ambiguous')
      }
      if(world.clarification?.[0]===field&&world.clarification[1].includes(key))world={...world,clarification:[]}
      if(!old)return finding(key,field,'unknown')
      mention(key,field)
      if(op==='test'){
        const v=lower(literal('value')),same=lower(old.value)===v
        const prior=world.journal.some(f=>f.subject===key&&f.field===field&&lower(f.value)===v)
        if(!same&&(!old.positive||(!prior&&!Object.hasOwn(book['talk-unique'],field))))return finding(key,field,'unknown')
        return finding(key,field,same&&old.positive?'yes':'no',undefined,old.turn)
      }
      return old.positive?finding(key,field,'known',old.value,old.turn):finding(key,field,'unknown')
    }
    check(key!=='?'&&key!=='*','The subject is ambiguous or unknown')
    const [who,whose,be,es]=pronouns(book,key)
    if(op==='ask'){
      check(!old?.positive,'This is already known')
      world={...world,waiting:[key,category,field]}
      return answer(fill(get(pred,'question'),{who,whose,be,es}),'question')
    }
    check(Object.hasOwn(book['talk-statement'],op),'Invalid fact operation')
    const value=literal('value')
    check(op!=='correct'||old,'A correction needs an earlier statement')
    if(op==='write'&&old?.positive){
      if(lower(value)===lower(old.value)){
        mention(key,field)
        return answer(responses.repeat)
      }
      if(!Object.hasOwn(book['talk-changeable'],field))return answer(responses.conflict,'question')
    }
    const fact={subject:key,category,field,value,turn:index,speaker:get(mem.get('user'),'speaker'),positive:op!=='deny'}
    const [at,kind,what]=world.waiting
    const waiting=at===key&&kind===category&&what===field?[]:world.waiting
    world={...world,journal:[...world.journal,fact],waiting}
    mention(key,field)
    finding(key,field,book['talk-statement'][op],value,index)
    if(op==='deny')return answer(responses.denied)
    const line=fill(get(pred,'confirm'),{who,whose,value,be,s:es?'s':'',article:/^[aeiou]/i.test(value)?'an':'a'})
    answer((op==='correct'?responses.correct+' ':'')+line[0].toUpperCase()+line.slice(1))
  }
  step()
  return {world,names}
}
