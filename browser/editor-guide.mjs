// Read-only documentation commands. Only an explicit, complete layout command may edit the drawing.
import {layouts,nodes} from './editor-scene.mjs'

const topics={
  arrows:'arrow arrows connection connections connector connectors lines line edge edges link links connect direction style label',
  layout:'layout layouts arrange rearrange align grid tree flow hub ring circle row column',
  editing:'editing edit select selection move colour color resize size font text delete rename property properties node nodes shape shapes boxes star',
  chat:'chat conversation talk greet remember memory names name persona',
  charts:'chart charts plot graph bar bars data numbers',
  groups:'group groups ungroup grouping',
  history:'undo redo history restore reset clear export download svg save',
  walkthrough:'walkthrough tutorial example examples demo story start',
}
const aliases={horizontal:'row',vertical:'column',circle:'ring',circular:'ring',radial:'hub',hierarchy:'tree',hierarchical:'tree'}
function closeWord(a,b){
  if(a===b)return true
  if(Math.min(a.length,b.length)<4||Math.abs(a.length-b.length)>1)return false
  let k=0
  while(k<a.length&&a[k]===b[k])k++
  if(a.length!==b.length)return a.slice(k+(a.length>b.length))===b.slice(k+(a.length<b.length))
  return a.slice(k+1)===b.slice(k+1)||(a[k]===b[k+1]&&b[k]===a[k+1]&&a.slice(k+2)===b.slice(k+2))
}
function topicOf(words){
  for(const fuzzy of [false,true]){
    for(const [topic,terms] of Object.entries(topics)){
      if(terms.split(' ').some(t=>words.some(w=>fuzzy?closeWord(w,t):w===t)))return topic
    }
  }
  return 'intro'
}
const wordsOf=text=>text.toLowerCase().match(/[a-z]+/g)??[]
export function shortcut(text){
  const command=text.trim().toLowerCase().replace(/^\//,'').replace(/[.?!]+$/,'').trim()
  const match=/^layout(?:\s+|:\s*)([a-z]+)$/.exec(command)
  if(match){
    const preset=Object.hasOwn(aliases,match[1])?aliases[match[1]]:match[1]
    if(layouts.includes(preset))return {kind:'layout',preset}
  }
  if(/^layout\b/.test(command))return {kind:'help',topic:'layout'}
  const words=wordsOf(command)
  const first=words[0]??''
  const question=/^(?:please )?(?:show me (?:an? )?examples?|give me (?:an? )?examples?|can you help|how (?:do|can|would) i|what can you do|what can i (?:do|ask)|tell me (?:more )?about)\b/.test(command)
  if(command==='?'||text.trim()==='?'||first==='help'||first==='examples'||first==='example'||
      (first.startsWith('hel')&&closeWord(first,'help'))||question)
    return {kind:'help',topic:topicOf(words)}
  return null
}

export function guide(scene,text,topic){
  const ns=nodes(scene),a=ns[0]?.label,b=ns[1]?.label
  const fresh=base=>{
    let name=base,i=1
    while(scene.objects.some(o=>o.label.toLowerCase()===name.toLowerCase()))name=base+(++i)
    return name
  }
  const x=fresh('Inbox'),y=fresh('Review'),z=fresh('Done'),spark=fresh('Spark')
  const route=[a||x,b||y]
  const [from,to]=route
  const lesson=topic||topicOf(wordsOf(text))
  const starter=[...(!a?['Add a node named '+from+'.']:[]),...(!b?['Add a node named '+to+'.']:[])]
  const examples=(...lines)=>lines.map(body=>({body,example:true}))
  const steps={
    intro:[
      a&&b?'We can build a flow together. Start by sending a request from '+a+' to '+b+'.':'We can draw a flow together. Let’s give the first two steps a name.',
      ...examples(...starter,'Connect '+from+' to '+to+'.'),
      'Click the line to give it a label, or ask me to change its style. Then try another arrangement.',
      ...examples('Make the arrow dashed.','Layout ring'),
      'I can also keep track of a name while we chat. What would you like to try?'
    ],
    walkthrough:[
      'Let’s follow an item from arrival to approval. Make three stops, then connect them in order.',
      ...examples('Add a box called '+x+'.','Add a circle named '+y+'.','Add a star named '+z+'.'),
      ...examples('Connect '+x+' to '+y+'.','Connect '+y+' to '+z+'.'),
      'Now arrange the flow from top to bottom. Click a line to mark the handoff, then download the SVG.',
      ...examples('Layout tree')
    ],
    arrows:[
      'An arrow has a start, an end and an optional label. Let’s connect '+from+' to '+to+', then name the connection.',
      ...examples(...starter,'Connect '+from+' to '+to+'.','Label the arrow Next.','Make the arrow dotted.'),
      'Have several arrows? Click the exact line or pick it in Objects. You can change either end, reverse it, or set a solid, dashed or dotted line. Drag the line to add a bend. Drag either end around a shape or onto another node. Auto route clears bends and attachments. Legend lists the connections.'
    ],
    editing:[
      'Choose an object on the canvas to inspect its properties. Try adding a star, changing its colour and moving it.',
      ...examples('Add a star named '+spark+'.','Make '+spark+' bigger and red.',a?'Move '+spark+' below '+a+'.':'Move '+spark+' right.'),
      'In Properties you can set exact dimensions and text size independently. Drag a node to move it or pull a corner to resize it. Move Properties by its title. Try + Add for the full gallery. Apply commits the form as one undoable edit.'
    ],
    layout:[
      'New nodes start in a row. Choose a layout before or after adding them. Drag a node to keep your own positions. Apply a layout again to rearrange the whole board. Ring places the nodes around a circle.',
      ...examples(...starter,'Layout row','Layout column','Layout grid','Layout ring'),
      'Choose a node before using Hub to put it in the middle. Tree follows arrows down the page and Flow runs left to right. Undo brings back the previous arrangement.',
      ...examples('Layout hub','Layout tree','Layout flow')
    ],
    groups:[
      'Group related steps to give them a shared title. The steps keep their own names.',
      ...examples(...starter,'Group '+from+' with '+to+' as Team.'),
      'Click the group border to edit its title or colour. Ungroup releases the members.'
    ],
    chat:[
      'We can chat while we draw. Introduce yourself, then check what I remember.',
      ...examples('Hello!','My name is Mia.','What is my name?'),
      'Names belong to this conversation. A new chat starts fresh. I can get a name or a command wrong, so check the result.'
    ],
    charts:[
      'Give me a label and a number for each bar. The chart sits below the diagram.',
      ...examples('Draw a bar chart: North 12, South 23, East 7.','What is on the board?'),
      'Try Undo to remove the last change. Use SVG to save the entire drawing.'
    ],
    history:[
      'If an edit goes wrong, use Undo, then Redo if you change your mind. You can also ask about the last edit.',
      ...examples('What changed?','What is on the board?'),
      'Save chat keeps the conversation and your feedback. SVG saves the drawing. Download both before starting a new chat.'
    ]
  }
  const parts=(steps[lesson]??steps.intro).map(item=>typeof item==='string'?{body:item}:item)
  return {parts,topics:['walkthrough','editing','arrows','layout','groups','charts','chat','history'].filter(k=>k!==lesson)}
}
