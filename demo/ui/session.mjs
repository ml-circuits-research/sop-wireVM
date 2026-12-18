import manifest from './build/manifest.mjs?v=state1'

const url=name=>new URL('./build/'+name,import.meta.url)
async function load(name) {
  const spec=manifest.files[name],file=url(name)
  file.searchParams.set('v',spec.sha256.slice(0,12))
  const response=await fetch(file)
  if(!response.ok)throw Error('Could not load '+name+' ('+response.status+')')
  const bytes=await response.arrayBuffer()
  const hash=await crypto.subtle.digest('SHA-256',bytes)
  const hex=Array.from(new Uint8Array(hash),b=>b.toString(16).padStart(2,'0')).join('')
  if(hex!==spec.sha256)throw Error('Incomplete or outdated '+name+'. Reload the page.')
  return bytes
}
export async function createSession(reader,spelling,stage=()=>{},mode='toolVSS',api) {
  const language=mode==='toolLLM',external=mode==='apiLLM'
  if(!['toolVSS','wireVSS','toolLLM'].includes(mode)&&!(external&&manifest.active))throw Error('Select a response mode.')
  if(!['rvss','brainvss'].includes(reader))throw Error('Select a syntax reader.')
  if(!globalThis.crypto?.subtle)throw Error('Open the demo on localhost or HTTPS to run the local model.')
  stage('Loading '+(reader==='rvss'?'rVSS':'brainVSS')+' and '+mode)
  const [nlu,readerBytes]=await Promise.all([
    import('./build/nlu/soplang-nlu.mjs?v=state1'),load('nlu/'+reader+'.zip')
  ])
  stage('Preparing local models')
  const engine=await nlu.createReader({strategy:nlu[reader],readings:1,
    ...(reader==='rvss'?{modelUrl:readerBytes}:{modelURL:readerBytes})})
  const seed=[['Client','blue'],['API','teal'],['Cache','orange']]
  let chat,gemma
  if(manifest.active){
    const active=external?{name:mode}:manifest.active[mode]
    if(!active)throw Error('This model is not in this release.')
    const {createStudio}=await import('./model-comparison/studio.mjs')
    chat=await createStudio({active,stage,parse:nlu.parseCircuit,seed,api})
  }else{
    const [model,wasm,editor,catalog]=await Promise.all([
      language?null:load('wire/'+mode+'.zip'),language?null:load('wire/kernels.wasm'),
      import('./build/wire/editor.mjs?v=state1'),load('wire/catalog.zip')
    ])
    if(language){
      const [{loadGemma},{unpack}]=await Promise.all([import('./function-gemma.mjs?v=state1'),import('./build/wire/editor-network.mjs?v=state1')])
      gemma=await loadGemma({info:manifest.gemma,load,stage,unpack})
    }
    chat=await editor.createEditor({mode,model,catalog,wasm,generate:gemma?.generate,parse:nlu.parseCircuit,seed})
  }
  let spell
  if(spelling==='symbolic') {
    const {createSpellChecker}=await import('./build/spell/symbolic-spell.mjs')
    spell=await createSpellChecker({assets:url('spell/spell-assets.zip'),strategy:'hybrid'})
  }
  return {
    reset:chat.reset,saveWorld:chat.saveWorld,loadWorld:chat.loadWorld,
    snapshot:chat.snapshot,undo:chat.undo,redo:chat.redo,
    close:async()=>{await chat.close?.();await gemma?.close();await engine.close()},
    async respond(message,command) {
      const start=performance.now()
      if(!message.trim()||(!command&&message.length>420))throw Error('Use a short English message of up to 420 characters.')
      const gesture=command?.via?command:null
      const assess=gesture?chat.evaluateGesture(gesture):null
      if(gesture?.via==='translated')command=undefined
      const direct=!!command
      if(!external&&!gesture&&!command)command=chat.shortcut(message)
      if(spell&&!command)stage('Checking spelling with Hybrid')
      const correction=spell&&!command?await spell.check(message):null
      const clean=correction?correction.cleanText:message
      const input=[]
      let problem
      if(!direct)stage(language?'Checking input values':'Reading syntax')
      if(!direct){
        const sentence=clean.trim()
        try{
          if(sentence.length>420)throw Error('The translated request exceeds 420 characters.')
          const result=await engine.propose(sentence)
          if(!result.candidates.length)throw Error(result.error||'No valid reading. Try a shorter message.')
          input.push(result.candidates[0].sop)
        }catch(error){
          if(!gesture)throw error
          problem=error.message
        }
      }
      const read=performance.now()
      stage(command?'Running direct tool':external?'Calling external API':language?'FunctionGemma is writing calls':'Choosing tools')
      const result=problem?{status:'refused',text:'No change. '+problem,trace:[],board:chat.snapshot(),output:[],wires:0}:await chat.respond(input,clean,command)
      const end=performance.now()
      const valid=result.output.map((s,i)=>nlu.validateSyntax(result.sentences[i],s).valid)
      return {...result,input,clean,command,comparison:assess?.(result),spellChecked:!!correction,mode,reader,spelling,valid,readingMs:Math.round(read-start),generationMs:Math.round(end-read)}
    }
  }
}
