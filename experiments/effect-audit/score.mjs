// Diagnostic only. Keep the frozen score and model outputs unchanged.
import {isDeepStrictEqual as same} from 'node:util'
import {get} from '../../browser/editor-wires.mjs'
import {success,content,evidenceKey} from '../compare/scoring.mjs'
import {samePeople,supported} from '../compare/content.mjs'

// The UI displays the last response, not every intermediate receipt. Follow its
// 'by' edge, including across the adapter's private address construction.
export function delivered(result,calls=result.actions??result.calls){
  if(result.error||!result.response?.trim())return null
  const obs=result.observations
  const byId=new Map(obs.map(w=>[w.id,w]))
  const event=obs.findLast(w=>w.type==='vm.result'||w.type==='draw.result'||w.type==='knowledge.answer'||
    w.type==='frames.receipt'||(w.type==='draw.outcome'&&byId.get(get(w,'by'))?.type==='tool.draw-find'))
  if(!event){
    // Export has a verified SVG digest but no text receipt.
    return calls.at(-1)?.type==='tool.draw-export'&&result.svg?{kind:'export',call:calls.at(-1)}:null
  }
  if(event.type!=='draw.outcome'&&get(event,'text')!==result.response)return null
  const producer=byId.get(get(event,'by'))
  const index=obs.filter(w=>w.type.startsWith('tool.')).indexOf(producer)
  const call=calls[index]
  if(!call||producer.type!==call.type||Object.entries(call.args).some(([k,id])=>get(producer,k)!==id))return null
  if(call.type==='tool.dialog-report'){
    const finding=byId.get(get(producer,'finding'))
    if(event.type!=='vm.result'||finding?.type!=='dialog.finding'||obs.indexOf(finding)>=obs.indexOf(producer))return null
    return {kind:'session',call,proof:evidenceKey([call],obs)}
  }
  if(event.type==='knowledge.answer')return {kind:'library',call,proof:evidenceKey([call],obs)}
  if(call.type==='tool.dialog-reply')return {kind:'catalogue',call}
  return {kind:event.type+'/'+get(event,'status'),call}
}

function compareDelivery(before,gold,actual,a,b){
  if(!a||!b||a.kind!==b.kind)return {strict:false,content:false}
  // The action that generated the delivered answer supplies its proof and
  // catalogue choice. Every edit and side effect stays in the committed world.
  const expected={...gold,actions:[a.call]},got={...actual,calls:[b.call]}
  let strict=success(before,expected,got),byContent=content(before,expected,got)
  if(a.kind==='library'){
    strict&&=same(a.proof,b.proof)
    byContent&&=supported(a.proof,b.proof)
  }else if(a.kind==='session'){
    strict&&=same(a.proof,b.proof)
    byContent&&=same(a.proof.slice(2,5),b.proof.slice(2,5))&&samePeople(gold.session,actual.session,a.proof[1],b.proof[1])
  }
  return {strict,content:byContent}
}

// Raw continuation differences are diagnostic, not changes to either score.
// They include local entity IDs and the ordinal of each recorded claim.
export function continuationDiff(a,b){
  const source=s=>[s.world.journal,s.current.select('frames.role')]
  return {
    source:!same(source(a),source(b)),mentions:!same(a.world.mentions,b.world.mentions),
    undo:!same(a.back,b.back),redo:!same(a.forward,b.forward),initial:!same(a.initial,b.initial),
    layout:!same(a.scene.layout,b.scene.layout),last:a.last!==b.last,clock:a.index!==b.index,
    serial:a.scene.serial!==b.scene.serial,revision:a.scene.revision!==b.scene.revision
  }
}

export function scoreV2(before,gold,actual){
  const expected=delivered(gold,gold.actions)
  if(!expected)throw Error('Gold has no verifiable delivery')
  const got=delivered(actual,actual.calls)
  const original={strict:success(before,gold,actual),content:content(before,gold,actual)}
  return {original,...compareDelivery(before,gold,actual,expected,got),
    producer:got?.call.type??null,expected:expected.call.type,
    difference:actual.error?null:continuationDiff(gold.session,actual.session)}
}
