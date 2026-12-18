// The short and long branches use the same text, syntax and operation sequence.
// Resolve each candidate on its own graph before exporting the training prefix.
import assert from 'node:assert/strict'
import {hash} from './pair.mjs'

function packed(config,result){
  const {enc,targets,metrics}=result
  const wires=enc.features.map((triples,i)=>{
    const wire=Buffer.allocUnsafe(1+12*triples.length)
    const type=enc.types[config.public.length+i]
    assert.ok(type>=0&&type<256)
    wire[0]=type
    let offset=1
    for(const triple of triples)for(const v of triple){wire.writeUInt32LE(v,offset);offset+=4}
    assert.equal(offset,wire.length)
    return wire.toString('base64')
  })
  return {wires,targets,metrics}
}
export function emit(config,key,r,plain,s,old,newer){
  assert.deepEqual(old.targets.map(t=>t[1]),newer.targets.map(t=>t[1]))
  assert.ok(newer.metrics[0]>=10&&newer.metrics[1]>100)
  assert.ok(old.metrics[1]<=100)
  const size=config.public.length
  for(const [j,t] of old.targets.entries()){
    const next=newer.targets[j]
    assert.equal(next.length,t.length)
    for(let i=2;i<t.length;i++){
      const a=t[i],b=next[i]
      if(a<size||b<size){assert.equal(a,b);continue}
      assert.equal(old.enc.types[a],newer.enc.types[b])
      const left=old.enc.handles[a],right=newer.enc.handles[b]
      const node=plain.scene.objects.find(o=>o.id===left)
      if(node){
        const partner=s.scene.objects.find(o=>o.id===right)
        assert.equal(node.kind,'node')
        assert.equal(partner.kind,node.kind)
        assert.equal(partner.label,node.label)
      }else assert.equal(left,right)
    }
  }
  console.log(JSON.stringify({key,source:r.source,session:r.session,turn:r.turn,
    text:hash(r.text),syntax:hash(r.syntax),old:packed(config,old),mixed:packed(config,newer)}))
}
