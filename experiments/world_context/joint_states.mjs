// For development, reproduce the whole prefix, including any context clicks,
// on the exact 540-session inventory control. Never use training edits here.
import assert from 'node:assert/strict'
import {join} from 'node:path'
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs'
import {gzipSync} from 'node:zlib'
import {initRuntime} from '../api-diagnostic/runtime.mjs'
import {parseProgram,context} from '../../browser/editor-vm.mjs'
import {serialize} from '../../browser/editor-wires.mjs'
import {dump} from '../../browser/editor-state.mjs'
import {request} from '../compare/inference.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {hash} from './pair.mjs'

const root=process.env.WORKDIR,dir=join(root,'joint-language'),cache=join(dir,'prefix')
const [shard,count]=process.argv.slice(2).map(Number)
mkdirSync(cache,{recursive:true})
const read=f=>readFileSync(join(root,f),'utf8')
const input=read('joint-language/input.jsonl').trimEnd().split('\n').map(JSON.parse)
const targets=new Map(input.filter(r=>r.split==='dev').map(r=>[r.key,r]))
const raw=read('dev.jsonl'),edits=[],groups=[]
for(const line of raw.trimEnd().split('\n')){
  const g=JSON.parse(line)
  if(g[0].source.startsWith('talk-reference-'))groups.push(hash(line))
  else for(const r of g){
    const a=parseProgram(r.calls)
    if(a.length===1&&['tool.draw-shape','tool.draw-node'].includes(a[0].type))edits.push(r)
  }
}
assert.ok(targets.size===240&&groups.length===540)
const {runtime,begin,gold}=await initRuntime()
const visible=s=>hash(context(runtime.host,s).map(serialize).join('\n'))
async function perform(s,r,steps){
  assert.equal(r.split,'dev')
  const t=request(runtime,s,sentences(r.syntax),r.text)
  for(const a of steps)await t.step(a)
  return t.finish().session
}
let done=0
try{
  for(let i=0;i<8;i++){
    const spec=JSON.parse(read('referents/dev-'+i+'-8.json'))
    assert.equal(spec.digest,hash(raw))
    for(const entry of spec.rows){
      if(entry.i%count!==shard)continue
      const r=targets.get(groups[entry.i])
      if(!r)continue
      const {group,point,key}=r
      let s=begin(group[0])
      for(const k of entry.ids)s=await perform(s,edits[k],parseProgram(edits[k].calls))
      let plain=begin(group[0])
      for(let j=0;j<point;j++){
        const v=await gold(plain,group[j])
        plain=v.session
        s=await perform(s,group[j],v.translated)
      }
      const v=await gold(plain,group[point])
      assert.equal(visible(s),entry.hashes[point])
      const proof={key,prior:s.index/2,wires:context(runtime.host,s).length,translated:v.translated,
        snapshot:dump(runtime.host,s),before:visible(s),board:entry.i}
      assert.ok(proof.prior>=10&&proof.wires>100)
      writeFileSync(join(cache,key+'.gz'),gzipSync(JSON.stringify(proof),{level:1}),{flag:'wx'})
      done++
    }
  }
}finally{await runtime.lib.close()}
console.log('development',shard,done)
