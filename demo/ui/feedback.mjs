// Feedback stays on its own turn. It is included in a transcript, never sent to a model.
export function addFeedback(block,turn){
  const rating=document.createElement('div')
  rating.className='rating'
  rating.setAttribute('role','group')
  rating.setAttribute('aria-label','Rate this reply')
  const comment=document.createElement('div')
  comment.className='feedback'
  comment.hidden=true
  const input=document.createElement('textarea')
  input.rows=2
  input.placeholder='What should have happened?'
  input.setAttribute('aria-label','Why did you dislike this reply?')
  const hint=document.createElement('small')
  hint.textContent='Optional · included in Save chat'
  input.oninput=()=>{
    turn.feedback=input.value.trim()
    hint.textContent=turn.feedback?'Saved in this chat · included in Save chat':'Optional · included in Save chat'
  }
  comment.append(input,hint)
  for(const name of ['Like','Dislike']){
    const b=document.createElement('button')
    b.type='button'
    b.title=name
    b.setAttribute('aria-label',name)
    b.setAttribute('aria-pressed','false')
    b.innerHTML='<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="M3 10h4v11H3zM7 11c3-3 5-6 5-9 2.7 0 4.2 1.7 3.4 5l-.6 2h4.3c1.8 0 2.7 1.4 2.3 3l-1.8 7c-.3 1.2-1.1 2-2.6 2h-6l-4-1"/></svg>'
    b.onclick=()=>{
      turn.rating=turn.rating===name?null:name
      for(const btn of rating.children)btn.setAttribute('aria-pressed',String(btn.title===turn.rating))
      comment.hidden=turn.rating!=='Dislike'
      if(!comment.hidden){
        input.focus()
        comment.scrollIntoView({block:'nearest'})
      }else{
        turn.feedback=''
        input.value=''
        hint.textContent='Optional · included in Save chat'
      }
    }
    rating.append(b)
  }
  block.append(rating,comment)
}
