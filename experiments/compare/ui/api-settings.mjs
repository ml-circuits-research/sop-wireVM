// Shared by the comparison and studio. Only the selected API worker receives a key.
const storageKey='circuit-chat.api.v1'
const names={openai:'OpenAI',anthropic:'Anthropic'}
const validModel=(model,key)=>typeof model==='string'&&/^[A-Za-z0-9][A-Za-z0-9_:./-]{0,159}$/.test(model)&&
  !/^sk-/i.test(model)&&!model.includes(key)

export function apiSettings(){
  try{
    const {provider,model,key,history}=JSON.parse(localStorage.getItem(storageKey))
    if(Object.hasOwn(names,provider)&&typeof key==='string'&&key&&!/\s/.test(key)&&validModel(model,key))
      return {provider,model,key,history:history===true}
  }catch{}
  return null
}
export function watchApi(change){
  addEventListener('storage',e=>{if(e.key===storageKey||e.key===null)change()})
}
export function label(config){
  return config?names[config.provider]+' · '+config.model+' · '+(config.history?'with history':'current turn only'):'Set up a provider in API settings'
}
export function notice(config){
  if(!config)return 'LLM via API needs a key and a model. Open API settings to continue.'
  return 'External · '+names[config.provider]+' ('+config.model+') receives your request, current world and tool results'+
    (config.history?', including earlier messages.':'. Saved facts are included. Earlier chat text is excluded.')+' API charges may apply.'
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
    <label for="api-model">Model ID</label>
    <input id="api-model" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="Enter a model ID available to your account">
    <small id="api-model-note"></small>
    <label for="api-key">API key</label>
    <input type="password" id="api-key" autocomplete="off" autocapitalize="off" spellcheck="false">
    <small>Stored in plain text in this browser’s local storage. Other scripts on this site can read it. Use a restricted key on a private device. Saving a new provider replaces the old key.</small>
    <label class="api-check"><input type="checkbox" id="api-history">Also send previous messages and replies from this chat</label>
    <p id="api-error" role="alert"></p>
    <div class="api-actions"><button type="button" id="api-clear">Clear saved key</button><button type="button" id="api-save">Save API settings</button></div>`
  document.body.append(dialog)
  const field=id=>dialog.querySelector('#api-'+id)
  const provider=field('provider'),model=field('model'),key=field('key'),history=field('history')
  const error=message=>{field('error').textContent=message}
  const previous=()=>provider.value===saved?.provider?saved:null
  function select(){
    key.value=''
    key.placeholder=previous()?'Saved · leave blank to keep this key':'Paste your provider key'
    model.value=previous()?.model??''
    history.checked=previous()?.history??false
    field('model-note').textContent=provider.value==='openai'?'Use a Chat Completions model that supports tools.':'Use a Messages model that supports tools.'
    error('')
  }
  if(saved)provider.value=saved.provider
  select()
  provider.onchange=select
  field('clear').disabled=!saved
  field('clear').onclick=()=>{
    try{localStorage.removeItem(storageKey)}
    catch{return error('Storage is unavailable. Clear this site’s data in your browser.')}
    dialog.close()
    onSave(null)
  }
  field('save').onclick=()=>{
    const current=apiSettings()
    if(!key.value.trim()&&previous()&&JSON.stringify(current)!==JSON.stringify(saved))
      return error('The saved settings changed. Reopen this dialog or enter a new key.')
    const secret=key.value.trim()||previous()?.key
    if(!secret||/\s/.test(secret))return error('Enter your key for the selected provider.')
    if(!validModel(model.value.trim(),secret))return error('Enter a model ID, with the API key in its own field.')
    const value={provider:provider.value,model:model.value.trim(),history:history.checked,key:secret}
    try{localStorage.setItem(storageKey,JSON.stringify(value))}
    catch{return error('Allow local storage in this browser to save your API settings.')}
    dialog.close()
    onSave(value)
  }
  field('close').onclick=()=>dialog.close()
  dialog.onclose=()=>{key.value='';dialog.remove()}
  dialog.showModal()
}
