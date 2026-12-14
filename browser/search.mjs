// Optional bounded search over wireVSS factors. Requires E13-style alignment training.
import {evidence} from './associations.mjs'
import {dot} from './network.mjs'
import {signature,repeatedAnswer} from './repetition.mjs'
const cosine=(a,b)=>dot(a,b)/Math.max(1e-8,Math.sqrt(dot(a,a)*dot(b,b)))

function route(branch=-1) {
  let index=0
  const forks=[]
  return {
    forks,cost:0,count:0,copy:false,
    choose(options,position,complete) {
      options.sort((a,b)=>b.score-a.score)
      const [first,second]=options
      const current=index++
      if(!second){if(first.choice[0]==="copy")this.copy=true;return first}
      const margin=(first.score-second.score)/Math.sqrt(384)
      const selected=current===branch?second:first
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

export function rank(path,result,actual,neutral,last) {
  const {reply,rows}=result
  const bundle=new Float32Array(actual.length)
  for(const {point} of rows)for(let i=0;i<bundle.length;i++)bundle[i]+=point[2048+i]
  const alignment=cosine(actual,bundle)
  const gain=alignment-cosine(neutral,bundle)
  const reused=!!last&&repeatedAnswer(reply.sentences,last.sentences)
  const cost=path.cost/Math.sqrt(Math.max(1,path.count))
  const score=4*alignment+2*gain-cost-Number(reused)*1.2-Number(reply.status!=='complete')-reply.drift
  return {score,cost,alignment,gain,reused}
}

export function searchVSS({width=4,validate,diagnostics=false,graph=null,lexical=0,relevance=null,weight=4}={}) {
  if(!Number.isInteger(width)||width<1||width>8)throw Error('Search width must be between 1 and 8')
  return {
    relevance,
    async run(actual,neutral,previous,generate,turns,compare) {
      const tried=[],seen=new Set(),root=route()
      async function attempt(path,fork) {
        const result=await generate(path)
        const {reply}=result
        const key=signature(reply.text)
        if(!key||seen.has(key))return
        if(validate&&!reply.output.every((s,i)=>validate(reply.sentences[i],s).valid))return
        seen.add(key)
        const meta={text:reply.text,status:reply.status,fork,...rank(path,result,actual,neutral,previous)}
        if(graph){
          const {overlap,related}=evidence(graph,turns,reply.sentences)
          Object.assign(meta,{overlap,related,base:meta.score})
          meta.score+=lexical*(.35*overlap+.6*related)
        }
        if(compare){
          meta.relevance=compare(result.rows)
          meta.score+=weight*meta.relevance
        }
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
