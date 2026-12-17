import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {existsSync,readFileSync,readdirSync} from 'node:fs';
import {test} from 'node:test';
import {parse,World} from '../tools/sopworld/sopworld.mjs';
import {projectSchemaGraph} from '../tools/import/schema-org.mjs';

const base=new URL('../docs/worlds/k.schema-vocabulary/',import.meta.url);
const raw=new URL('../sources/schema-org/raw/schemaorg-all-https.jsonld',import.meta.url);
const files=readdirSync(new URL('shards/',base)).filter(file=>file!=='words.sop').filter(name=>name.endsWith('.sop')).sort();
const digest=bytes=>createHash('sha256').update(bytes).digest('hex');
const type=name=>'k.schema-vocabulary.'+name;
const lexical=(wire,key)=>wire.attrs[key]&&JSON.parse(wire.attrs[key][0]);
const link=(wire,key)=>wire.attrs[key][0].slice(1);
const loaded=files.map(file=>[file,readFileSync(new URL('shards/'+file,base),'utf8')]);

function reconstruct(shards) {
  const wires=shards.flatMap(parse);
  const values=new Map();
  for(const wire of wires) if(wire.type===type('value')) {
    const owner=link(wire,'owner');
    const entries=values.get(owner)??[];
    entries.push(wire);
    values.set(owner,entries);
  }
  const members=id=>(values.get(id)??[]).slice().sort((a,b)=>lexical(a,'ordinal')-lexical(b,'ordinal'));
  const property=wire=>{
    const mode=lexical(wire,'mode'), text=lexical(wire,'lexical');
    if(mode==='object') return object(wire.id);
    if(mode==='list') return members(wire.id).map(property);
    if(mode==='null') return null;
    if(mode==='number') return Number(text);
    if(mode==='boolean') return text==='true';
    assert.ok(mode==='iri'||mode==='string');
    return text;
  };
  const object=id=>Object.fromEntries(members(id).map(child=>[lexical(child,'predicate'),property(child)]));
  const terms=wires.filter(wire=>wire.type===type('term')).sort((a,b)=>lexical(a,'ordinal')-lexical(b,'ordinal'));
  return {...object('k.schema-vocabulary.release'),
    '@graph':terms.map(wire=>({'@id':lexical(wire,'identifier'),...object(wire.id)}))};
}

test('all actual written shards fit size bounds, match inventory, and retain all pinned statements',()=>{
  const rows=parse(readFileSync(new URL('inventory.sop',base),'utf8'));
  assert.equal(files.length,76);
  assert.equal(rows.length,76);
  let relations=0,anchors=0,total=0;
  const actualEdges=[];
  for(const [index,[file,text]] of loaded.entries()) {
    const expected=rows[index], parsed=parse(text), byId=new Map(parsed.map(wire=>[wire.id,wire]));
    assert.equal(lexical(expected,'filename'),file);
    assert.equal(lexical(expected,'digest'),digest(text));
    assert.equal(lexical(expected,'bytes'),Buffer.byteLength(text));
    assert.ok(parsed.length<=1700&&Buffer.byteLength(text)<270000);
    assert.ok(parsed.every(wire=>lexical(wire,'core.source')==='schema-org 30.1'));
    for(const wire of parsed) if(wire.type===type('relation')) {
      relations++;
      assert.equal(byId.get(link(wire,'subject')).type,type('term'));
      assert.equal(byId.get(link(wire,'target')).type,type('reference'));
      actualEdges.push(JSON.stringify([lexical(byId.get(link(wire,'subject')),'identifier'),
        lexical(wire,'predicate'),lexical(wire,'identifier'),lexical(wire,'ordinal')]));
    }
    anchors+=parsed.filter(wire=>wire.type===type('reference')).length;
    total+=parsed.length;
  }
  assert.equal(total,46671);
  assert.equal(relations,11482);
  assert.equal(anchors,5031);
  const result=reconstruct(loaded.map(([,text])=>text));
  assert.equal(result['@graph'].length,3259);
  assert.equal(result['@graph'].reduce((n,record)=>n+Object.keys(record).length-1,0),15926);
  const source=existsSync(raw)?JSON.parse(readFileSync(raw,'utf8')):result;
  assert.deepEqual(result,source);
  const expectedEdges=source['@graph'].flatMap(node=>Object.entries(node).flatMap(([predicate,value])=>{
    if(predicate==='@id') return [];
    return (Array.isArray(value)?value:[value]).flatMap((item,index)=>{
      const identifier=predicate==='@type'&&typeof item==='string'?item:item?.['@id'];
      return identifier?[JSON.stringify([node['@id'],predicate,identifier,index+1])]:[];
    });
  }));
  assert.deepEqual(actualEdges.sort(),expectedEdges.sort());
  assert.equal(digest(loaded.map(([,text])=>text).join('')),
    '360edda19f4e1c21fd3d458aca4a8556fec9b2a4ecf3fa4dc91bc013c79e4706');
});

test('SOP conversion round-trips ordered, nested, typed, language-tagged and repeated JSON-LD values',()=>{
  const sample={'@context':{schema:'https://schema.org/',rdf:'http://example.test/rdf#'},'@graph':[
    {'@id':'schema:One','@type':['rdf:Class','schema:Two'],
      'schema:detail':[{'@value':'deux','@language':'fr'},{'@value':'2','@type':'rdf:integer'},
        {'@list':['first',{'@id':'schema:Two'},'first',2,true,null]},[]]},
    {'@id':'schema:Two','@type':'rdf:Class'}
  ]};
  const first=projectSchemaGraph(sample).files;
  assert.deepEqual(first,projectSchemaGraph(sample).files);
  assert.deepEqual(reconstruct([...first.values()]),sample);
});

test('the native world follows published subclass references in an actual shard',()=>{
  const schema=readFileSync(new URL('schema.sop',base),'utf8');
  const world=new World({library:{'k.schema-vocabulary':schema}});
  const setup=world.use('k.schema-vocabulary');
  assert.equal(setup.ok,true,JSON.stringify(setup));
  const shard=loaded.find(([,text])=>text.includes('identifier="schema:SoftwareApplication" iri='));
  const stored=world.tell(shard[1]);
  assert.equal(stored.ok,true,JSON.stringify(stored).slice(0,3000));
  const term=parse(shard[1]).find(row=>row.type===type('term')&&lexical(row,'identifier')==='schema:SoftwareApplication');
  const emitted=world.ask(type('relation')+' subject=$'+term.id+' predicate="rdfs:subClassOf" target=?anchor');
  assert.equal(emitted.length,1);
  const target=world.query({type:type('reference'),where:{iri:'"https://schema.org/CreativeWork"'},seek:'resolved'});
  assert.equal(target.value,'true');
  assert.equal(emitted[0].anchor,'$'+target.from[0]);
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
