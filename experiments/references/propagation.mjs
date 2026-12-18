// Same tied role maps as the training path. Gather only from the last completed
// pass and start every pass from the unmodified, currently visible prefix.
export function messages(input,rolesByCode,weights,passes){
  if(passes!==1&&passes!==2)throw Error('Expected one or two graph passes')
  let prev
  for(let pass=0;pass<passes;pass++){
    const delta=new Map()
    function send(i,j,k){
      const src=input[j]?.x
      if(!src)throw Error('Reference outside visible prefix')
      if(!delta.has(i))delta.set(i,new Float32Array(src.length))
      const dst=delta.get(i),m=weights(k),prior=prev?.get(j)
      if(prior){
        for(let l=0;l<dst.length;l++)dst[l]+=Math.fround(src[l]+prior[l])*m[l]
      }else{
        for(let l=0;l<dst.length;l++)dst[l]+=src[l]*m[l]
      }
    }
    for(const [i,v] of input.entries()){
      for(const [j,role] of v.edges){
        const k=2*(rolesByCode.get(role)??0)
        send(i,j,k)
        send(j,i,k+1)
      }
    }
    prev=delta
  }
  return prev
}
