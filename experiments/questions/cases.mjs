// Private reference calls and assertions for replay only. Never include in model input.
import {get} from '../../browser/editor-wires.mjs'
const seed=[['Elm','blue'],['Oak','green'],['Ash','red']]
const turn=(text,calls,expected,approvedDelete=false)=>({text,calls,expected,...(approvedDelete?{approvedDelete}: {})})
const wait=turn('Start an arrow at Elm. Ask me which node to point it at.',
  ['@t1 tool.question-link problem=$issue.to anchor=$obj1'],{open:1,question:true})
const edits=[
  turn('First make Ash blue.',['@t1 tool.draw-set target=$obj3 property=$p.colour value=$literal.blue'],{open:1,colour:['obj3','blue']}),
  turn('My name is Mara.',['@t1 tool.frame-set subject=$party.user field=$field.name act=$act.write value=$literal.Mara'],{open:1,fact:['user','name','Mara']}),
  turn('What is my name?',['@t1 tool.frame-lookup subject=$party.user field=$field.name','@t2 tool.dialog-report finding=$d2'],{open:1,answer:'Mara'})]
const connect=turn('Oak. That is where the arrow goes.',
  ['@t1 tool.question-pick question=$q0.1 choice=$q0.1.c0'],{open:0,edge:['obj1','obj2'],resolved:1})
const ask=(field,text,n)=>turn(text,
  ['@t1 tool.frame-address subject=$party.user field=$field.'+field,'@t2 tool.question-ask address=$d1'],{open:n,question:true})
const role=(kind)=>'@t1 tool.frame-link parent=$party.user relation=$relation.role role=$literal.friend kind=$'+kind+'.person'
const person=(name,kind,key)=>turn('My '+(kind==='fresh'?'other ':'')+'friend is called '+name+'.',
  [role(kind),'@t2 tool.frame-set subject=$d1 field=$field.name act=$act.write value=$literal.'+name],{open:0,fact:[key,'name',name]})
export const cases=[
  ...Array.from({length:4},(_,n)=>({name:'link-after-'+n,seed,turns:[wait,...edits.slice(0,n),connect]})),
  {name:'two-facts-older-first',seed,turns:[
    ask('city','Ask me which city I live in.',1),ask('name','Ask me my name too.',2),
    turn('For your first question, Oslo.',['@t1 tool.question-resume question=$q0.2 value=$literal.Oslo'],{open:1,fact:['user','city','Oslo'],resolved:1}),
    turn('My name is Eva.',['@t1 tool.question-resume question=$q2.2 value=$literal.Eva'],{open:0,fact:['user','name','Eva'],resolved:2})]},
  {name:'questions-across-domains',seed,turns:[
    wait,ask('name','Ask for my name as well.',2),
    {...connect,expected:{...connect.expected,open:1}},
    turn('Forget the question about my name.',['@t1 tool.question-cancel question=$q2.2'],{open:0,cancelled:1,resolved:1})]},
  {name:'stale-after-delete',seed,turns:[wait,
    turn('Delete Oak instead.',['@t1 tool.draw-delete target=$obj2'],{open:0,stale:1,absent:'obj2'},true)]},
  {name:'stale-after-rename',seed,turns:[wait,
    turn('Change the name of Oak to Cedar.',['@t1 tool.draw-rename target=$obj2 name=$literal.Cedar'],{open:0,stale:1,label:['obj2','Cedar']})]},
  {name:'confirm-delete',seed,turns:[
    turn('Check with me before deleting Ash.',['@t1 tool.question-permission target=$obj3'],{open:1,question:true}),
    turn('Yes, delete it.',['@t1 tool.question-confirm question=$q0.1'],{open:0,absent:'obj3',resolved:1},true)]},
  {name:'clarify-person',seed,turns:[
    person('Eva','kind','e1'),person('Mara','fresh','e2'),
    turn('What is my friend’s name?',[role('kind'),'@t2 tool.frame-address subject=$d1 field=$field.name','@t3 tool.question-user address=$d2'],{open:1,question:true}),
    turn('I mean the second friend.',['@t1 tool.question-pick question=$q4.3 choice=$q4.3.c1'],{open:0,resolved:1,answer:'Mara'})]},
  {name:'unanswered-user',seed,turns:[
    turn('Do you know my home city?',['@t1 tool.frame-address subject=$party.user field=$field.city','@t2 tool.question-user address=$d1'],{open:1,author:'user'}),
    turn('It is Oslo.',['@t1 tool.question-resume question=$q0.2 value=$literal.Oslo'],{open:0,resolved:1,fact:['user','city','Oslo']})]}]

// Observable minimum effects. Check complete final worlds separately for regression protection.
export function verifyTurn({session:s,response,events=[]},e){
  const objects=s.scene.objects,issues=s.current?.select('questions.issue')??[]
  for(const k of ['open','resolved','stale','cancelled']){
    if(e[k]!==undefined&&issues.filter(w=>get(w,'status')===k).length!==e[k])return false
  }
  if(e.author&&!issues.some(w=>get(w,'author')===e.author))return false
  if(e.absent&&objects.some(o=>o.id===e.absent))return false
  if(e.edge&&!objects.some(o=>o.kind==='edge'&&o.start===e.edge[0]&&o.end===e.edge[1]))return false
  for(const k of ['colour','label'])if(e[k]&&!objects.some(o=>o.id===e[k][0]&&o[k]===e[k][1]))return false
  if(e.fact&&!s.world.journal.some(f=>f.positive&&f.subject===e.fact[0]&&f.field===e.fact[1]&&f.value===e.fact[2]))return false
  if(e.answer&&!response.includes(e.answer))return false
  if(e.question&&!events.some(w=>get(w,'status')==='question'))return false
  return true
}
