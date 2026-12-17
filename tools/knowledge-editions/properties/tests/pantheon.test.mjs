import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {existsSync,readFileSync,readdirSync} from 'node:fs';
import {test} from 'node:test';
import {World,parse} from '../tools/sopworld/sopworld.mjs';
import {fields,birthReading,parsePantheon,projectPeople} from '../tools/import/pantheon.mjs';

const base=new URL('../docs/worlds/k.biographies/',import.meta.url);
const raw=new URL('../sources/pantheon-1/raw/pantheon.tsv',import.meta.url);
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const val=(row,key)=>row.attrs[key]?JSON.parse(row.attrs[key][0]):undefined;
const assets=parse(readFileSync(new URL('inventory.sop',base),'utf8'));
const files=readdirSync(new URL('shards/',base)).filter(file=>file!=='words.sop').sort();
const src=files.map(file=>readFileSync(new URL('shards/'+file,base)));

test('the complete native SOP inventory preserves every person and each source field',()=>{
  assert.equal(assets.length,51);
  assert.deepEqual(assets.map(asset=>val(asset,'filename')),files);
  const rows=[];
  for(const [index,bytes] of src.entries()) {
    assert.ok(bytes.length<300_000);
    assert.equal(sha(bytes),val(assets[index],'digest'));
    for(const wire of parse(bytes.toString())) {
      assert.equal(val(wire,'core.source'),'pantheon-1 1.0');
      assert.ok(fields.every(([,field])=>Object.hasOwn(wire.attrs,field)));
      rows.push(wire);
    }
  }
  assert.equal(rows.length,11341);
  assert.equal(new Set(rows.map(row=>val(row,'page_id'))).size,11341);
  if(existsSync(raw)) {
    const source=parsePantheon(readFileSync(raw));
    const nativeById=new Map(rows.map(row=>[val(row,'page_id'),row]));
    for(const person of source) assert.deepEqual(Object.fromEntries(fields.map(([,key])=>[key,val(nativeById.get(person.page_id),key)])),person);
    const second=projectPeople(source).emitted;
    for(const [index,file] of files.entries())assert.equal(sha(second[file]),sha(src[index]));
  }
});

test('source uncertainty and same-name identities are kept distinct',()=>{
  assert.deepEqual(birthReading('-384'),{year:'384 BCE',precision:'bce-year'});
  assert.deepEqual(birthReading('1237?'),{year:'1237 CE (uncertain)',precision:'uncertain-year'});
  assert.deepEqual(birthReading('530s'),{year:'530s CE',precision:'decade'});
  assert.deepEqual(birthReading('0'),{year:null,precision:'unknown'});
  const rows=src.flatMap(bytes=>parse(bytes.toString()));
  assert.equal(rows.filter(row=>!row.attrs.birthplace).length,512);
  const sameName=rows.filter(row=>val(row,'name')==='Andrew Johnson');
  assert.equal(sameName.length,2);
  assert.notEqual(val(sameName[0],'page_id'),val(sameName[1],'page_id'));
  const quoted=rows.find(row=>val(row,'page_id')==='279641');
  assert.equal(val(quoted,'name'),'Benigno "Noynoy" Aquino III');
});

test('the native world answers a real birthplace query within its declared schema',()=>{
  const world=new World({library:{'k.biographies':readFileSync(new URL('schema.sop',base),'utf8')}});
  assert.equal(world.use('k.biographies').ok,true);
  const shard=src.find(bytes=>bytes.includes('name="Aristotle"'));
  const result=world.tell(shard.toString());
  assert.ok(result.ok,JSON.stringify(result.violations));
  assert.equal(JSON.parse(world.query({type:'k.biographies.person',where:{page_id:'"308"'},seek:'birthplace'}).value),'Stageira');
});

// Lexical labels have their own provenance and cannot count as imported records.
test('the separate labels are only derived vocabulary',()=>{
  const labels=parse(readFileSync(new URL('shards/words.sop',base),'utf8'));
  assert.ok(labels.length>0);
  for(const w of labels){
    assert.equal(w.type,'core.word');
    assert.deepEqual(w.attrs['core.source'],['"hand-core 1"']);
  }
});
