// Reconstruct the successor catalog from verified inputs in this repository.
// Use an isolated output so existing editors keep their signed SQLite version.
import {readFileSync,existsSync,mkdirSync,copyFileSync,writeFileSync} from 'node:fs'
import {execFileSync} from 'node:child_process'
import {resolve,relative,dirname,join} from 'node:path'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
import {version,build} from '../sopworld/docs/sopworld.mjs'

const root=resolve(import.meta.dirname,'..')
const name=process.argv[2]==='--out'?process.argv[3]:'knowledge-properties'
assert.match(name,/^[a-zA-Z0-9][a-zA-Z0-9_-]*$/)
const out=join(root,'runs',name)
const sha=b=>createHash('sha256').update(b).digest('hex')
const read=p=>readFileSync(join(root,p),'utf8')
const rows=p=>read(p).trim().split('\n').slice(1).map(s=>s.split('\t'))
const files=new Map(),generated=new Map()
for(const [prefix,manifest] of [['','tools/knowledge-worlds/MANIFEST.tsv'],['docs/worlds/','schemas/worlds/MANIFEST.tsv']]){
  for(const [p,path,,digest] of rows(manifest))files.set(prefix+p,{path,digest})
}
for(const [p,path,digest] of rows('tools/knowledge-editions/properties/edition.tsv')){
  if(path==='generated'){
    files.delete(p)
    generated.set(p,digest)
  }else files.set(p,{path,digest})
}
// Use the maintained engine. Preserve its source commit with the generated index.
const engine='sopworld/docs/sopworld.mjs'
const pin=JSON.parse(read('tools/knowledge-editions/properties/engine.json'))
files.set('tools/sopworld/sopworld.mjs',{path:engine,digest:pin.sha256})
files.delete('tools/sopworld/VERSION')
if(existsSync(out))throw Error('Output exists. Choose a fresh build directory with --out.')
for(const [dest,{path,digest}] of files){
  assert(!relative(out,resolve(out,dest)).startsWith('..'))
  assert(!relative(root,resolve(root,path)).startsWith('..'))
  const source=join(root,path)
  assert.equal(sha(readFileSync(source)),digest,path)
  mkdirSync(dirname(join(out,dest)),{recursive:true})
  copyFileSync(source,join(out,dest))
}
writeFileSync(join(out,'tools/sopworld/VERSION'),[
  'repository: ml-circuits-research/sop-wireVM','commit: '+pin.commit,'file: '+engine,
  'version: '+version,'build: '+build.hash,'sha256: '+pin.sha256,''
].join('\n'))
const run=(...args)=>execFileSync(process.execPath,args,{cwd:out,stdio:'inherit'})
run('tools/build-catalog.mjs')
for(const [file,digest] of generated){
  let bytes=readFileSync(join(out,file))
  if(file.endsWith('/index.json')){
    const index=JSON.parse(bytes)
    assert.equal(index.sopworld,pin.commit.slice(0,7))
    // Compare the catalog to the retired build allowing only the new engine identity.
    index.sopworld='5384940'
    bytes=JSON.stringify(index,null,1)+'\n'
  }
  assert.equal(sha(bytes),digest,file)
}
console.log('Verified catalog against the retired checkout at',relative(root,out))
// The retired input omitted key labels in several modules. Generate only
// schema-derived vocabulary in this copy and validate the published result.
run('tools/key-words.mjs')
run('tools/lang-en-closed.mjs','--check')
run('tools/build-catalog.mjs')
