// Shared by the comparison and studio. Only the selected API worker receives a key.
// Exact bytes of experiments/expanded/extensions.json, including the final newline.
export const apiProfile='68ebcafe4758886d27ff0a168041813452be6f99806d0853cdd62e3dfe5eccd7'
export const apiMenu='95 tools · '+apiProfile.slice(0,12)
const storageKey='circuit-chat.api.v1'
const names={openai:'OpenAI',anthropic:'Anthropic'}
const presets={
  openai:{'gpt-6.1-terra':'Terra','gpt-6.2-sol':'Sol','gpt-6-luna':'Luna'},
  anthropic:{'claude-opus-5-5':'Opus','claude-sonnet-5-5':'Sonnet','claude-haiku-5-5':'Haiku'}
}
const validModel=(model,key)=>typeof model==='string'&&/^[A-Za-z0-9][A-Za-z0-9_:./-]{0,159}$/.test(model)&&
  !/^sk-/i.test(model)&&!model.includes(key)

export function apiSettings(){
  try{
    const {provider,model,key}=JSON.parse(localStorage.getItem(storageKey))
    if(Object.hasOwn(names,provider)&&typeof key==='string'&&key&&!/\s/.test(key)&&validModel(model,key))
      return {provider,model,key}
  }catch{}
  return null
}
export function watchApi(change){
  addEventListener('storage',e=>{if(e.key===storageKey||e.key===null)change()})
}
export function label(config){
  return config?names[config.provider]+' · '+config.model+' · one SOP wire per step':'Set up a provider in API settings'
}
export function notice(config){
  if(!config)return 'LLM via API needs a key and a model. Open API settings to continue.'
  return 'External · '+names[config.provider]+' ('+config.model+') receives your request, current world and tool results'+
    '. Saved facts are included. Earlier chat text is excluded. API charges may apply.'
}
export function configureApi(onSave){
  const saved=apiSettings()
  const dialog=document.createElement('dialog')
  dialog.id='api-dialog'
  dialog.setAttribute('aria-labelledby','api-title')
  dialog.innerHTML=`
    <div class="api-title"><h2 id="api-title">API settings</h2><button id="api-close" type="button" aria-label="Close API settings">×</button></div>
    <p class="api-warning">External service · Your browser sends the request, current diagram, conversation facts and tool results directly to the provider. Each turn may require multiple paid requests.</p>
    <label for="api-provider">Provider</label>
    <select id="api-provider"><option value="openai">OpenAI</option><option value="anthropic">Anthropic</option></select>
    <label for="api-preset">Model</label>
    <select id="api-preset" aria-describedby="api-model-note"></select>
    <div id="api-custom" hidden>
    <label for="api-model">Custom model ID</label>
    <input id="api-model" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="Enter a model ID available to your account">
    </div>
    <small id="api-model-note"></small>
    <label for="api-key">API key</label>
    <input type="password" id="api-key" autocomplete="off" autocapitalize="off" spellcheck="false">
    <small>Stored in plain text in this browser’s local storage. Other scripts on this site can read it. Use a restricted key on a private device. Saving a new provider replaces the old key.</small>
    <p>The provider returns one SOP wire or STOP at each step. Earlier messages stay out of the prompt. Saved facts remain part of the world.</p>
    <p id="api-error" role="alert"></p>
    <div class="api-actions"><button type="button" id="api-clear">Clear saved key</button><button type="button" id="api-save">Save API settings</button></div>`
  document.body.append(dialog)
  const field=id=>dialog.querySelector('#api-'+id)
  const provider=field('provider'),model=field('model'),key=field('key')
  const error=message=>{field('error').textContent=message}
  const previous=()=>provider.value===saved?.provider?saved:null
  const preset=field('preset')
  const choose=()=>{
    field('custom').hidden=preset.value!=='custom'
    error('')
  }
  preset.onchange=choose
  function select(){
    key.value=''
    key.placeholder=previous()?'Saved · leave blank to keep this key':'Paste your provider key'
    const choices=presets[provider.value],id=previous()?.model
    preset.replaceChildren(new Option('Choose a model',''),
      ...Object.entries(choices).map(([value,name])=>new Option(name+' · '+value,value)),
      new Option('Other model…','custom'))
    preset.value=id?(Object.hasOwn(choices,id)?id:'custom'):''
    model.value=preset.value==='custom'?id:''
    choose()
    field('model-note').textContent=provider.value==='openai'?'Use a Chat Completions model with text output.':'Use a Messages model with text output.'
    error('')
  }
  if(saved)provider.value=saved.provider
  select()
  provider.onchange=select
  // The native close event is queued. A synchronous reopen must not see stale IDs.
  const dispose=()=>{key.value='';dialog.remove()}
  const dismiss=()=>{dialog.close();dispose()}
  field('clear').disabled=!saved
  field('clear').onclick=()=>{
    try{localStorage.removeItem(storageKey)}
    catch{return error('Storage is unavailable. Clear this site’s data in your browser.')}
    dismiss()
    onSave(null)
  }
  field('save').onclick=()=>{
    const current=apiSettings()
    if(!key.value.trim()&&previous()&&JSON.stringify(current)!==JSON.stringify(saved))
      return error('The saved settings changed. Reopen this dialog or enter a new key.')
    const secret=key.value.trim()||previous()?.key
    if(!secret||/\s/.test(secret))return error('Enter your key for the selected provider.')
    if(!preset.value)return error('Choose a model for the selected provider.')
    const selected=preset.value==='custom'?model.value.trim():preset.value
    if(!validModel(selected,secret))return error('Enter a model ID, with the API key in its own field.')
    const value={provider:provider.value,model:selected,key:secret}
    try{localStorage.setItem(storageKey,JSON.stringify(value))}
    catch{return error('Allow local storage in this browser to save your API settings.')}
    dismiss()
    onSave(value)
  }
  field('close').onclick=dismiss
  dialog.onclose=dispose
  dialog.showModal()
}
