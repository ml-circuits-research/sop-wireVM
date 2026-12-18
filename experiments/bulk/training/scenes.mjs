// Only the simulator sees these plans and predicates. The executor receives
// a public starting world, the current reading and one proposed call at a time.
import {initial,start,add,dimensions} from '../../../browser/editor-scene.mjs'
import {handle} from '../../../browser/editor-wires.mjs'

const lit=v=>'$literal.'+handle(String(v))
const all='draw-all revision=$rev'
const kind='draw-kind kind=$draw.kind.node'
const previous='session-selection selection=$last.selection'
const reference='members=$q2.1.selection'

export function scene(host,sample){
  const {family,names,indices,colors,sizes,pattern}=sample
  const [old,other,color]=colors,[distance,x,y,width,height,p,q,r]=sizes
  let board=initial(names.map((label,i)=>[label,i%3===pattern%3?old:other]))
  const nodes=board.objects,ids=nodes.map(o=>o.id)
  const subset=nodes.filter(o=>o.colour===old).map(o=>o.id)
  const trio=indices.map(i=>nodes[i]),[a,b,c]=trio.map(o=>o.id)
  const anchor=trio[0],named=trio.map(o=>o.label),labels=sample.fresh
  const filter='draw-filter members=$d1 property=$p.colour value='+lit(old)
  const list=values=>'draw-list first='+lit(values[0])+' last='+lit(values.at(-1))
  const plan=[]
  function turn(commands,goal){
    plan.push({calls:commands.map((c,i)=>'@t'+(i+1)+' tool.'+c).join(' '),goal})
  }
  function edge(start,end){
    let id
    ;[board,id]=add(board,'edge','',{start,end,colour:other})
    return id
  }
  const recolour=group=>group.map(key=>[key,{colour:color}])
  const copy=group=>group.map(id=>({kind:'node',copy:id}))
  const arrow=(start,end)=>({kind:'edge',start,end})
  const path=keys=>keys.slice(1).map((end,i)=>arrow(keys[i],end))
  if(family==='fanout'||family==='fanin'){
    const out=family==='fanout'
    edge(a,b)
    edge(b,a)
    const group=ids.filter(k=>k!==a&&k!==b)
    turn([out?all:kind,'draw-arrows anchor=$'+a+' members=$'+(out?'d1':'bulk.1.selection')+
      ' direction=$draw.direction.'+(out?'out':'in')],{add:group.map(k=>out?arrow(a,k):arrow(k,a))})
  }else if(family==='mutual'){
    turn(['draw-pair first=$'+b+' second=$'+c,'draw-arrows anchor=$'+a+' members=$d1 direction=$draw.direction.both'],
      {add:[arrow(a,b),arrow(b,a),arrow(a,c),arrow(c,a)]})
  }else if(family==='paint'){
    turn([all,filter,'draw-many-set members=$bulk.2.selection property=$p.colour value='+lit(color)],
      {update:recolour(subset)})
  }else if(family==='incoming'||family==='successors'){
    // Keep an edge in the opposite direction as a distractor.
    const incoming=family==='incoming'
    const group=ids.filter(k=>k!==a&&k!==b)
    const targets=group.map(k=>incoming?edge(k,a):edge(a,k))
    if(incoming)edge(a,b)
    else edge(b,a)
    turn(['draw-near anchor=$'+a+' direction=$draw.direction.'+(incoming?'in kind=$draw.kind.edge':'out kind=$draw.kind.node'),
      incoming?'draw-many-delete members=$bulk.1.selection':'draw-many-scale members=$bulk.1.selection direction=$p.grow'],
      incoming?{remove:targets}:{update:group.map(k=>[k,{size:'large'}])})
  }else if(family==='groupCopy'||family==='groupExcept'){
    let group
    ;[board,group]=add(board,'group',sample.group,{members:[a,b,c]})
    const pick='draw-members group=$'+group
    if(family==='groupCopy')turn([pick,'draw-many-copy members=$bulk.1.selection'],{add:copy([a,b,c])})
    else turn([pick,'draw-except members=$bulk.1.selection target=$'+a,
      'draw-many-set members=$bulk.2.selection property=$p.colour value='+lit(color)],{update:recolour([b,c])})
  }else if(family==='exceptShift'){
    turn([all,'draw-except members=$d1 target=$'+a,
      'draw-many-shift members=$bulk.2.selection direction=$p.down distance='+lit(distance)],
      {update:ids.filter(k=>k!==a).map(k=>[k,{y:distance}])})
  }else if(family==='place'){
    turn(['draw-pair first=$'+b+' second=$'+c,
      'draw-many-place members=$d1 relation=$p.below anchor=$'+a],
      {update:[[b,{x:anchor.x,y:320}],[c,{x:anchor.x,y:640}]]})
  }else if(family==='lift'||family==='remember'){
    const pick=[list(named),'draw-named list=$bulk.1.list']
    if(family==='lift')turn([...pick,'draw-many-move members=$bulk.2.selection position=$p.up'],
      {update:[a,b,c].map(k=>[k,{y:-320}])})
    else{
      turn(pick,{selection:[a,b,c]})
      turn([previous,'draw-chain '+reference],{add:path([a,b,c])})
    }
  }else if(family==='resume'){
    turn([all,filter],{selection:subset})
    turn([previous,'draw-many-copy '+reference],{add:copy(subset)})
  }else if(family==='create'||family==='chain'){
    const commands=[list(labels),'draw-nodes list=$bulk.1.list']
    const extra=labels.map(label=>({kind:'node',label}))
    if(family==='chain'){
      commands.push('draw-chain members=$bulk.2.selection')
      extra.push(...path(labels.map((_,i)=>'obj'+(board.serial+i+1))))
    }
    turn(commands,{add:extra,revisions:commands.length-1})
  }else if(family==='bars'){
    const bars=named.map((name,i)=>[name,[p,q,r][i]])
    turn([list([named[0],r]),'draw-bars list=$bulk.1.list'],{bars})
  }else if(family==='translate'){
    turn(['draw-translate target=$'+a+' x='+lit(x)+' y='+lit(y)],{update:[[a,{x:anchor.x+x,y:anchor.y+y}]]})
  }else if(family==='resize'){
    const [w,h]=dimensions(host,anchor)
    turn(['draw-resize-by target=$'+a+' width='+lit(width)+' height='+lit(height)],{update:[[a,{width:w+width,height:h+height}]]})
  }else throw Error('Unsupported fixture family '+family)
  return {initial:start(board),plan}
}
