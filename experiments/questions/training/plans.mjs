// This module sees the private scenario, which is never passed to the model.
import {initial,start} from '../../../browser/editor-scene.mjs'
import {handle} from '../../../browser/editor-wires.mjs'

const literal=v=>'$literal.'+handle(v)
const address=field=>'frame-address subject=$party.user field=$field.'+field
const role=kind=>'frame-link parent=$party.user relation=$relation.role role=$literal.friend kind=$'+kind+'.person'

export function plan({labels,colors,steps,values:v}){
  const board=initial(labels.map((label,i)=>[label,colors[i%colors.length]]))
  // Fixed coordinates. Deleting a node should leave other positions unchanged.
  const {layout,...fixed}=board
  const id=word=>board.objects.find(o=>o.label===v[word]).id
  const [a,b,c,d]=[id('a'),id('b'),id('c'),id('d')]
  const result=[],ref=new Map()
  const later=(k,op,extra='')=>'question-'+op+' question=$'+ref.get(k)+extra
  for(const key of steps){
    const index=2*result.length
    function append(commands){
      if(key.startsWith('ask')||['offer','queryCity','clarify'].includes(key))
        ref.set(key,'q'+index+'.'+commands.length)
      result.push(commands.map((cmd,i)=>'@t'+(i+1)+' tool.'+cmd).join(' '))
    }
    function link(offer,anchor,choice){
      const n=board.objects.filter(o=>o.id!==anchor).findIndex(o=>o.id===choice)
      append([later(offer,'pick',' choice=$'+ref.get(offer)+'.c'+n)])
    }
    switch(key){
      case 'askTo': append(['question-link problem=$issue.to anchor=$'+a]);break
      case 'askFrom': append(['question-link problem=$issue.from anchor=$'+a]);break
      case 'askBack': append(['question-link problem=$issue.from anchor=$'+c]);break
      case 'pickTo': link('askTo',a,b);break
      case 'pickFrom': link('askFrom',a,b);break
      case 'pickBack': link('askBack',c,d);break
      case 'askBoth':
        ref.set('askCity','q'+index+'.2')
        ref.set('askName','q'+index+'.4')
        append([address('city'),'question-ask address=$d1',address('name'),'question-ask address=$d3']);break
      case 'readBoth':
        append([address('city'),'question-user address=$d1',address('name'),'question-user address=$d4']);break
      case 'askCity': case 'askName':
        append([address(key==='askCity'?'city':'name'),'question-ask address=$d1']);break
      case 'queryCity': case 'readCity':
        append([address('city'),'question-user address=$d1']);break
      case 'resumeCity':
        append([later(ref.has('askCity')?'askCity':'queryCity','resume',' value='+literal(v.city))]);break
      case 'resumeName': append([later('askName','resume',' value='+literal(v.name))]);break
      case 'cancelCity': append([later('askCity','cancel')]);break
      case 'erase': append(['draw-delete target=$'+b]);break
      case 'rename': append(['draw-rename target=$'+b+' name='+literal(v.fresh)]);break
      case 'offer': append(['question-permission target=$'+b]);break
      case 'confirm': append([later('offer','confirm')]);break
      case 'cancelOffer': append([later('offer','cancel')]);break
      case 'friend': case 'other':
        append([role(key==='friend'?'kind':'fresh'),
          'frame-set subject=$d1 field=$field.name act=$act.write value='+literal(key==='friend'?v.p:v.q)]);break
      case 'clarify':
        append([role('kind'),'frame-address subject=$d1 field=$field.name','question-user address=$d2']);break
      case 'first': case 'second':
        append([later('clarify','pick',' choice=$'+ref.get('clarify')+(key==='first'?'.c0':'.c1'))]);break
      case 'pair': append(['draw-pair first=$'+a+' second=$'+b,
        'draw-many-set members=$d1 property=$p.colour value='+literal(v.paint)]);break
      case 'join': case 'recall': {
        const commands=['session-selection selection=$last.selection']
        if(key==='join')commands.push('draw-chain members=$q'+index+'.1.selection')
        append(commands);break
      }
      case 'pause1': case 'pause2': case 'pause3':
        append(['draw-set target=$'+id('efg'[Number(key.slice(-1))-1])+' property=$p.colour value='+literal(v.paint)]);break
      default: throw Error('Unknown scenario step '+key)
    }
  }
  return {initial:start(fixed),programs:result}
}
