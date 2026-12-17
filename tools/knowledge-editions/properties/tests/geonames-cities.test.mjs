import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {existsSync,readFileSync,readdirSync} from 'node:fs';
import test from 'node:test';
import {parse,World} from '../tools/sopworld/sopworld.mjs';
import {cityKeys,countryKeys,parseCities,parseCountries,projectGazetteer,world,release} from '../tools/import/geonames-cities.mjs';
const base=new URL('../docs/worlds/'+world+'/',import.meta.url);
const source=new URL('../sources/geonames-cities-2026-12-10/raw/',import.meta.url);
const files=new Map(readdirSync(new URL('shards/',base)).filter(file=>file!=='words.sop').sort().map(file=>[
    file,readFileSync(new URL('shards/'+file,base))
]));
const val=(row,key)=>row.attrs[key]?JSON.parse(row.attrs[key][0]):undefined;
const digest=bytes=>createHash('sha256').update(bytes).digest('hex');
test('canonical SOP conserves every original city and companion country field',()=>{
    const manifest=parse(readFileSync(new URL('inventory.sop',base),'utf8'));
    assert.equal(manifest.length,97);
    for(const entry of manifest) {
        const shard=files.get(val(entry,'filename'));
        assert.equal(digest(shard),val(entry,'digest'));
        assert.equal(shard.length,Number(val(entry,'bytes')));
        assert.ok(shard.length<300_000);
    }
    const rows=[...files.values()].flatMap(bytes=>parse(bytes.toString()));
    const emittedCities=rows.filter(row=>row.type===world+'.city');
    const emittedCountries=rows.filter(row=>row.type===world+'.country');
    assert.equal(emittedCities.length,34272);
    assert.equal(emittedCountries.length,252);
    const inspect=(items,keys,primary)=>{
        const index=new Map(items.map(row=>[val(row,primary),Object.fromEntries(keys.map(key=>[key,val(row,key)]))]));
        assert.equal(index.size,items.length);
        assert.ok([...index.values()].every(record=>Object.values(record).every(value=>typeof value==='string')));
        return index;
    };
    assert.ok(rows.every(row=>val(row,'core.source')===release));
    const cityIndex=inspect(emittedCities,cityKeys,'geoname_id'),countryIndex=inspect(emittedCountries,countryKeys,'country_code');
    const rawCities=new URL('cities15000.txt',source),rawCountries=new URL('countryInfo.txt',source);
    if(existsSync(rawCities)&&existsSync(rawCountries)) {
        const cities=parseCities(readFileSync(rawCities)),countries=parseCountries(readFileSync(rawCountries));
        for(const record of cities)assert.deepEqual(cityIndex.get(record.geoname_id),record);
        for(const record of countries)assert.deepEqual(countryIndex.get(record.country_code),record);
        const regenerated=projectGazetteer(cities,countries);
        for(const [name,bytes] of files)assert.equal(digest(regenerated[name]),digest(bytes));
    }
});
test('a native city lookup retains the official record, qualified country, and typed elevation',()=>{
    const runtime=new World({library:{[world]:readFileSync(new URL('schema.sop',base),'utf8')}});
    assert.ok(runtime.use(world).ok);
    const city=[...files.values()].find(bytes=>bytes.includes('p2988507 '));
    const loaded=runtime.tell(city.toString());
    assert.ok(loaded.ok,JSON.stringify(loaded.violations));
    assert.equal(JSON.parse(runtime.query({type:world+'.city',where:{geoname_id:'"2988507"'},seek:'country'}).value),'France');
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
