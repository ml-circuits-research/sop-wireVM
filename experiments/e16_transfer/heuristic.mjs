// Historical score functions, restricted to the E16 comparison harness.
import {candidateSearch} from '../../browser/search.mjs'
import {evidence} from '../../browser/associations.mjs'
import {dot} from '../../browser/network.mjs'
import {repeatedAnswer} from '../../browser/repetition.mjs'
const cosine=(a,b)=>dot(a,b)/Math.max(1e-8,Math.sqrt(dot(a,a)*dot(b,b)))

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

export function searchVSS({width=4,validate,diagnostics=false,graph=null,lexical=0,relevance=null,weight=4,learnedOnly=false}={}) {
  if(learnedOnly&&!relevance)throw Error('Learned-only search requires a relevance model')
  return candidateSearch({width,validate,diagnostics,relevance,needsControl:true,
    score(path,result,previous,compare,actual,neutral,turns){
        const {reply}=result
        const meta=rank(path,result,actual,neutral,previous)
        if(graph){
          const {overlap,related}=evidence(graph,turns,reply.sentences)
          Object.assign(meta,{overlap,related,base:meta.score})
          meta.score+=lexical*(.35*overlap+.6*related)
        }
        if(compare){
          meta.relevance=compare(result.rows)
          meta.score=learnedOnly?meta.relevance:meta.score+weight*meta.relevance
        }
        return meta
    }
  })
}
