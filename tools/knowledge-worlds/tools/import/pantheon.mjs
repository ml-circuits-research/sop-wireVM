// Import the publisher's complete fixed Pantheon 1.0 PERSON table.
import {createHash} from 'node:crypto';
import {existsSync,readFileSync,writeFileSync} from 'node:fs';
import {join,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {byText,header,text,wire,writeShards} from './lib.mjs';

export const release='pantheon-1 1.0';
export const digest='b5c7eb6830e66e796fe91b30a543041e24de7aeb794337dcd03eac786116284a';
export const publisher='https://storage.googleapis.com/pantheon-public-data/legacy_pantheon.tsv.bz2';
export const fields=Object.freeze([
 ['en_curid','page_id'],['name','name'],['numlangs','language_count_source'],
 ['birthcity','birth_city_source'],['birthstate','birth_state_source'],
 ['countryName','birth_country_label_source'],['countryCode','birth_country_code_source'],['countryCode3','birth_country_code3_source'],
 ['LAT','latitude_source'],['LON','longitude_source'],['continentName','continent_label_source'],
 ['birthyear','birth_year_source'],['gender','gender_source'],['occupation','occupation'],
 ['industry','industry'],['domain','domain'],['TotalPageViews','total_page_views_source'],
 ['L_star','l_star_source'],['StdDevPageViews','page_view_stddev_source'],['PageViewsEnglish','english_page_views_source'],
 ['PageViewsNonEnglish','non_english_page_views_source'],['AverageViews','average_views_source'],['HPI','historical_popularity_index_source']
]);
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const path=fileURLToPath(new URL('../../',import.meta.url));
const world='k.biographies';
function field(raw) {
  return /^"(?:[^"]|"")*"$/u.test(raw)?raw.slice(1,-1).replaceAll('""','"'):raw;
}
export function parsePantheon(bytes,{pinned=true}={}) {
  if(pinned&&(bytes.length!==2176393||sha(bytes)!==digest))throw Error('Unexpected Pantheon 1.0 source bytes');
  const lines=new TextDecoder('utf-8',{fatal:true}).decode(bytes).split(/\r?\n/u);
  if(lines.at(-1)==='')lines.pop();
  if(lines.shift().split('\t').join('\t')!==fields.map(([column])=>column).join('\t'))
    throw Error('Unexpected Pantheon PERSON header');
  if(pinned&&lines.length!==11341)throw Error('Incomplete Pantheon PERSON table');
  const seen=new Set();
  return lines.map((line,index)=>{
    const values=line.split('\t').map(field);
    const [page,name]=values;
    if(values.length!==fields.length||!/^[1-9]\d*$/u.test(page)||!name||seen.has(page))
      throw Error('Invalid Pantheon PERSON row '+(index+2));
    seen.add(page);
    return Object.fromEntries(fields.map(([,key],i)=>[key,values[i]]));
  });
}
export function birthReading(raw) {
  if(/^-[1-9]\d*$/u.test(raw))return {year:raw.slice(1)+' BCE',precision:'bce-year'};
  if(/^[1-9]\d*$/u.test(raw))return {year:raw+' CE',precision:'ce-year'};
  if(/^[1-9]\d*s$/u.test(raw))return {year:raw+' CE',precision:'decade'};
  if(/^[1-9]\d*\?$/u.test(raw))return {year:raw.slice(0,-1)+' CE (uncertain)',precision:'uncertain-year'};
  return {year:null,precision:'unknown'};
}
export function projectPeople(people) {
  const parts=new Map();
  let exact=0,missingCities=0,uncertain=0;
  for(const row of people) {
    const birth=birthReading(row.birth_year_source);
    const city=row.birth_city_source;
    const place=city&&city!=='Other'&&city!=='Unknown'?city:null;
    exact+=Number(['bce-year','ce-year'].includes(birth.precision));
    missingCities+=Number(!place);
    uncertain+=Number(!['bce-year','ce-year','unknown'].includes(birth.precision));
    const entries=[...Object.entries(row).map(([key,value])=>[key,text(value)]),
      ['birth_date_precision',text(birth.precision)],...(place?[['birthplace',text(place)]]:[]),
      ...(birth.year?[['birth_year',text(birth.year)]]:[])];
    const key=row.name.normalize('NFKD').slice(0,1).toLowerCase().match(/[a-z]/u)?.[0]??'other';
    const rows=parts.get(key)??[];
    rows.push({page:row.page_id,source:wire(world+'.person.p'+row.page_id,world+'.person',entries,release)});
    parts.set(key,rows);
  }
  const emitted={};
  for(const [letter,rows] of [...parts].sort(([a],[b])=>byText(a,b))) {
    rows.sort((a,b)=>Number(a.page)-Number(b.page));
    for(let i=0;i<rows.length;i+=320) {
      const key='people-'+letter+'-'+String(i/320+1).padStart(2,'0');
      emitted[key+'.sop']=header({id:world+'/shards/'+key,about:'Complete Pantheon 1.0 person record rows.',
        sources:[release+' (Yu, Ronen, Hu, Hidalgo and Pantheon/Datawheel, '+publisher+')'],
        license:'CC-BY-SA-4.0',script:'tools/import/pantheon.mjs'})+
        rows.slice(i,i+320).map(row=>row.source).join('\n')+'\n';
    }
  }
  return {emitted,exact,missingCities,uncertain};
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)) {
  const raw=process.argv[2]??join(path,'sources/pantheon-1/raw/pantheon.tsv');
  const output=join(path,'docs/worlds',world);
  if(existsSync(raw)) {
    const source=readFileSync(raw);
    const people=parsePantheon(source), result=projectPeople(people);
    writeShards(join(output,'shards'),result.emitted,'people-');
    const entries=Object.keys(result.emitted).sort(byText).map(name=>{
      const actual=readFileSync(join(output,'shards',name));
      return [name,actual.length,sha(actual)];
    });
    writeFileSync(join(output,'inventory.sop'),entries.map(([name,bytes,hash],i)=>wire(
      world+'.asset.a'+(i+1),world+'.asset',[['filename',text(name)],['bytes',text(bytes)],['digest',text(hash)]],release)).join('\n')+'\n');
    console.log(JSON.stringify({people:people.length,fields:fields.length,shards:entries.length,
      bytes:entries.reduce((n,[,bytes])=>n+bytes,0),exactBirthYears:result.exact,
      unknownBirthYears:people.length-result.exact-result.uncertain,uncertainBirthYears:result.uncertain,
      unavailableCityLabels:result.missingCities}));
  } else if(process.argv[2]||!existsSync(join(output,'inventory.sop'))) {
    throw Error('Pantheon 1.0 raw PERSON file is absent');
  }
}
