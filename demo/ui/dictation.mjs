// A listening session can span several browser recognition runs. Only final results can send.
export function attachDictation({button,input,note,onChange,onSend,onDraft,recognizer=globalThis.SpeechRecognition??globalThis.webkitSpeechRecognition}){
  let session
  const privacy='Your browser may send speech to its recognition provider.'
  const listening='Listening in English. Say “send” to submit and keep talking. Tap the mic to stop or Esc to cancel.'
  function label(text){
    button.title=text
    button.setAttribute('aria-label',text)
  }
  const supported=!!recognizer&&globalThis.isSecureContext!==false
  const idle=supported?'Dictate in English':'Speech recognition is unavailable. Use your keyboard or a supported browser over HTTPS.'
  label(idle)
  note.textContent=supported?privacy:idle
  button.setAttribute('aria-pressed','false')
  function update(){
    button.setAttribute('aria-pressed',String(!!session))
    label(session?'Stop dictation':idle)
    input.readOnly=!!session
    onChange()
  }
  function end(current,reason,cancel=false){
    if(current!==session)return
    clearTimeout(current.timer)
    session=null
    if(cancel)input.value=current.original
    else if(input.value!==current.original)onDraft?.(current.keptText)
    update()
    const caret=cancel?current.originalStart:current.caret
    input.setSelectionRange(caret,cancel?current.originalEnd:caret)
    note.textContent=reason||privacy
    if(document.activeElement===button||document.activeElement===input)input.focus()
  }
  function abort(){
    if(!session)return
    const current=session
    end(current,'Dictation cancelled.',true)
    try{current.engine?.abort()}catch{}
  }
  function commit(current){
    current.saved=input.value
    current.start=current.end=current.caret
  }
  function write(current,speech){
    const prefix=current.saved.slice(0,current.start),suffix=current.saved.slice(current.end)
    const insert=(prefix&&/\S$/.test(prefix)&&!/^[,.?!]/.test(speech)?' ':'')+speech+
      (suffix&&/^[^\s,.?!]/.test(suffix)?' ':'')
    if(input.maxLength>0&&prefix.length+insert.length+suffix.length>input.maxLength){
      end(current,'That command is too long. Try a shorter one.',true)
      try{current.engine.abort()}catch{}
      return false
    }
    input.value=prefix+insert+suffix
    current.caret=prefix.length+insert.length
    input.setSelectionRange(current.caret,current.caret)
    input.scrollTop=input.scrollHeight
    return true
  }
  function listen(current){
    if(session!==current)return
    let engine
    try{engine=new recognizer()}catch{end(current,'Could not open speech recognition.');return}
    current.engine=engine
    let processed=0,finalText=''
    const active=()=>session===current&&current.engine===engine
    engine.lang='en-US'
    engine.interimResults=true
    engine.continuous=true
    engine.maxAlternatives=1
    engine.onresult=e=>{
      if(!active())return
      // The browser repeats older final segments in each event. Consume each just once.
      const results=Array.from(e.results)
      while(processed<results.length&&results[processed].isFinal){
        const part=results[processed++][0].transcript.trim()
        if(!part)continue
        const send=/(?:^|[\s,.;:!?])send[.,;:!?]*$/i.exec(part)
        const words=send?part.slice(0,send.index).trim().replace(/[,;:]+$/,''):part
        finalText=[finalText,words].filter(Boolean).join(' ')
        if(send&&!current.stopping){
          if(finalText&&!write(current,finalText))return
          const text=finalText?input.value.trim():current.saved.trim()
          finalText=''
          if(!text)continue
          input.value=''
          current.caret=0
          commit(current)
          current.original=''
          current.originalStart=current.originalEnd=0
          onSend(text,current.keptText)
          current.keptText=false
        }
      }
      const interim=results.slice(processed).map(r=>r[0].transcript.trim()).filter(Boolean)
      const speech=[finalText,...interim].filter(Boolean).join(' ')
      if(speech)write(current,speech)
      else{
        input.value=current.saved
        input.setSelectionRange(current.start,current.end)
      }
    }
    function restart(){
      if(!active())return
      current.engine=null
      if(current.stopping){end(current,input.value?'Review the text and press Send.':privacy);return}
      // Silence may close a continuous recognition stream. Carry only confirmed text across runs.
      if(finalText){
        if(!write(current,finalText))return
        commit(current)
      }else input.value=current.saved
      current.timer=setTimeout(()=>listen(current),350)
    }
    engine.onerror=e=>{
      if(!active())return
      if(e.error==='no-speech'){restart();return}
      const message=({'not-allowed':'Allow microphone access in browser settings to dictate.',
        'service-not-allowed':'Speech recognition is disabled in this browser.',
        'audio-capture':'Microphone unavailable.',
        network:'Browser speech recognition could not connect.'})[e.error]
      end(current,message||'Dictation stopped. You can type instead.',!finalText)
    }
    engine.onend=restart
    try{engine.start()}catch{end(current,'Could not start dictation. Try again.')}
  }
  button.onclick=()=>{
    if(!supported||button.disabled)return
    if(session){
      const current=session
      current.stopping=true
      if(!current.engine){end(current,privacy);return}
      note.textContent='Finishing dictation…'
      try{current.engine.stop()}catch{end(current,privacy)}
      return
    }
    const start=input.selectionStart
    session={saved:input.value,start,end:input.selectionEnd,caret:start,
      keptText:!!(input.value.slice(0,start)+input.value.slice(input.selectionEnd)).trim(),
      original:input.value,originalStart:start,originalEnd:input.selectionEnd}
    note.textContent=listening
    update()
    listen(session)
  }
  window.addEventListener('pagehide',abort)
  window.addEventListener('keydown',event=>{
    if(event.key==='Escape'&&session){event.preventDefault();abort()}
  })
  return {get listening(){return !!session},abort,lock(busy){
    button.disabled=!supported||busy&&!session
    if(busy)input.readOnly=true
  }}
}
