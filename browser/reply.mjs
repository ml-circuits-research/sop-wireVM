// Whole-turn encoding and decoding, with reference namespaces local to each sentence.
import {dot} from './network.mjs'
import {advance,parse,prefix,serialize,strings,unit} from './points.mjs'
import {repeatedAnswer} from './repetition.mjs'

export class DecodeError extends Error {}

const mul=(a,b)=>a.map((x,i)=>x*b[i])
const add=(a,b,scale=1)=>{for(let j=0;j<a.length;j++)a[j]+=scale*b[j];return a}
const norm=x=>Math.sqrt(dot(x,x))
export function replyCodec(net,geo) {
  const atom=k=>net.atoms.get(k)
  function max(point,label,lo,hi) {
    let best=-Infinity,index
    for(let i=lo;i<=hi;i++){
      const s=dot(point,atom(label+i))
      if(s>best){best=s;index=i}
    }
    if(index===undefined)throw Error('Invalid reply span')
    return index
  }
  function header(ends){
    const h=add(atom('turn-wires:'+ends.at(-1)).slice(),atom('turn-parts:'+ends.length))
    for(let j=0;j<ends.length-1;j++)add(h,mul(atom('boundary:'+j),atom('after:'+ends[j])))
    return h
  }
  function flatten(parts) {
    const wires=[],ends=[]
    for(const part of parts) {
      const locals=part.map(e=>geo.local(...e))
      const edges=part.map(()=>[])
      for(const [i,[type,slots]] of part.entries())for(const [key,kind,v] of slots)if(kind==='ref'){
        const role=geo.role(type,key)
        edges[i+v].push(mul(mul(atom('inverse'),role),locals[i]))
        edges[i].push(mul(role,locals[i+v]))
      }
      for(const [i,p] of locals.entries()){
        const e=edges[i]
        const sum=e.reduce((a,b)=>add(a,b),new Float32Array(net.dim))
        wires.push(e.length?unit(add(p.slice(),unit(sum),.35)):p)
      }
      ends.push(wires.length)
    }
    if(ends.length>24||ends.at(-1)>128)throw Error('Input too long. Please use a shorter message.')
    const total=header(ends)
    for(const [i,p] of wires.entries())add(total,mul(atom('pos:'+i),p))
    return {point:unit(total),total,wires}
  }
  function unbind(point,extra){
    const n=max(point,'turn-wires:',1,128)
    const count=max(point,'turn-parts:',1,Math.min(n,24))
    const ends=[]
    let start=0
    for(let i=0;i<count-1;i++){
      start=max(mul(point,atom('boundary:'+i)),'after:',start+1,n-(count-1-i))
      ends.push(start)
    }
    ends.push(n)
    function assemble(residual,wires) {
      const parts=[]
      let a=0
      for(const end of ends) {
        if(end-a>48)return null
        const state={...prefix(),limit:end-a},part=[]
        for(let j=a;j<end;j++){
          const p=mul(residual,atom('pos:'+j))
          if(wires)add(p,wires[j])
          let entry
          try{entry=geo.unbind(p,state,extra)}catch(e){
            if(e.message==='No compatible field')return null
            throw e
          }
          const pending=advance(net.cfg.types,state,...entry)
          if(!pending)return null
          state.pending=pending
          state.types.push(entry[0])
          part.push(entry)
        }
        if(state.pending.size)return null
        parts.push(part)
        a=end
      }
      return parts
    }
    const h=header(ends)
    const parts=assemble(add(point.slice(),h,-dot(point,h)/dot(h,h)))
    if(!parts)return null
    const estimate=flatten(parts)
    const normRatio=norm(estimate.total)/norm(point)
    const err=add(point.map(x=>x*normRatio),estimate.total,-1)
    if(norm(err)>=.001*norm(estimate.total)){
      const trial=assemble(err,estimate.wires)
      if(trial){
        const next=flatten(trial)
        if(dot(point,next.point)>dot(point,estimate.point))return {parts:trial,point:next.point}
      }
    }
    return {parts,point:estimate.point}
  }
  return {flatten,unbind}
}

export function circuitChat(net,geo,parseCircuit,decode) {
  const codec=replyCodec(net,geo),transformer=net.transformer(),history=[]
  let previous
  function reset(){previous=null;history.length=0;transformer.truncate(0);geo.clear()}
  async function respond(circuits){
    if(!circuits.length)throw Error('No input reading')
    const parts=circuits.map(c=>parse(c,parseCircuit))
    const values=[]
    for(const [,slots] of parts.flat()){
      await geo.prepare(slots)
      values.push(...strings(slots))
    }
    const input=codec.flatten(parts).point
    const retained=history.slice(-63)
    const extra=new Set([...retained.flatMap(r=>r.values),...values])
    transformer.truncate(0)
    transformer.step(null,3)
    for(const turn of retained){
      transformer.step(turn.input,0)
      transformer.step(turn.answer,1)
    }
    const vector=unit(net.linear('out',transformer.step(input,0)))
    const result=codec.unbind(vector,extra)
    if(!result)throw new DecodeError('circuitVSS could not decode a complete reply. The conversation is unchanged.')
    const output=result.parts.map(serialize),sentences=result.parts.map(part=>decode(net,part))
    const text=sentences.join(' ').trim()
    if(!text)throw new DecodeError('The model produced no text.')
    const repeated=repeatedAnswer(sentences,previous)
    const trimmed=history.length-retained.length
    history.splice(0,trimmed)
    history.push({input,values,answer:result.point})
    previous=sentences
    return {text,sentences,output,cosine:dot(vector,result.point)/net.dim,status:'complete',
      wires:result.parts.flat().length,drift:null,trimmed,historyTurns:retained.length,repeated}
  }
  return {respond,reset,memory:net.memory}
}
