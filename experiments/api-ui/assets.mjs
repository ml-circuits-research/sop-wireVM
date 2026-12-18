// Portable runtime only. The compiler, readers for offline probes, provider
// clients for the server and data generation scripts never enter the site.
import {dirname,join,resolve} from 'node:path'
import {readFileSync,mkdirSync,writeFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {apiProfile} from '../compare/ui/api-settings.mjs'

export const apiFiles=[
  'api/engine.mjs','api/single.mjs','api/transport.mjs',
  'expanded/extensions.json','expanded/profile.mjs','expanded/request.mjs',
  'questions/provider.mjs','questions/state.mjs',
  'bulk/provider.mjs','bulk/native.mjs','bulk/lists.mjs','bulk/actions.mjs'
]
export function browserAssets(files){
  for(const name of apiFiles){
    const text=readFileSync(new URL('../'+name,import.meta.url),'utf8')
    if(name==='expanded/extensions.json'&&createHash('sha256').update(text).digest('hex')!==apiProfile)
      throw Error('Unexpected API profile. Recompile and verify the digest in api-settings.mjs.')
    if(/from ['"]node:/.test(text))throw Error('Nonportable API module '+name)
    files.set('model-comparison/experiments/'+name,text)
  }
}

// Used by the two offline release packagers before their own version stamping.
if(process.argv[1]&&resolve(process.argv[1])===import.meta.filename){
  if(!process.argv[2])throw Error('Specify a model-comparison directory')
  const files=new Map()
  browserAssets(files)
  for(const [name,body] of files){
    const file=join(process.argv[2],name.slice('model-comparison/'.length))
    mkdirSync(dirname(file),{recursive:true})
    writeFileSync(file,body)
  }
}
