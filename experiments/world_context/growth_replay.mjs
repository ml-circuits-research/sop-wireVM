// Reconstruct each prefix from its own previous accepted steps. Only the target
// request is paired with the original board for the matched comparison.
import {readFileSync,appendFileSync,writeFileSync} from 'node:fs'
import {join} from 'node:path'
import assert from 'node:assert/strict'
import {initial,start} from '../../browser/editor-scene.mjs'
import {dump,restore} from '../../browser/editor-state.mjs'
import {context} from '../../browser/editor-vm.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {initRuntime} from '../api-diagnostic/runtime.mjs'
import {request} from '../compare/inference.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {program} from '../schema_tools/translate.mjs'
import {hash,replay} from './pair.mjs'

const root=process.env.WORKDIR,folder=join(root,'growth')
const {seq,mapped,donors}=JSON.parse(readFileSync(join(folder,'join.json')))
const raw=readFileSync(join(root,'donors.jsonl'),'utf8')
assert.equal(hash(raw),donors)
const rows=new Map(raw.trim().split('\n').map(s=>{
  const r=JSON.parse(s)
  return [r.source+'/'+r.session,r]
}))
const k=Number(process.argv[2]),n=Number(process.argv[3])
assert.ok(Number.isInteger(k)&&k>=0&&k<n&&Number.isInteger(n))
const path=join(folder,'trace-'+k+'.jsonl')
const ctx=await initRuntime(),{runtime,gold}=ctx,{host,lib}=runtime
const empty=start(initial([])),memo=new Map()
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
async function generate(h){
  let s=empty,before=hash(dump(host,s))
  const records=[]
  for(const [t,[src,sid,end]] of seq[h].entries()){
    const key=src+'/'+sid,r=rows.get(key)
    assert.equal(r.split,'train')
    if(!memo.has(key))memo.set(key,await gold(empty,r))
    const {translated,response,session}=memo.get(key)
    const tx=request(runtime,s,sentences(r.syntax),r.text)
    for(const a of translated){
      wireTarget(lib.config,tx.enc,a)
      await tx.step(a)
    }
    wireTarget(lib.config,tx.enc,null)
    const size=context(host,s).length
    assert.ok(tx.enc.features.length<=lib.config.positions)
    const result=tx.finish(),next=result.session,subject='e'+(t+1)
    assert.equal(result.response,response)
    assert.equal(next.index,2*(t+1))
    assert.deepEqual(next.world.entities, [...(s.world?.entities??[]),[subject,...session.world.entities[0].slice(1)]])
    assert.deepEqual(next.world.journal,[...(s.world?.journal??[]),{...session.world.journal[0],subject,turn:2*t}])
    const snapshot=dump(host,next),after=hash(snapshot)
    const row={h,t,src,sid,size,before,after,calls:program(translated),response}
    if(mapped[h]?.[t]){
      const [slot,c]=mapped[h][t]
      assert.equal(c.split,'train')
      for(const name of ['syntax','text','calls'])assert.equal(c[name],r[name])
      assert(t>0)
      row.slot=slot
      row.base=context(host,ctx.begin(c)).length
      row.origin=[c.source,c.session]
      const [stats]=await replay(ctx,[c],s,(enc,y)=>{row.packed=encode(enc,y)})
      assert.equal(stats[0],t)
      assert.equal(stats[1],size+row.base-context(host,empty).length)
      row.growth=stats[1]
    }
    records.push(row)
    s=restore(host,snapshot)
    assert.equal(dump(host,s),snapshot)
    before=after
    if(t===seq[h].length-1)assert.equal(after,end)
  }
  appendFileSync(path,JSON.stringify(records)+'\n')
}
try{
  writeFileSync(path,'',{flag:'wx'})
  for(let h=k;h<2048;h+=n)await generate(h)
}finally{await lib.close()}
