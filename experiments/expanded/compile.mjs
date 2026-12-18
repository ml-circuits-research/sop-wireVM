import {readFileSync,writeFileSync} from 'node:fs'
import {catalog} from '../editor/current-catalog.mjs'
import {combined} from '../schema_tools/combined.mjs'
import {library} from '../schema_tools/library.mjs'
import {compileExtension} from './load.mjs'
const runtime=combined(catalog,{library:await library()})
try{
  const data=['bulk','questions'].map(name=>compileExtension(runtime,name))
  const text=JSON.stringify(data)+'\n'
  const file=new URL('./extensions.json',import.meta.url)
  if(process.argv.includes('--check')){
    if(readFileSync(file,'utf8')!==text)throw Error('Recompile extension schemas')
  }else writeFileSync(file,text)
  console.log(data.map(r=>[r.name,r.ops.length,r.sha256]))
}finally{await runtime.lib.close?.()}
