// Bounded search over wireVSS factors. The selector alone determines the winning score.
import {signature,repeatedAnswer} from './repetition.mjs'

function route(branch=-1) {
  let index=0
  const forks=[]
  return {
    forks,firstMargin:0,cost:0,count:0,copy:false,
    choose(options,position,complete) {
      options.sort((a,b)=>b.score-a.score)
      const [first,second]=options
      const current=index++
      if(!second){if(first.choice[0]==="copy")this.copy=true;return first}
      const margin=(first.score-second.score)/Math.sqrt(384)
      const selected=current===branch?second:first
      if(current===0)this.firstMargin=selected===first?margin:-margin
      // A two-way local cost, not a probability over the vocabulary.
      this.cost+=Math.log1p(Math.exp(-margin))+(current===branch?margin:0)
      this.count++
      if(selected.choice[0]==='copy')this.copy=true
      if(branch<0&&!complete&&position<3&&
         ['type','str','key','atom'].includes(first.choice[0])&&second.choice[0]===first.choice[0]) {
        forks.push({index:current,margin,kind:first.choice[0]})
      }
      return selected
    }
  }
}

export function searchVSS({width=4,validate,diagnostics=false,selector}={}){
  if(!selector?.bind)throw Error('searchVSS needs the trained selector')
  return candidateSearch({width,validate,diagnostics,relevance:selector,needsControl:false,
    score(path,result,previous,compare){
      const {reply,rows}=result
      const reused=repeatedAnswer(reply.sentences,previous?.sentences)
      const margin=path.firstMargin
      const score=compare(rows,margin,reused,reply.status==='complete')
      return {score,margin,reused}
    }
  })
}

// The E16 comparison harness uses the same enumeration with its archived scorer.
export function candidateSearch({width,validate,diagnostics,relevance,needsControl,score}) {
  if(!Number.isInteger(width)||width<1||width>8)throw Error('Search width must be between 1 and 8')
  return {
    relevance,needsControl,
    async run(actual,neutral,previous,generate,turns,compare) {
      const tried=[],seen=new Set(),root=route()
      async function attempt(path,fork) {
        const result=await generate(path)
        const {reply}=result
        const key=signature(reply.text)
        if(!key||seen.has(key))return
        if(validate&&!reply.output.every((s,i)=>validate(reply.sentences[i],s).valid))return
        seen.add(key)
        const meta={text:reply.text,status:reply.status,fork,...score(path,result,previous,compare,actual,neutral,turns)}
        if(!Number.isFinite(meta.score))throw Error('Non-finite candidate score')
        tried.push({result,meta})
      }
      let failure
      try {await attempt(root,null)} catch(error) {failure=error}
      // Preserve literal transfer, for which the auxiliary alignment loss has no target.
      if(!root.copy||!tried.length) {
        const forks=root.forks.sort((a,b)=>a.margin-b.margin)
        for(const fork of forks.slice(0,width-1)) {
          try {await attempt(route(fork.index),fork)}
          catch(error){failure=error}
        }
      }
      if(!tried.length)throw failure??Error('No valid reply')
      const winner=tried.reduce((a,b)=>a.meta.score>=b.meta.score?a:b)
      if(diagnostics)winner.result.reply.search={selected:tried.indexOf(winner),options:tried.map(x=>x.meta)}
      return winner.result
    }
  }
}
