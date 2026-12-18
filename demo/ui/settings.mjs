import {readChatPreferences, saveChatPreferences} from './chat-preferences.mjs?v=studio4';

import manifest from './build/manifest.mjs?v=studio4'
const mode = document.getElementById('mode');
const reader = document.getElementById('reader');
const spelling = document.getElementById('spell');
const status = document.getElementById('settings-status');
const preferences = readChatPreferences();
reader.value = preferences.reader;
if(manifest.active&&!manifest.active.toolLLM){
  const option=mode.querySelector('[value="toolLLM"]')
  option.disabled=true
  option.hidden=true
  document.getElementById('language-mention').hidden=true
  if(preferences.mode==='toolLLM')preferences.mode='toolVSS'
}
const apiOption=mode.querySelector('[value="apiLLM"]')
const apiSection=document.getElementById('api-section')
let showApi=()=>{}
if(manifest.active){
  const {configureApi,apiSettings,notice,label,watchApi}=await import('./model-comparison/api-settings.mjs')
  apiOption.hidden=false
  apiSection.hidden=false
  const start=document.getElementById('use-api')
  start.onclick=()=>{
    if(!apiSettings()){showApi();return}
    mode.value='apiLLM'
    if(save())location.assign('./')
  }
  showApi=()=>{
    const config=apiSettings()
    document.getElementById('api-config').textContent=config?label(config):'No key saved'
    const enabled=mode.value==='apiLLM'
    start.hidden=!config
    start.textContent=config?'Start API chat with '+config.model:''
    document.getElementById('api-in-use').textContent=enabled
      ?config?'Selected for new chats.':'Save a key to start an API chat.'
      :'New chats use '+mode.value+'. The API is off.'
    document.getElementById('api-description').textContent=notice(config)
  }
  document.getElementById('api-settings').onclick=()=>configureApi(config=>{
    showApi()
    status.textContent=config?'API settings saved for this browser.':'API key cleared from this browser.'
  })
  watchApi(showApi)
  showApi()
}else{
  apiOption.disabled=true
  if(preferences.mode==='apiLLM')preferences.mode='toolVSS'
}
mode.value = preferences.mode;
spelling.value = preferences.spelling;
for(const name of ['toolVSS','wireVSS']){
  document.getElementById(name+'-size').textContent=((manifest.active?.[name]??manifest.files['wire/'+name+'.zip']).bytes/1e6).toFixed(2)+' MB'
}
function describe(){
  showApi()
  apiSection.classList.toggle('selected',mode.value==='apiLLM')
  document.getElementById('language-note').hidden=mode.value!=='toolLLM'
  if(!manifest.gemma)return
  document.getElementById('model-size').textContent=Math.ceil(manifest.gemma.parts.reduce((n,p)=>n+p.bytes,0)/1e6)+' MB'
}
describe()
function save() {
  describe()
  const saved=saveChatPreferences({mode:mode.value,reader:reader.value,spelling:spelling.value})
  status.textContent=saved?'Saved for new chats in this browser.':'This browser could not save your settings.'
  return saved
}
mode.addEventListener('change', save);
reader.addEventListener('change', save);
spelling.addEventListener('change', save);
