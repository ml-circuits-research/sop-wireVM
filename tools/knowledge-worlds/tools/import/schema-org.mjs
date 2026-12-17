// Schema.org all-HTTPS JSON-LD, including attic and external vocabulary nodes.
import {createHash} from 'node:crypto';
import {existsSync,readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {dirname,join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {gzipSync} from 'node:zlib';
import {header,writeShards,byText} from './lib.mjs';

export const version='30.1';
export const revision='5f2d8cdec99b7329459ef6584e94b6a840f88471';
export const origin='https://schema.org/version/30.1/schemaorg-all-https.jsonld';
export const sourceDigest='07e7c663dbc12a0937581745e59a98ed12b8698f38e8e3b03650287d9df88ae5';
export const sourceBytes=1523088;
export const sourceId='schema-org '+version;
const vocabulary='k.schema-vocabulary';
const snapshot=vocabulary+'.release';
const root=fileURLToPath(new URL('../../',import.meta.url));
const sourceDir=join(root,'sources/schema-org');
const world=join(root,'docs/worlds',vocabulary);
const digest=bytes=>createHash('sha256').update(bytes).digest('hex');
const isObject=value=>value!==null&&typeof value==='object'&&!Array.isArray(value);
const rawValue=value=>typeof value==='string'?JSON.stringify(value):String(value);
const ref=value=>({reference:value});
function line(id,type,fields) {
    const written=Object.entries(fields).map(([key,value])=>' '+key+'='+
        (isObject(value)?'$'+value.reference:rawValue(value)));
    return '@'+id+' '+vocabulary+'.'+type+written.join('')+' core.source='+JSON.stringify(sourceId);
}

function graphIri(value,context) {
    const split=value.indexOf(':');
    const prefix=split>0?value.slice(0,split):null;
    return prefix&&typeof context[prefix]==='string'?context[prefix]+value.slice(split+1):value;
}

export function projectSchemaGraph(document,{sha=sourceDigest,bytes=sourceBytes}={}) {
    const graph=document?.['@graph'], context=document?.['@context'];
    if(!Array.isArray(graph)||!isObject(context)||Object.values(context).some(value=>typeof value!=='string'))
        throw Error('Expected the release profile with a string prefix context and a graph');
    const stats={nodes:0,statements:0,values:0,relations:0,references:0,wires:0,modes:{}};
    function children(owner,index,value,out,{predicate,iri=false}={}) {
        const id=owner+'.v'+(index+1);
        const fields={owner:ref(owner),ordinal:index+1,...(predicate===undefined?{}:{predicate})};
        let mode;
        if(Array.isArray(value)) mode='list';
        else if(isObject(value)) mode='object';
        else if(value===null) mode='null';
        else if(typeof value==='string') mode=iri?'iri':'string';
        else if(typeof value==='number'&&Number.isFinite(value)) mode='number';
        else if(typeof value==='boolean') mode='boolean';
        else throw Error('Unsupported JSON-LD value at '+id);
        const lexical=['object','list','null'].includes(mode)?{}:{lexical:
            mode==='number'&&Object.is(value,-0)?'-0':String(value)};
        out.push(line(id,'value',{...fields,mode,...lexical}));
        stats.values++;
        stats.modes[mode]=(stats.modes[mode]??0)+1;
        if(mode==='list') value.forEach((part,ordinal)=>children(id,ordinal,part,out,{iri}));
        if(mode==='object') emitFields(id,Object.entries(value),out);
    }
    function emitFields(owner,entries,out) {
        entries.forEach(([predicate,value],i)=>children(owner,i,value,out,{predicate,
            iri:predicate==='@id'||predicate==='@type'}));
    }

    const headerLines=[line(snapshot,'snapshot',{release:version,origin,revision,digest:sha,bytes,nodes:graph.length})];
    emitFields(snapshot,Object.entries(document).filter(([key])=>key!=='@graph'),headerLines);
    const identities=new Set(graph.map(node=>graphIri(node['@id'],context)));
    const seenTerms=new Set(), buckets=new Map();
    graph.forEach((node,ordinal)=>{
        const identifier=node?.['@id'];
        if(!isObject(node)||typeof identifier!=='string'||!identifier||
            (typeof node['@type']!=='string'&&!Array.isArray(node['@type'])))
            throw Error('Invalid vocabulary term at position '+ordinal);
        const iri=graphIri(identifier,context);
        if(seenTerms.has(iri)) throw Error('Duplicate vocabulary identity '+iri);
        seenTerms.add(iri);
        const id=vocabulary+'.term.'+digest(iri);
        const lines=[line(id,'term',{identifier,iri,ordinal:ordinal+1})];
        emitFields(id,Object.entries(node).filter(([predicate])=>predicate!=='@id'),lines);
        const refs=new Map();
        let relation=0;
        for(const [predicate,value] of Object.entries(node)) {
            if(predicate==='@id') continue;
            const items=Array.isArray(value)?value:[value];
            for(const [index,item] of items.entries()) {
                const objectId=typeof item==='string'&&predicate==='@type'?item:
                    isObject(item)&&typeof item['@id']==='string'&&!Object.hasOwn(item,'@value')?item['@id']:null;
                if(!objectId) continue;
                const targetIri=graphIri(objectId,context);
                const target=vocabulary+'.iri.'+digest(targetIri);
                // Shard-local identical anchors make native $refs loadable independently.
                refs.set(target,line(target,'reference',{iri:targetIri,resolved:identities.has(targetIri)}));
                lines.push(line(id+'.r'+(++relation),'relation',{subject:ref(id),predicate,target:ref(target),
                    identifier:objectId,ordinal:index+1}));
                stats.relations++;
            }
        }
        const prefix=identifier.split(':')[0];
        const name=identifier.slice(prefix.length+1);
        const key=prefix==='schema'?'terms-'+(name[0]?.toLowerCase().match(/[a-z0-9]/u)?.[0]??'other'):'external';
        const groups=buckets.get(key)??[];
        groups.push({iri,lines,refs});
        buckets.set(key,groups);
        stats.nodes++;
        stats.statements+=Object.keys(node).length-1;
    });
    const shared={sources:[sourceId+' (Schema.org sponsors and contributors, '+origin+')'],
        license:'CC-BY-SA-3.0',script:'tools/import/schema-org.mjs'};
    const make=(id,lines)=>header({id:vocabulary+'/shards/'+id,about:'Lossless Schema.org vocabulary graph projection.',...shared})+
        lines.join('\n')+'\n';
    const files=new Map([['graph-context.sop',make('graph-context',headerLines)]]);
    for(const [key,groups] of [...buckets].sort(([a],[b])=>byText(a,b))) {
        let lines=[],anchors=new Map(),part=0;
        const bytesOf=items=>items.reduce((count,text)=>count+Buffer.byteLength(text)+1,0);
        let bytes=0;
        const flush=()=>{
            if(!lines.length) return;
            const id='graph-'+key+'-'+String(++part).padStart(2,'0');
            files.set(id+'.sop',make(id,[...anchors.values(),...lines]));
            stats.references+=anchors.size;
            lines=[];anchors=new Map();bytes=0;
        };
        for(const group of groups.sort((a,b)=>byText(a.iri,b.iri))) {
            const newAnchors=()=>[...group.refs].filter(([id])=>!anchors.has(id));
            const groupBytes=bytesOf(group.lines);
            let unmatched=newAnchors();
            if(lines.length+anchors.size+group.lines.length+unmatched.length>1700||
                bytes+groupBytes+bytesOf(unmatched.map(([,text])=>text))>260000) {
                flush();
                unmatched=newAnchors();
            }
            if(group.lines.length+unmatched.length>1700||groupBytes+bytesOf(unmatched.map(([,text])=>text))>260000)
                throw Error('Single term exceeds shard size');
            for(const [id,text] of unmatched) anchors.set(id,text);
            lines.push(...group.lines);
            bytes+=groupBytes+bytesOf(unmatched.map(([,text])=>text));
        }
        flush();
    }
    stats.wires=1+stats.nodes+stats.values+stats.relations+stats.references;
    return {files,stats};
}

function run() {
    const args=process.argv.slice(2), raw=args[0]??join(sourceDir,'raw/schemaorg-all-https.jsonld'), bundle=args[1];
    if(!existsSync(raw)&&!args.length) {
        // Ordinary catalog builds use the committed pinned shards without requiring raw acquisition.
        if(!existsSync(join(world,'shards/graph-context.sop'))) throw Error('Missing Schema.org raw input and canonical shards');
        return;
    }
    const bytes=readFileSync(raw);
    if(bytes.length!==sourceBytes||digest(bytes)!==sourceDigest) throw Error('Unexpected pinned Schema.org release bytes');
    const {files,stats}=projectSchemaGraph(JSON.parse(bytes.toString('utf8')));
    writeShards(join(world,'shards'),Object.fromEntries(files),'graph-');
    const ordered=[...files.keys()].sort(byText).map(name=>[name,readFileSync(join(world,'shards',name),'utf8')]);
    const canonical=ordered.map(([,text])=>text).join('');
    const inventory=header({id:vocabulary+'/inventory',about:'Pinned shard inventory.',sources:[sourceId],
        license:'CC-BY-SA-3.0',script:'tools/import/schema-org.mjs'})+ordered.map(([filename,text],index)=>
        line(vocabulary+'.shard.'+(index+1),'shard',{filename,digest:digest(text),bytes:Buffer.byteLength(text)})).join('\n')+'\n';
    writeFileSync(join(world,'inventory.sop'),inventory);
    if(bundle) {
        mkdirSync(bundle,{recursive:true});
        const put=(name,value)=>writeFileSync(join(bundle,name),value);
        put('schema.sop',readFileSync(join(world,'schema.sop')));
        put('inventory.sop',inventory);
        put('graph.sop.gz',gzipSync(canonical,{level:9}));
        put('source.jsonld.gz',gzipSync(bytes,{level:9}));
        put('CC-BY-SA-3.0.txt',readFileSync(join(sourceDir,'CC-BY-SA-3.0.txt')));
        put('SOURCE.md',readFileSync(join(sourceDir,'SOURCE.md')));
    }
    console.log(JSON.stringify({...stats,shards:files.size,bytes:Buffer.byteLength(canonical),sha256:digest(canonical)}));
}

if(process.argv[1]&&fileURLToPath(import.meta.url)===join(dirname(process.argv[1]),'schema-org.mjs')) run();
