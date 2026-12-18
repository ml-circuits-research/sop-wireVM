// Offline intents for real executed prefixes. No recognizer and no access to test.
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs'
import {join} from 'node:path'
import {gunzipSync} from 'node:zlib'
import assert from 'node:assert/strict'
import {wires} from '../schema_tools/load.mjs'
import {get} from '../../browser/editor-wires.mjs'
import {hash} from './pair.mjs'

const root=process.env.WORKDIR,folder=join(root,'board-language')
const lines=f=>readFileSync(f,'utf8').trim().split('\n')
const pool=lines('experiments/editor/client-pools.csv').slice(1).map(s=>s.split(','))
const by=tag=>pool.filter(([key])=>key===tag).map(([,v])=>v)
const labels=by('label').filter(v=>/^[A-Za-z]+$/.test(v))
const aliases=by('shape-ref')
const shapes=wires(readFileSync('worlds/editor/catalog.sop','utf8')).filter(w=>aliases.includes(w.id)
  &&get(w,'content')===get(w,'name')&&get(w,'name')!=='rounded').map(w=>get(w,'name'))
const colours=lines('worlds/editor/palette.csv').slice(1).map(s=>s.split(','))
  .filter(([,hex,base])=>base==='1').map(([k])=>k.split('.').at(-1))
assert.ok(colours.length>=4&&shapes.length>=5)
const rows=[]
const seen=new Set()
for(const split of ['train','dev']){
  const train=split==='train'
  const keys=train?lines(join(root,'detours/sources.jsonl')).slice(0,1536):
    lines(join(root,'joint-language/input.jsonl')).slice(800)
  const families=['two-nodes','two-shapes','connect-new','link-style','paint-pair','reshape-colour',
    'swap','rename-colour','new-shaped','copy-rename','chain','layout']
  const sorted=keys.map(JSON.parse).sort((a,b)=>hash('board731'+a.key).localeCompare(hash('board731'+b.key)))
  for(const [i,src] of sorted.entries()){
    assert(src.group.every(t=>t.split===split))
    assert(!seen.has(src.key))
    seen.add(src.key)
    const path=join(root,train?'return-language':'joint-language','prefix',src.key+'.gz')
    const {before,snapshot,prior,wires:depth,key}=JSON.parse(gunzipSync(readFileSync(path)))
    assert(key===src.key&&prior>=10&&depth>100)
    const state=wires(snapshot),views=state.filter(w=>w.type==='draw.view')
    const nodes=state.filter(w=>w.type==='draw.node').map(w=>({id:w.id,label:get(w,'label')}))
    const used=new Set(nodes.map(n=>n.label.toLowerCase()))
    const edges=new Set(views.filter(w=>get(w,'from')).map(w=>get(w,'from')+' '+get(w,'to')))
    let seed=0
    const choose=a=>{
      assert(a.length)
      return a[parseInt(hash('731:'+key+':'+seed++).slice(0,8),16)%a.length]
    }
    const fresh=labels.filter(v=>!used.has(v.toLowerCase()))
    const x=choose(fresh),y=choose(fresh.filter(v=>v!==x))
    const eligible=nodes.filter(n=>/^[A-Za-z]+$/.test(n.label))
    const a=choose(eligible),b=choose(eligible.filter(n=>n!==a&&!edges.has(a.id+' '+n.id)))
    const c=choose(eligible.filter(n=>n!==a&&n!==b&&!edges.has(b.id+' '+n.id)))
    const av=views.find(w=>get(w,'object')===a.id),bv=views.find(w=>get(w,'object')===b.id)
    const colour=choose(colours.filter(v=>v!==get(av,'colour')&&v!==get(bv,'colour')))
    const shape=choose(shapes.filter(v=>v!==get(av,'shape')))
    const family=families[(i%families.length+Math.floor(i/families.length))%families.length]
    const intent={
      'two-nodes':{createNodes:[x,y]},
      'two-shapes':{createTwoOfShape:shape},
      'connect-new':{createNode:x,arrowFrom:a.label,arrowTo:x},
      'link-style':{arrowFrom:a.label,arrowTo:b.label,lineStyle:choose(['dashed','dotted'])},
      'paint-pair':{paint:[a.label,b.label],colour},
      'reshape-colour':{changeExisting:a.label,shape,colour},
      swap:{exchangePositions:[a.label,b.label]},
      'rename-colour':{rename:a.label,newName:x,colour},
      'new-shaped':{createNode:x,shape},
      'copy-rename':{duplicateNode:a.label,nameOfCopy:x},
      chain:{connectInOrderWithTwoArrows:[a.label,b.label,c.label]},
      layout:{arrangeEveryNode:choose(['hub','grid','ring','column','tree','flow'])}
    }[family]
    rows.push({key,split,family,before,prior,depth,session:src.group[0].session,source:src.group[0].source,
      board:train?src.board:JSON.parse(gunzipSync(readFileSync(path))).board,intent})
  }
}
assert.equal(rows.length,1776)
const payload=rows.map(r=>JSON.stringify(r)+'\n').join('')
mkdirSync(folder,{recursive:true})
writeFileSync(join(folder,'input.jsonl'),payload,{flag:'wx'})
console.log(rows.length,hash(payload))
