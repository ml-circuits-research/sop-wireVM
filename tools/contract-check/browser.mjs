import {network,unpack} from '/browser/editor-network.mjs'
import {wireTarget,checkAction,argumentWidth} from '/browser/policy-contract.mjs'
import {perception} from '/browser/editor-wires.mjs'
import {encodeCircuit} from '/browser/editor-encoder.mjs'
import {parseProgram} from '/browser/editor-vm.mjs'
import {Wllama} from '/demo/vendor/gemma/wllama.mjs'

const bytes=async name=>(await fetch(name)).arrayBuffer()
const send=async o=>fetch('/report',{method:'POST',body:JSON.stringify(o)})
try{
  const config=(await unpack(await bytes('/catalog.zip'))).get('catalog.json')
  const fixture=(await (await fetch('/tests/js/observations.fixture.json')).json())[0]
  const enc=encodeCircuit(config,[],perception(config,fixture.sentences,0))
  const result={width:argumentWidth(config)}
  for(const mode of ['toolVSS','wireVSS']){
    const policy=await network(await bytes('/'+mode+'.zip'),await bytes('/browser/kernels.wasm'),config)
    const call=policy.begin()(enc)
    if(call.type!=='tool.frame-set'||Object.keys(call.args).length!==4)throw Error(mode+' shape')
    result[mode]={type:call.type,slots:Object.keys(call.args),target:wireTarget(config,enc,call).length}
  }
  const metadata=await (await fetch('/language.json')).json()
  const chunks=[]
  for(const p of metadata.parts){
    const parts=await unpack(await bytes('/parts/'+p.name))
    chunks.push(parts.get('modified.gguf.part'))
  }
  const gguf=new Blob(chunks)
  const sha=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await gguf.arrayBuffer())),
    x=>x.toString(16).padStart(2,'0')).join('')
  if(sha!==metadata.sha256)throw Error('Corrupt language archive')
  const llm=new Wllama({default:location.origin+'/demo/vendor/gemma/wllama.wasm'},{suppressNativeLog:true})
  llm.setCompat(null)
  await llm.loadModel([gguf],{n_ctx:config.languageTokens,n_threads:1,n_gpu_layers:0,n_batch:256})
  const expected=metadata.example
  const generated=await llm.createCompletion({prompt:'<start_of_turn>user\nReturn the requested SOP call.\n<end_of_turn>\n<start_of_turn>model\n',
    grammar:'root ::= '+JSON.stringify(expected),max_tokens:config.programTokens,temperature:0,seed:731,stream:false})
  const text=generated.choices[0].text.trim()
  if(text!==expected)throw Error('Grammar output differs '+JSON.stringify(text.slice(0,160)))
  const [call]=parseProgram(text)
  checkAction(config,call)
  const target=wireTarget(config,enc,call)
  if(metadata.arguments[call.type].join()!==Object.keys(call.args).join())throw Error('Language contract drift')
  result.toolLLM={type:call.type,slots:Object.keys(call.args),target:target.length,constrained:true}
  await llm.exit()
  await send(result)
}catch(e){await send({error:String(e),stack:String(e.stack).slice(0,800)})}
