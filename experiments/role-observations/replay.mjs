// JSONL peer of compare/encode.mjs. Only the framing of the wire bank and
// choice targets is reproduced here. Both paths use the shared JS executor.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {createInterface} from 'node:readline'
import {represent} from '../../browser/editor-wires.mjs'
import {constantFeatures} from '../../browser/editor-encoder.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {start,initial} from '../../browser/editor-scene.mjs'
import {dump,restore} from '../../browser/editor-state.mjs'
import {request} from '../compare/inference.mjs'
import {translator,program} from '../schema_tools/translate.mjs'
import {decode,sentences} from '../schema_tools/load.mjs'
import {referencePolicy} from './reference-policy.mjs'

const here=import.meta.dirname
const sha=x=>createHash('sha256').update(x).digest('hex')
const read=f=>readFileSync(resolve(here,f))
const load=f=>JSON.parse(read(f))
const home=()=>resolve(process.env.R,'../compare/typed')
export function editionOptions(arm){
  const prepared=load(resolve(home(),'prepared.json'))
  assert.equal(prepared.arm,'typed')
  assert.equal(sha(read(resolve(home(),'menu.json'))),prepared.menu)
  // The old provenance deliberately does not cover the experimental files.
  // Bind them separately alongside the declared frozen simulator revision.
  const files=['reference-policy.mjs','replay.mjs','build.mjs','noun-index.mjs',
    'schemas/frames/role-observations.sop','worlds/frames/boundary.json',
    'worlds/frames/effects.sop','worlds/frames/modules.sop',
    '../../browser/experimental/role-observations/provider.mjs',
    '../../browser/editor-encoder.mjs','../../browser/policy-contract.mjs',
    '../schema_tools/frames.mjs','../schema_tools/translate.mjs',
    '../compare/inference.mjs','../compare/restore-menu.mjs',
    '../references/network.mjs','../references/space.mjs','../references/propagation.mjs',
    '../references/recode.mjs']
  const implementation=sha(JSON.stringify([prepared.implementation,files.map(name=>[name,sha(read(name))])]))
  const opts={arm,implementation,sourceMenu:prepared.menu}
  if(arm==='roles'){
    const dir=process.env.ROLE_BUILD??resolve(process.env.R,'role-observations')
    opts.packDigest=load('build-results.json').digest
    opts.pack=read(resolve(dir,'role-observations.json'))
  }
  return opts
}

export async function nativeRuntime(){
  const {catalog}=await import('../editor/current-catalog.mjs')
  const {combined}=await import('../schema_tools/combined.mjs')
  const {library}=await import('../schema_tools/library.mjs')
  return {...combined(catalog,{library:await library()}),parse:decode}
}

function symbol(type,features){
  assert(Number.isInteger(type)&&type>=0&&type<256)
  const bytes=Buffer.alloc(1+12*features.length)
  bytes[0]=type
  let pos=1
  for(const triple of features)for(const x of triple)pos=bytes.writeUInt32LE(x,pos)
  assert.equal(pos,bytes.length)
  return bytes.toString('base64')
}
export function description(policy){
  const c=policy.runtime.lib.config
  const types=represent(c,[],[]).types
  const constants=constantFeatures(c).map((f,i)=>symbol(types[i],f))
  const {ops,slots,classes,domain,public:values,positions,limit,languageTokens,programTokens}=c
  const out={stamps:policy.stamps,constants,
    catalog:{ops,slots,classes,domain,public:values,positions,limit,languageTokens,programTokens}}
  if(policy.version.arm==='roles')out.edition=policy.version
  return out
}

// Source translations run on a different transaction. The policy boundary
// receives a state, the reader's syntax and the current text only.
async function translation(runtime,state,row,syntax,convert){
  const control=request({host:runtime.host,parse:runtime.parse},state,syntax,row.text)
  const original=parseProgram(row.calls),blocks=[]
  for(const call of original){
    const at=control.observations.length
    await control.step(call)
    blocks.push(control.observations.slice(at))
  }
  return {reference:control.finish(),calls:parseProgram(program(convert(original,blocks)))}
}

export async function encodeBatch(policy,groups,inspect){
  const {runtime}=policy,{lib,host}=runtime,config=lib.config
  const convert=translator(lib),bank=new Map(),wires=[],gold=[],lens=[],parts=[],language=[]
  const digest=createHash('sha256')
  for(const group of groups){
    const head=group[0]
    let state=head.module?start(initial([])):restore(host,head.initial_world)
    for(const [index,row] of group.entries()){
      assert.equal(row.session,head.session)
      assert.equal(row.module,head.module)
      assert.equal(row.split,head.split)
      assert.equal(Number(row.turn),index)
      const syntax=sentences(row.syntax)
      const tx=policy.open(state,syntax,row.text)
      const {calls,reference}=row.module?{calls:parseProgram(row.calls)}:
        await translation(runtime,state,row,syntax,convert)
      const emit=row.example!=='context'
      assert(calls.length<=config.limit)
      const {enc}=tx
      for(const call of [...calls,null]){
        const target=wireTarget(config,enc,call)
        if(emit)gold.push([lens.length,...target])
        if(call)await tx.step(call)
      }
      const outcome=tx.finish()
      const snapshot=dump(host,outcome.session)
      if(reference){
        assert.equal(snapshot,dump(host,reference.session))
        assert.equal(outcome.response,reference.response)
        assert.equal(outcome.svg,reference.svg)
      }else{
        assert.equal(state.index,2*index)
        assert.equal(outcome.response,row.expected)
      }
      const length=enc.features.length
      assert(length<=config.positions)
      assert.equal(enc.types.length,config.public.length+length)
      if(emit){
        for(const [i,f] of enc.features.entries()){
          const code=symbol(enc.types[config.public.length+i],f)
          if(!bank.has(code))bank.set(code,bank.size)
          wires.push(bank.get(code))
        }
        const code=program(calls)
        digest.update(JSON.stringify([row.source,row.split,row.session,row.turn,code])+'\n')
        language.push([tx.board,code])
        lens.push(length)
        parts.push([row.module??'common',row.split])
      }
      if(inspect)await inspect({row,state,tx,outcome,calls})
      state=restore(host,snapshot)
    }
  }
  return {bank:[...bank.keys()],wires,gold,lens,parts,language,digest:digest.digest('hex')}
}

async function main(){
  const arm=process.argv[2]
  assert(['control','roles'].includes(arm),'Select control or roles explicitly')
  const base=await nativeRuntime()
  try{
    const control=await referencePolicy(base,editionOptions('control'))
    const {constants,...menu}=description(control)
    assert.deepEqual(menu,load(resolve(home(),'menu.json')))
    const policy=arm==='roles'?await referencePolicy(base,editionOptions(arm)):control
    for await(const line of createInterface({input:process.stdin})){
      const groups=JSON.parse(line)
      console.log(JSON.stringify(groups===null?description(policy):await encodeBatch(policy,groups)))
    }
  }finally{await base.lib.close?.()}
}
if(process.argv[1]===import.meta.filename)await main()
