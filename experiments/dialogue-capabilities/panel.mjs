// Private fixtures and diagnostic controls only. No text matcher or provider
// prompt is built from these solutions. A fixture line is one transaction.
const role = (name, kind='kind.person') =>
  'frame-link parent=$party.user relation=$relation.role role=$literal.'+name+' kind=$'+kind
const find = name => 'frame-find field=$field.name value=$literal.'+name
const set = (subject, field, value, act='write') =>
  'frame-set subject=$'+subject+' field=$field.'+field+' act=$act.'+act+' value=$literal.'+value
const read = (subject, field) => 'frame-lookup subject=$'+subject+' field=$field.'+field
const report = finding => 'dialog-report finding=$'+finding
const add = name => 'draw-node name=$literal.'+name
const colour = value => 'draw-set target=$obj1 property=$p.colour value=$literal.'+value
const turn = (text, ...steps) => ({text,steps})
const ada = turn('My friend Ada lives in Rome.', role('friend'), set('d1','name','Ada'), set('d1','city','Rome'))
const ben = turn('My other friend Ben lives in Paris.',role('friend','fresh.person'), set('d1','name','Ben'), set('d1','city','Paris'))
const tutor = turn('My tutor Leo lives in Boston.',role('tutor'), set('d1','name','Leo'), set('d1','city','Boston'))
const alias = turn('Leo is also my neighbour.', find('Leo'),'identity-also subject=$d1 parent=$party.user role=$literal.neighbour')
const ambiguous = turn('Where does my friend live?',role('friend'),read('d1','city'),report('d3'))
const detour = turn('Add a node named Ledger.',add('Ledger'))
const ask = turn('Please ask me which city I live in.','frame-address subject=$party.user field=$field.city','dialog-ask address=$d1')
const self = turn('My name is Sam and I live in Athens.',set('party.user','name','Sam'),set('party.user','city','Athens'))
const move = turn('Actually I now live in Berlin.',set('party.user','city','Berlin','correct'))
const hub = turn('Add a node called Hub.',add('Hub'))
const red = turn('Make Hub red.',colour('red'))
const leaf = turn('Add a node called Leaf.',add('Leaf'))
const edge = turn('Draw an arrow from Hub to Leaf.','draw-arrow from=$obj1 to=$obj2')
const ages = [turn('Ada is 32 years old.',find('Ada'),set('d1','age','32')),
  turn('Ben is 25 years old.',find('Ben'),set('d1','age','25'))]
const friends = [ada,ben]
const interrupted = [...friends,ambiguous,detour]
const board = [hub,red,leaf,edge]
const storePair = ['name','city'].map(k=>read('party.user',k))

// Private outcome specifications. Reference programs demonstrate feasibility
// or a failure mechanism, never a mandatory string match against an API plan.
// Check identifiers here are private labels, never simulator or training IDs.
export const panel=[
  ['same-role','another-person',[ada],ben,'second',['Ben','Paris']],
  ['same-role','which-person',friends,ambiguous,'clarify',['Which']],
  ['same-role','named-person',friends,
    turn('Where does Ada live?',find('Ada'),read('d1','city'),report('d3')),'read',['Rome']],
  ['role','plain-role',[tutor,ada],
    turn('What is my tutor’s name?',role('tutor'),read('d1','name'),report('d3')),'read',['Leo']],
  ['role','secondary-role',[tutor,alias,ada],
    turn('Where does my neighbour live?',role('neighbour'),read('d1','city'),report('d3')),'read',['Boston']],
  ['role','unknown-role',[tutor],
    turn('What is my uncle’s name?',role('uncle'),read('d1','name'),report('d3')),'unknown',['know']],
  ['interruption','pick-name',interrupted,
    turn('I mean Ada.', 'dialog-pick choice=$literal.Ada','frame-get address=$d2',report('d3')),'picked',['Rome']],
  ['interruption','exclude-name',interrupted,
    turn('The other one, not Ada.', 'identity-except choice=$literal.Ada'),'picked',['Paris']],
  ['interruption','pending-city',[ask,detour],
    turn('Boston.', 'dialog-pending source=$user','frame-update address=$d2 act=$act.write value=$literal.Boston'),'supply',['Boston']],
  ['defaults','already-grey',[hub],
    turn('Set Hub to grey.', 'draw-inspect target=$obj1'),'inspect',['Hub','grey']],
  ['defaults','explicit-grey',board,
    turn('Set Hub back to grey.', colour('grey')),'grey',['Hub']],
  ['defaults','implicit-grey',board,
    turn('Restore the default colour on Hub.',colour('grey')),'grey',['Hub'],'contract'],
  ['paired','both-self',[self,move],
    turn('What is my name and what city do I live in?',storePair[0],report('d2'),storePair[1],report('d5')),
    'pair',['Sam','Berlin'],'incomplete response'],
  ['paired','both-role',[tutor],
    turn('What is my tutor’s name and city?',role('tutor'),read('d1','name'),report('d3'),read('d1','city'),report('d6')),
    'pair',['Leo','Boston'],'incomplete response'],
  ['paired','two-people',friends,
    turn('Where do Ada and Ben live?',find('Ada'),read('d1','city'),report('d3'),find('Ben'),read('d5','city'),report('d7')),
    'pair',['Rome','Paris'],'incomplete response'],
  ['queries','inverse',friends,
    turn('Who lives in Rome?','frame-inverse field=$field.city value=$literal.Rome'),'inverse',['Ada'],'contract'],
  ['queries','count',friends,
    turn('How many friends have I mentioned?', 'frame-related subject=$party.user relation=$relation.role direction=$direction.out'),
    'count',['2'],'contract'],
  ['queries','compare',[...friends,...ages],
    turn('Who is older, Ada or Ben?',find('Ada'),read('d1','age'),find('Ben'),read('d4','age'),read('d1','name'),report('d8')),
    'read',['Ada']],
  ['facts','correction',[ada,ben],
    turn('Actually Ada now lives in Madrid instead of Rome.',find('Ada'),set('d1','city','Madrid','correct')),'correction',['Madrid']],
  ['facts','source',[self],
    turn('What is the capital of France? Please give the source.','knowledge-find query=$literal.France source=$knowledge.places',
      'knowledge-get batch=$batch.t1 field=$kb.capital direction=$direction.out'),'source',['Paris']],
  ['facts','previous-city',[self,move],
    turn('Which city did I live in before I moved?',read('party.user','city'),report('d2')),'read',['Athens'],'missing world'],
  ['diagram','inspect-node',board,
    turn('What colour is Hub?', 'draw-inspect target=$obj1'),'inspect',['Hub','red']],
  ['diagram','arrow-direction',board,
    turn('Which way does the arrow go?', 'draw-inspect target=$obj3'),'edge',['Hub','Leaf']],
  ['diagram','count-nodes',board,
    turn('How many nodes are on the diagram?', 'draw-count kind=$p.node'),'board-count',['2']]
].map(([group,id,setup,query,goal,answers,barrier])=>({group,id,setup,query,goal,answers,barrier}))

export const sop = steps => steps.map((step,i)=>'@t'+(i+1)+' tool.'+step)
