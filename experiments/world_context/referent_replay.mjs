// Restore each inventory or rebuild each drawing before presenting the old request.
import {createReadStream,readFileSync} from 'node:fs'
import {createInterface} from 'node:readline'
import {join} from 'node:path'
import assert from 'node:assert/strict'
import {initial,start} from '../../browser/editor-scene.mjs'
import {restore} from '../../browser/editor-state.mjs'
import {context,parseProgram} from '../../browser/editor-vm.mjs'
import {serialize} from '../../browser/editor-wires.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {initRuntime} from '../api-diagnostic/runtime.mjs'
import {request} from '../compare/inference.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {hash,replay} from './pair.mjs'

const root=process.env.WORKDIR,folder=join(root,'referents')
const {boards,targets,stamps}=JSON.parse(readFileSync(join(folder,'prefixes.json')))
const ctx=await initRuntime(),{runtime,gold,begin}=ctx,{host,lib}=runtime
const [k,n]=process.argv.slice(2).map(Number)
assert.ok(Number.isInteger(k)&&k>=0&&k<n&&Number.isInteger(n))
const inv=new Map(),edits=new Map()
for(let i=0;i<512;i+=128){
  for(const line of readFileSync(join(root,'inventory','histories-'+i+'.jsonl'),'utf8').trim().split('\n')){
    const h=JSON.parse(line)
    if(h.k%n===k){
      assert.equal(hash(h.snapshot),stamps[h.k])
      inv.set(String(h.k),h)
    }
  }
}
const needed=new Set(Object.entries(boards).filter(([i])=>Number(i)%n===k).flatMap(([,steps])=>steps.map(s=>Number(s.donor))))
let index=0
for await(const line of createInterface({input:createReadStream(join(root,'boards-v1','edits.jsonl'))})){
  if(needed.has(index))edits.set(index,line)
  index++
}
const visible=s=>hash(context(host,s).map(serialize).join('\n'))
const scenes=new Map()
async function drawing(i){
  if(scenes.has(i))return scenes.get(i)
  let s=start(initial([]))
  for(const entry of boards[i]){
    const line=edits.get(Number(entry.donor))
    assert.equal(hash(line),entry.row_sha256)
    const r=JSON.parse(line)
    assert.equal(r.split,'train')
    assert.equal(visible(s),entry.public_before_sha256)
    const tx=request(runtime,s,sentences(r.syntax),r.text)
    const [op]=parseProgram(entry.call)
    await tx.step(op)
    s=tx.finish().session
    assert.equal(visible(s),entry.public_after_sha256)
  }
  scenes.set(i,s)
  return s
}
function encode(enc,targets){
  const wires=enc.features.map((triples,i)=>{
    const kind=enc.types[lib.config.public.length+i]
    assert.ok(kind>=0&&kind<256)
    const buffer=Buffer.alloc(1+12*triples.length)
    buffer[0]=kind
    let p=1
    for(const triple of triples)for(const x of triple){buffer.writeUInt32LE(x,p);p+=4}
    assert.equal(p,buffer.length)
    return buffer.toString('base64')
  })
  return {wires,targets}
}
try{
  for(const line of readFileSync(join(folder,'mapped.jsonl'),'utf8').trim().split('\n')){
    const {kind,digest,group,ids,rows}=JSON.parse(line)
    const keys=kind==='inventory'?rows:targets[digest]
    const prefix=keys[0].history??keys[0].board
    if(Number(prefix)%n!==k)continue
    function emit(enc,choices,r){
      const t=keys[r.turn]
      assert.equal(t.history??t.board,prefix)
      assert.equal(Number(t.positions),enc.features.length)
      assert.equal(Number(t.decisions),choices.length)
      assert.equal(t.session,r.session)
      if(ids[r.turn]!=null)console.log(JSON.stringify({digest,i:ids[r.turn],t,packed:encode(enc,choices)}))
    }
    if(kind==='inventory'){
      const h=inv.get(prefix)
      h.state??=restore(host,h.snapshot)
      await replay(ctx,group,h.state,emit)
    }else{
      let s=await drawing(prefix),plain=begin(group[0])
      for(const r of group){
        const t=keys[r.turn]
        assert.equal(visible(s),t.public_before_sha256)
        const reference=await gold(plain,r)
        const tx=request(runtime,s,sentences(r.syntax),r.text)
        const decisions=[]
        for(const call of reference.translated){
          decisions.push(wireTarget(lib.config,tx.enc,call))
          await tx.step(call)
        }
        decisions.push(wireTarget(lib.config,tx.enc,null))
        const out=tx.finish()
        assert.equal(out.response,reference.response)
        assert.equal(visible(out.session),t.public_after_sha256)
        emit(tx.enc,decisions,r)
        s=out.session
        plain=reference.session
      }
    }
  }
}finally{await lib.close()}
