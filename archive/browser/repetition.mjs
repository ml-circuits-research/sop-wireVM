// Compare completed circuits by their realization. Case and punctuation do not distinguish repeats.
export const signature=text=>(text.toLowerCase().match(/[\p{L}\p{N}]+/gu)??[]).join(' ')

export function loopInside(text) {
  const words=signature(text).split(' ')
  // Three consecutive copies of a phrase are a strong sign of runaway generation.
  for(let n=2;n*3<=words.length;n++)
    for(let j=0;j+3*n<=words.length;j++){
      let k=0
      while(k<2*n&&words[j+k]===words[j+k+n])k++
      if(k===2*n)return true
    }
  return false
}

export function repeatedAnswer(current,last) {
  if(!last)return false
  const old=new Set(last.map(signature))
  return current.some(text=>{
    const key=signature(text)
    return key.split(' ').length>=3&&old.has(key)
  })
}

// A one-token value copied into consecutive responses on different input may lock up direct generation.
export function repeatedCopy(reply,previous,key){
  if(!previous||previous.key===key||!reply.copiedFirst)return false
  const word=signature(reply.sentences[0])
  return !!word&&!word.includes(' ')&&signature(previous.sentences[0])===word
}
