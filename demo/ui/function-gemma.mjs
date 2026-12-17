// One model per browser worker. The language model only receives public text.
// The only accepted output consists of SOP calls validated by the shared board.
export async function loadGemma({info,load,stage,unpack}){
  const {languageTokens,programTokens}=info.limits
  const {Wllama}=await import('./build/gemma/wllama.mjs?v=4.1.0')
  const wasm=await load('gemma/wllama.wasm')
  const url=URL.createObjectURL(new Blob([wasm],{type:'application/wasm'}))
  const llm=new Wllama({default:url},{suppressNativeLog:true})
  llm.setCompat(null) // No remote CDN fallback.
  try{
    const chunks=[]
    for(let i=0;i<info.parts.length;i++){
      stage('Loading toolLLM '+(i+1)+' of '+info.parts.length)
      const file=await load('gemma/'+info.parts[i].name)
      const parts=await unpack(file)
      chunks.push(parts.get('modified.gguf.part'))
    }
    stage('Preparing FunctionGemma')
    const gguf=new Blob(chunks)
    if(gguf.size!==info.bytes)throw Error('Incomplete GGUF model.')
    chunks.length=0
    // The SHA-256 of each zip is checked by load(). Verify the joined GGUF also.
    const hash=await crypto.subtle.digest('SHA-256',await gguf.arrayBuffer())
    const hex=Array.from(new Uint8Array(hash),b=>b.toString(16).padStart(2,'0')).join('')
    if(hex!==info.sha256)throw Error('GGUF model checksum mismatch.')
    await llm.loadModel([gguf],{n_ctx:languageTokens,n_threads:1,n_gpu_layers:0,n_batch:256})
  }finally{URL.revokeObjectURL(url)}
  return {
    close:()=>llm.exit(),
    tokenize:text=>llm.tokenize(text,{addSpecial:true,parseSpecial:true}),
    async generate(request){
      const tokens=await llm.tokenize(request,{addSpecial:true,parseSpecial:true})
      if(tokens.length>languageTokens-programTokens)throw Error('This board and request exceed the model context.')
      const result=await llm.createCompletion({prompt:request,temperature:0,seed:731,stream:false,
        max_tokens:programTokens,stop:['<end_of_turn>']})
      const choice=result.choices[0]
      if(!choice||choice.finish_reason!=='stop')throw Error('Incomplete tool program.')
      return choice.text.trim()
    }
  }
}
