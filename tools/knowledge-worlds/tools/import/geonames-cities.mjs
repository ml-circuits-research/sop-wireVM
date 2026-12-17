import {createHash} from 'node:crypto';
import {existsSync,readFileSync,writeFileSync} from 'node:fs';
import {join,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {header,text,wire,writeShards} from './lib.mjs';

export const world='k.city-records';
export const release='geonames-cities 2026-12-10';
const publisher='https://download.geonames.org/export/dump/';
const root=fileURLToPath(new URL('../../',import.meta.url));
export const cityColumns=[
  'geoname_id','name','ascii_name','alternate_names','latitude','longitude','feature_class','feature_code',
  'country_code','secondary_country_codes','admin1_code','admin2_code','admin3_code','admin4_code',
  'population','elevation','dem','time_zone','modified'
];
export const countryColumns=[
  'country_code','iso3','iso_numeric','fips','name','capital','area','population','continent','tld',
  'currency_code','currency_name','phone','postal_format','postal_regex','languages','geoname_id',
  'neighbours','equivalent_fips'
];
const sourceFields=keys=>keys.map(key=>['name','geoname_id','country_code'].includes(key)?key:key+'_source');
export const cityKeys=sourceFields(cityColumns),countryKeys=sourceFields(countryColumns);
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const cityDigest='aaad4ac62ef77d8af4e54db736ec39f577b7981cd1927f4ddda85b38620942e4';
const countryDigest='79f8f59ea01cbb40438bf1856dd6c2ff201f03f8fc72d0530b2646aaf603ef04';

function parse(bytes,keys,primary,count,digest,{pinned=true,comments=false}={}) {
  if(pinned&&sha(bytes)!==digest)throw Error('Unexpected bytes for the pinned GeoNames extract');
  const seen=new Set();
  const rows=new TextDecoder('utf-8',{fatal:true}).decode(bytes).split(/\r?\n/u)
    .filter(line=>line.trim()&&(!comments||!line.startsWith('#'))).map((line,index)=>{
      const values=line.split('\t');
      const row=Object.fromEntries(keys.map((key,i)=>[key,values[i]]));
      if(values.length!==keys.length||!row[primary]||seen.has(row[primary]))
        throw Error('Invalid or repeated GeoNames identity at record '+(index+1));
      seen.add(row[primary]);
      return row;
    });
  if(pinned&&rows.length!==count)throw Error('Unexpected number of GeoNames records');
  return rows;
}
export function parseCities(bytes,options) {
  return parse(bytes,cityKeys,'geoname_id',34272,cityDigest,options);
}
export function parseCountries(bytes,options) {
  return parse(bytes,countryKeys,'country_code',252,countryDigest,{...options,comments:true});
}
export function cityProjection(row,country) {
  if(!/^[1-9]\d*$/u.test(row.geoname_id)||!row.name||row.feature_class_source!=='P'||!country?.name||
    !/^\d{4}-\d{2}-\d{2}$/u.test(row.modified_source))throw Error('Invalid city data or country join '+row.geoname_id);
  const population=Number(row.population_source);
  const elevation=Number(row.elevation_source);
  return {
    country:country.name,
    ...(Number.isSafeInteger(population)&&population>0&&{population}),
    ...(row.elevation_source&&Number.isSafeInteger(elevation)&&{elevation}),
    ...(row.time_zone_source&&{timezone:row.time_zone_source})
  };
}
function description(id,about) {
  return header({id:world+'/shards/'+id,about,sources:[release+' (GeoNames, '+publisher+')'],
    license:'CC-BY-4.0',script:'tools/import/geonames-cities.mjs'});
}
function slices(rows,label,about) {
  const output={}, limit=275000;
  let values=[],size=0,counter=0;
  function flush() {
    if(!values.length)return;
    const id=label+'-'+String(++counter).padStart(3,'0');
    output[id+'.sop']=description(id,about)+values.join('\n')+'\n';
    values=[];size=0;
  }
  for(const row of rows) {
    const length=Buffer.byteLength(row)+1;
    if(size+length>limit||values.length===1600)flush();
    values.push(row);size+=length;
  }
  flush();
  return output;
}
export function projectGazetteer(cities,countries) {
  const byCode=new Map(countries.map(row=>[row.country_code,row]));
  const rows=cities.map(row=>{
    const publicFields=cityProjection(row,byCode.get(row.country_code));
    return wire(world+'.city.p'+row.geoname_id,world+'.city',
      [...Object.entries(row).map(([key,value])=>[key,text(value)]),
        ...Object.entries(publicFields).map(([key,value])=>[key,typeof value==='number'?value:text(value)])],release);
  });
  const notes=countries.map(row=>wire(world+'.country.c'+row.country_code.toLowerCase(),world+'.country',
    Object.entries(row).map(([key,value])=>[key,text(value)]),release));
  return {...slices(rows,'cities','Complete GeoNames cities15000 source records.'),
    ...slices(notes,'countries','Complete GeoNames countryInfo source records.')};
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)) {
  const raw=process.argv[2]??join(root,'sources/geonames-cities-2026-12-10/raw');
  const city=join(raw,'cities15000.txt'),country=join(raw,'countryInfo.txt');
  const output=join(root,'docs/worlds',world), inventory=join(output,'inventory.sop');
  if(existsSync(city)&&existsSync(country)) {
    const cities=parseCities(readFileSync(city)),countries=parseCountries(readFileSync(country));
    const emitted=projectGazetteer(cities,countries);
    writeShards(join(output,'shards'),emitted,'cities-');
    const files=Object.keys(emitted).filter(name=>name.startsWith('cities-')).map(name=>{
      const actual=readFileSync(join(output,'shards',name));
      return [name,actual.length,sha(actual)];
    });
    writeFileSync(inventory,files.map(([name,size,digest],i)=>wire(world+'.asset.a'+(i+1),
      world+'.asset',[['filename',text(name)],['bytes',text(size)],['digest',text(digest)]],release)).join('\n')+'\n');
    console.log(JSON.stringify({cities:cities.length,countries:countries.length,shards:Object.keys(emitted).length,
      bytes:Object.values(emitted).reduce((sum,part)=>sum+Buffer.byteLength(part),0)}));
  } else if(process.argv[2]||!existsSync(inventory))throw Error('Pinned city and country source extracts are absent');
}
