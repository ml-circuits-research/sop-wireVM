// Verify the eight historically blocked sources against the actual distributed files.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {gunzipSync} from 'node:zlib'
import {parse} from '../sopworld/src/parser.mjs'
import {fact,verified} from '../browser/knowledge-context.mjs'
import {serialize} from '../browser/editor-wires.mjs'

export async function verifyRecovery(SQL,path,build){
  const history=JSON.parse(readFileSync('worlds/knowledge/recovered.json'))
  const recovery=new Map()
  for(const record of history){
    const bytes=readFileSync(record.path)
    const rows=parse(bytes.toString(),{ordered:true}).filter(w=>w.type.startsWith('k.')).map(fact)
    assert.equal(rows.length,record.total)
    recovery.set(record.path,{digest:createHash('sha256').update(bytes).digest('hex'),
      wires:new Map(rows.map(w=>[w.id,serialize(w)]))})
  }
  let recovered=0,partial=0,indexed=0
  for(const {file,sha256,records} of Object.values(build.domains).flat()){
    const bytes=await verified(readFileSync(path+'/'+file),sha256)
    const db=new SQL.Database(gunzipSync(bytes))
    try{
      const [[count,found]]=db.exec('SELECT (SELECT COUNT(*) FROM fact), COUNT(DISTINCT hit) FROM term')[0].values
      assert.equal(count,records)
      assert.equal(found,count)
      assert.equal(db.exec('SELECT 1 FROM term t LEFT JOIN fact f ON f.rowid=t.hit WHERE f.rowid IS NULL LIMIT 1').length,0)
      indexed+=count
      for(const [source,entry] of recovery){
        const statement=db.prepare('SELECT f.id,f.sop,f.partial,s.digest,s.license FROM fact f JOIN source s ON f.source=s.rowid WHERE s.path=?')
        statement.bind([source])
        while(statement.step()){
          const [id,sop,isPartial,digest,license]=statement.get()
          assert.equal(sop,entry.wires.get(id))
          assert.equal(digest,entry.digest)
          assert.ok(license)
          assert.ok(entry.wires.delete(id))
          recovered++
          partial+=isPartial
        }
        statement.free()
      }
    }finally{db.close()}
  }
  for(const {wires} of recovery.values())assert.equal(wires.size,0)
  assert.equal(indexed,build.records)
  assert.equal(recovered,449)
  assert.equal(partial,207)
  return {indexed,recovered,partial}
}
