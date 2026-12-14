import {signature,loopInside,repeatedAnswer} from './repetition.mjs'
import {dot,loadNetwork} from './network.mjs'
import {geometry,options,parse,prefix,serialize,strings} from './points.mjs'

function decode(net,entries) {
  const incoming=entries.map(()=>[])
  for(const [i,[,slots]] of entries.entries()) for(const [k,kind,v] of slots)
    if(kind==='ref')incoming[i+v].push('in:'+k+String(-v))
  const tokens=[],attrs=[]
  for(const [i,[type,slots]] of entries.entries()) {
    const refs=slots.filter(s=>s[1]==='ref').map(([k,,v])=>'out:'+k+v)
    const enums=slots.filter(s=>s[1]==='atom').map(([k,,v])=>k+'='+v)
    for(const [k,kind,v] of slots) if(kind==='str')for(const token of v.split(/\s+/u).filter(Boolean)){
      tokens.push(token)
      attrs.push([type,'key:'+k,'word:'+token.toLowerCase(),'cap:'+(/^\p{Lu}/u.test(token)?'True':'False'),
                  ...incoming[i],...refs,...enums])
    }
  }
  return net.realize(attrs).map(({i,gap})=>tokens[i]+gap).join('').trim()
}

export async function createChat(zip,wasm,parseCircuit,{guard=true}={}) {
  const net=await loadNetwork(zip,wasm), geo=geometry(net)
  const {types,words,symbols}=net.cfg
  const ids=new Map(symbols.map((s,i)=>[JSON.stringify(s),i]))
  const book=symbols.map((_,i)=>net.symbols.vector(i))
  const controls=new Map()
  for(const name of ['role:user','role:assistant','end:sentence','end:turn'])
    controls.set(name,await geo.features(net.atoms.get(name),[]))
  const history=[],transformer=net.transformer()
  let cached=0,h,previous
  function reset(){previous=null;history.length=0;cached=0;transformer.truncate(0);geo.clear()}
  function feed(point,source=[]){history.push({point,source})}
  function control(name){feed(controls.get(name))}
  function replace(rows) {
    history.splice(0,history.length,...rows)
    cached=0
    transformer.truncate(0)
  }
  function predict(state,complete) {
    while(cached<history.length) {
      const step=history[cached++]
      h=transformer.step(step.point)
      if(step.source.length)step.key=net.linear('source',h)
    }
    let hidden=net.linear('state',h),prev=0
    function next(choices,lexical=false) {
      hidden=net.field(prev,hidden)
      const q=net.query(hidden)
      let best=-Infinity,chosen
      for(const choice of choices) {
        const id=ids.get(JSON.stringify(choice))
        if(id===undefined)continue
        const score=dot(q,book[id])
        if(score>best){best=score;prev=id;chosen=choice}
      }
      if(lexical) {
        const [id,score]=net.symbols.best(q,symbols.length)
        if(score>best){prev=id;chosen=['str',words[id-symbols.length]]}
      }
      if(!chosen)throw Error('No legal prediction')
      if(chosen[0]==='copy') {
        const query=net.linear('copy',hidden)
        let score=-Infinity,value
        for(const row of history)if(row.source.length>chosen[1]){
          const s=dot(query,row.key)
          if(s>score){score=s;value=row.source[chosen[1]]}
        }
        return ['str',value]
      }
      return chosen
    }
    const pos=state.types.length
    const choices=pos<48?[...(state.pending.get(pos)??Object.keys(types))].sort().map(t=>['type',t]):[]
    if(pos&&!state.pending.size)choices.push(['sentence'])
    if(!pos&&complete)choices.push(['turn'])
    const [action,type]=next(choices)
    if(action!=='type')return action
    const slots=[],specs=types[type].slots
    const required=new Set(Object.keys(specs).filter(k=>specs[k].required))
    for(let i=0;i<=32;i++) {
      const keys=required.size?[]:[['close']]
      if(i<32)for(const [key,s] of Object.entries(specs))
        if(s.many||!slots.some(slot=>slot[0]===key))keys.push(['key',type,key])
      const [op,,key]=next(keys)
      if(op==='close')break
      required.delete(key)
      const values=options(types,state,type,slots,key)
      const lexical=specs[key].kinds.includes('string')
      if(lexical)for(let j=0;j<Math.max(...history.map(row=>row.source.length));j++)values.push(['copy',j])
      slots.push([key,...next(values,lexical)])
    }
    return [type,slots]
  }
  async function respond(circuits) {
    const checkpoint=history.slice()
    try {
      if(!circuits.length)throw Error('No input reading')
      control('role:user')
      for(const circuit of circuits) {
        const state=prefix()
        for(const [type,slots] of parse(circuit,parseCircuit)) {
          const v=await geo.compose(state,type,slots),values=strings(slots)
          geo.append(state,type,slots,v)
          feed(await geo.features(v.point,values),values.slice(0,8))
        }
        if(state.pending.size)throw Error('Incomplete input circuit')
        control('end:sentence')
      }
      control('end:turn')
      control('role:assistant')
      const input=history.slice(checkpoint.length)
      if(input.length>88)throw Error('Input too long. Please use a shorter message.')
      const starts=[]
      for(let i=0;i<checkpoint.length;i++)if(checkpoint[i].point===controls.get('role:user'))starts.push(i)
      const available=starts.filter(i=>checkpoint.length-i+input.length<=88)
      const trimmed=guard?(available[0]??checkpoint.length):Math.max(0,history.length-88)
      if(trimmed)replace(history.slice(trimmed))
      const result=await generate()
      control('end:turn')
      const key=circuits.join('\n')
      const repeated=previous?.key!==key&&repeatedAnswer(result.sentences,previous?.sentences)
      previous={key,sentences:result.sentences.slice()}
      return {...result,trimmed,historyTurns:available.length,repeated}
    } catch(error) {
      replace(checkpoint)
      throw error
    }
  }
  async function generate() {
    const extra=new Set(history.flatMap(r=>r.source))
    let state=prefix(),entries=[],saved=history.length,drift=0,wires=0,status='limit'
    const sentences=[],output=[],seen=new Set()
    let committedDrift=0,committedWires=0
    for(let i=0;i<72;i++) {
      const proposal=predict(state,output.length>0)
      if(proposal==='turn'){status='complete';break}
      if(proposal==='sentence'){
        const text=decode(net,entries)
        if(!text)throw Error('The model produced no text.')
        const key=signature(text)
        if(guard&&(seen.has(key)||loopInside(text))){status='repeat-stop';break}
        seen.add(key)
        committedDrift=drift;committedWires=wires
        sentences.push(text);output.push(serialize(entries));control('end:sentence')
        saved=history.length
        if(sentences.length===4){status='sentence-limit';break}
        state=prefix();entries=[]
        continue
      }
      const candidate=await geo.compose(state,...proposal)
      const entry=geo.unbind(candidate.point,state,extra)
      const changed=JSON.stringify(entry)!==JSON.stringify(proposal)
      const actual=changed?await geo.compose(state,...entry):candidate
      drift+=Number(changed);wires++
      entries.push(entry)
      geo.append(state,...entry,actual)
      feed(await geo.features(actual.point,strings(entry[1])))
    }
    if(!sentences.length)throw Error(status==='repeat-stop'
      ?'Repetition stopped before a complete sentence. Try a shorter message.'
      :'No complete response before the generation limit.')
    // Discard any partially generated or repeated circuit, including its cached keys and values.
    history.length=saved
    cached=Math.min(saved,cached);transformer.truncate(cached)
    return {text:sentences.join(' '),sentences,output,status,wires:committedWires,drift:committedDrift}
  }
  return {respond,reset,memory:net.memory}
}
