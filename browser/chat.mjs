import {signature,loopInside,repeatedAnswer,repeatedCopy} from './repetition.mjs'
import {dot,loadNetwork} from './network.mjs'
import {circuitChat,DecodeError} from './reply.mjs'
export {DecodeError}
import {unit,geometry,options,parse,prefix,serialize,strings} from './points.mjs'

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

export async function createChat(zip,wasm,parseCircuit,{guard=true,search=null,copyGuard=false}={}) {
  const net=await loadNetwork(zip,wasm), geo=geometry(net)
  if(net.cfg.architecture==='circuitVSS-reply')return circuitChat(net,geo,parseCircuit,decode)
  const pointOnly=net.cfg.architecture==='pointVSA-v1'
  if(pointOnly&&search)throw Error('Search requires the field predictor')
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
  function encodeTo(end) {
    while(cached<end) {
      const step=history[cached++]
      h=transformer.step(step.point)
      if(!pointOnly&&step.source.length)step.key=net.linear('source',h)
    }
  }
  function predict(state,complete,path,onCopy) {
    encodeTo(history.length)
    if(pointOnly){
      const vector=unit(net.linear('out',h))
      if(!state.pending.size&&(state.types.length||complete)){
        const stop=state.types.length?'sentence':'turn'
        const s=dot(vector,net.atoms.get('end:'+stop))
        if(Object.keys(types).every(t=>s>dot(vector,net.atoms.get('type:'+t))))return stop
      }
      if(state.types.length>=48)return 'decode'
      return vector
    }
    let hidden=net.linear('state',h),prev=0
    function next(choices,lexical=false) {
      hidden=net.field(prev,hidden)
      const q=net.query(hidden)
      let best=-Infinity,chosen
      const alternatives=path?[]:null
      for(const choice of choices) {
        const id=ids.get(JSON.stringify(choice))
        if(id===undefined)continue
        const score=dot(q,book[id])
        alternatives?.push({id,score,choice})
        if(score>best){best=score;prev=id;chosen=choice}
      }
      if(lexical) {
        const [id,score]=net.symbols.best(q,symbols.length)
        const literal=i=>['str',words[i-symbols.length]]
        if(score>best){prev=id;chosen=literal(id)}
        if(path){
          alternatives.push({id,score,choice:literal(id)})
          // Each half has a maximum. Together they give the best remaining literal.
          for(const [a,b] of [[symbols.length,id],[id+1,symbols.length+words.length]])if(a<b){
            const [j,s]=net.symbols.best(q,a,b)
            alternatives.push({id:j,score:s,choice:literal(j)})
          }
        }
      }
      if(!chosen)throw Error('No legal prediction')
      if(path) {
        const pick=path.choose(alternatives,state.types.length,complete)
        prev=pick.id
        chosen=pick.choice
      }
      if(chosen[0]==='copy') {
        const query=net.linear('copy',hidden)
        let score=-Infinity,value
        for(const row of history)if(row.source.length>chosen[1]){
          const s=dot(query,row.key)
          if(s>score){score=s;value=row.source[chosen[1]]}
        }
        onCopy()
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
      const key=circuits.join('\n')
      const end=history.length
      let result=search?await explore(input.length):await generate()
      // Retry once without prior exchanges if a copied value has become its own answer again.
      // Reattach the retained exchanges and only the accepted continuation to the live cache.
      let copyRetry=false
      if(copyGuard&&guard&&available.length&&repeatedCopy(result,previous,key)){
        const saved=history.slice()
        try{
          replace(input)
          const retry=search?await explore(input.length):await generate()
          if(signature(retry.sentences[0])!==signature(result.sentences[0])){
            replace(saved.slice(0,end).concat(history.slice(input.length)))
            result=retry
            copyRetry=true
          }else replace(saved)
        }catch(error){replace(saved)}
      }
      control('end:turn')
      const repeated=previous?.key!==key&&(repeatedAnswer(result.sentences,previous?.sentences)||repeatedCopy(result,previous,key))
      previous={key,sentences:result.sentences.slice()}
      const {copiedFirst,...reply}=result
      return {...reply,trimmed,historyTurns:copyRetry?0:available.length,repeated,...(copyRetry?{copyRetry}: {})}
    } catch(error) {
      replace(checkpoint)
      throw error
    }
  }
  async function explore(inputLength) {
    const end=history.length,prior=end-inputLength
    // Reuse the retained exchanges for every candidate and the empty-message control.
    encodeTo(prior)
    let neutral
    if(search.needsControl){
      transformer.step(controls.get('role:user'))
      transformer.step(controls.get('end:turn'))
      neutral=transformer.step(controls.get('role:assistant'))
      transformer.truncate(prior)
    }
    encodeTo(end)
    const actual=h
    const rewind=()=>{history.length=end;cached=end;transformer.truncate(end);h=actual}
    const turns=[]
    for(const row of history) {
      if(row.point===controls.get('role:user'))turns.unshift([])
      if(row.source.length&&turns.length)turns[0].push(...row.source)
    }
    const chosen=await search.run(actual,neutral,previous,async path=>{
      rewind()
      const reply=await generate(path)
      return {reply,rows:history.slice(end)}
    },turns,search.relevance?.bind(history,controls))
    rewind()
    history.push(...chosen.rows)
    return chosen.reply
  }
  async function generate(path) {
    const extra=new Set(history.flatMap(r=>r.source))
    let state=prefix(),entries=[],saved=history.length,drift=0,wires=0,status='limit'
    const sentences=[],output=[],seen=new Set()
    let committedDrift=0,committedWires=0,copiedFirst=false
    const onCopy=()=>{if(!sentences.length)copiedFirst=true}
    for(let i=0;i<72;i++) {
      const proposal=predict(state,output.length>0,path,onCopy)
      if(proposal==='turn'){status='complete';break}
      if(proposal==='sentence'){
        const text=decode(net,entries)
        if(!text){status='empty';break}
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
      if(proposal==='decode'){status='decode';break}
      const candidate=pointOnly?null:await geo.compose(state,...proposal)
      let entry
      try{entry=geo.unbind(pointOnly?proposal:candidate.point,state,extra)}
      catch(e){
        if(e.message!=='No compatible field')throw e
        status='decode';break
      }
      const changed=!pointOnly&&JSON.stringify(entry)!==JSON.stringify(proposal)
      const actual=(changed||pointOnly)?await geo.compose(state,...entry):candidate
      drift+=Number(changed);wires++
      entries.push(entry)
      geo.append(state,...entry,actual)
      feed(await geo.features(actual.point,strings(entry[1])))
    }
    if(!sentences.length)throw new DecodeError(status==='repeat-stop'
      ?'Repetition stopped before a complete sentence. Try a shorter message.'
      :'No complete response before the generation limit.')
    // Discard any partially generated or repeated circuit, including its cached keys and values.
    history.length=saved
    cached=Math.min(saved,cached);transformer.truncate(cached)
    return {text:sentences.join(' '),sentences,output,status,copiedFirst,wires:committedWires,drift:pointOnly?null:committedDrift}
  }
  return {respond,reset,memory:net.memory}
}
