// Portable opt-in, after combined() or restoreMenu() and before opening a turn.
// No new execution or graph algorithm. Only the public observation provider,
// schema, type masks and compatibility digest change between the two arms.
import {attachRoleObservations} from '../../browser/experimental/role-observations/provider.mjs'
import {request} from '../compare/inference.mjs'
import {referenceNetwork} from '../references/network.mjs'

const sha=x=>typeof x==='string'&&/^[0-9a-f]{64}$/.test(x)
async function digest(x){
  const bytes=new TextEncoder().encode(JSON.stringify(x))
  const data=new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))
  return Array.from(data,n=>n.toString(16).padStart(2,'0')).join('')
}

export async function referencePolicy(base,{arm,sourceMenu,implementation,pack,packDigest}){
  if(!['control','roles'].includes(arm)||!sha(sourceMenu)||!sha(implementation))
    throw Error('Expected a pinned control or roles experiment')
  if(base.projection||!base.lib?.observeTypes||base.lib.roleDigest||base.lib.config.ops.length!==67)
    throw Error('Expected unmodified typed runtime')
  const initial=base.lib.config
  if(initial.dataset&&initial.dataset!==sourceMenu)throw Error('Incompatible source menu')
  if(arm==='control'&&(pack||packDigest))throw Error('Unexpected observer in control')
  if(arm==='roles'&&(!pack||!sha(packDigest)))throw Error('Expected a verified observation pack')
  // These two stamps continue to verify the unmodified source recipes.
  const stamps=[await digest(base.lib.profile),
    await digest([initial.ops,initial.slots,initial.types,initial.public])]
  const active=arm==='roles'?await attachRoleObservations(base,pack,packDigest):base
  const {lib}=active
  const {classes,domain,bins,dim,positions,limit}=lib.config
  const version={arm,implementation,sourceMenu,observer:lib.roleDigest??null,
    profile:await digest(lib.profile),effects:await digest(lib.effects),
    layout:await digest([classes,domain,bins,dim,positions,limit]),stamps}
  const dataset=arm==='roles'?await digest(version):sourceMenu
  // Never mutate the staged runtime or let a frozen native checkpoint pass as
  // an augmented one. referenceNetwork rejects a mismatched manifest.dataset.
  const config={...lib.config,dataset}
  const runtime={...active,lib:{...lib,config}}
  return {runtime,stamps,version:{...version,dataset},
    open:(state,reading,text)=>request(runtime,state,reading,text),
    load:(archive,kernel,options)=>referenceNetwork(archive,kernel,config,options)}
}
