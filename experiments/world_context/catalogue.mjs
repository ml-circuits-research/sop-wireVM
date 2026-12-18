// Validate both surfaces against the same catalogue entry at the appropriate clocks.
// A changed factual answer, an arbitrary paraphrase or changed SVG cannot pass.
import {get} from '../../browser/editor-wires.mjs'

export function delivered(runtime,a,b,plain,state){
  if(a.svg!==b.svg)return false
  if(a.response===b.response)return true
  const last=a.translated.at(-1)
  if(last?.type!=='tool.dialog-reply'||last.args.source!=='user')return false
  const group=get(runtime.lib.mem.get(last.args.choice),'group')
  const rows=runtime.host.replies[group]
  return Boolean(rows?.length)&&[a,b].every((r,i)=>{
    const row=rows[Math.floor((i?state:plain).index/2)%rows.length]
    return row.text===r.response&&row.syntax.replace(/ +(?=@[a-zA-Z0-9_.-]+ syntax\.)/g,'\n')===r.reply
  })
}
