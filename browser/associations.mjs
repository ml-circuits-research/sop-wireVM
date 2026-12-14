// Sparse cross-turn lexical evidence. Neither prompts nor complete answers are in the table.
export async function readAssociations(bytes) {
  const raw=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))
  return new Map(Object.entries(await new Response(raw).json()).map(([key,[df,links]])=>[key,[df,new Map(Object.entries(links))]]))
}

const tokens=values=>new Set(values.flatMap(v=>v.toLowerCase().match(/[a-z0-9]+/g)??[]))

export function evidence(graph,turns,response) {
  const reply=tokens(response)
  let overlap=0,related=0
  for(let i=0;i<turns.length;i++){
    const context=tokens(turns[i])
    const weight=.3**i
    let direct=0
    const scores=[]
    for(const w of context){
      const [idf,edges]=graph.get(w)??[80,null]
      if(reply.has(w))direct=Math.max(direct,Math.max(0,Math.min(1,(idf-25)/40)))
      if(!edges)continue
      let best=0
      for(const v of reply)if(w!==v)best=Math.max(best,edges.get(v)??0)
      scores.push(best/24)
    }
    scores.sort((a,b)=>b-a)
    overlap+=weight*direct
    related+=weight*((scores[0]??0)+.5*(scores[1]??0)+.25*(scores[2]??0))
  }
  return {overlap,related}
}
