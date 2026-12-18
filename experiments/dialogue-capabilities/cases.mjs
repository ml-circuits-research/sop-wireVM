// Manually supplied test programs. There is no planner in this module.
// The IDs d1 / d2 / d3 refer to actual earlier outputs, checked before every call.
const step=(op,args)=>({type:'tool.'+op,args})
const find=name=>step('frame-find',{field:'field.name',value:'literal.'+name})
const link=(role,kind='kind.person')=>step('frame-link',{parent:'party.user',relation:'relation.role',role:'literal.'+role,kind})
const write=(who,field,value,act='write')=>step('frame-set',{subject:who,field:'field.'+field,act:'act.'+act,value:'literal.'+value})
const own=(field,value,act)=>write('party.user',field,value,act)
const lookup=(field,subject='d1')=>step('frame-lookup',{subject,field:'field.'+field})
const say=finding=>step('dialog-report',{finding})
const pick=role=>step('dialog-pick',{choice:'literal.'+role})
const get=step('frame-get',{address:'d2'})
const ask=field=>[step('frame-address',{subject:'party.user',field:'field.'+field}),step('dialog-ask',{address:'d1'})]
const pending=step('dialog-pending',{source:'user'})
const update=value=>step('frame-update',{address:'d2',act:'act.write',value:'literal.'+value})
const inverse=city=>step('frame-inverse',{field:'field.city',value:'literal.'+city})
const person=(text,role,name,city,kind)=>[text,link(role,kind),write('d1','name',name),write('d1','city',city)]
const setup=[
  person('My friend Ada lives in Rome.','friend','Ada','Rome'),
  person('My sister Bea lives in Paris.','sister','Bea','Paris')
]
const byName=(name,field)=>[find(name),lookup(field),say('d3')]
const missingFirst=field=>[
  [field==='name'?'Ask me my name.':'Ask me which city I live in.',...ask(field)],
  ['Ask me how old I am first.',...ask('age')],
  ['I am 29.',pending,update('29')],
  ['Paris.',pending,update('Paris')],
  ['Paris.',own(field,'Paris')]
]
const ellipsis=(question,field,known=true)=>[
  ...(known?[...setup,['Ada is 18.',find('Ada'),write('d1','age','18')]]:
    [['My friend is named Ada.',link('friend'),write('d1','name','Ada')],setup[1]]),
  ['Bea is 27.',find('Bea'),write('d1','age','27')],
  [question,...byName('Ada',field)],
  ['And Bea?',...byName('Bea',field)]
]
export const cases={
  ambiguousName:[
    person('My friend Ada lives in Rome.','friend','Ada','Rome'),
    person('My sister Ada lives in Paris.','sister','Ada','Paris'),
    ['Where does Ada live?',...byName('Ada','city')],
    ['Add a node named Lake.',step('draw-node',{name:'literal.Lake'})],
    ['Ada.',pick('Ada'),get,say('d3')],
    ['My sister.',pick('sister'),get,say('d3')]
  ],
  ambiguousRole:[
    setup[0],person('Another friend, Bea, lives in Paris.','friend','Bea','Paris','fresh.person'),
    ['Where does my friend live?',link('friend'),lookup('city'),say('d3')],
    ['Ask my age first.',...ask('age')],
    ['Bea.',pick('Bea'),get,say('d3')],
    ['I am 29.',pending,update('29')]
  ],
  nameThenAge:missingFirst('name'),
  cityThenAge:missingFirst('city'),
  inverse:[
    ...setup,
    person('My colleague Tim lives in Rome.','colleague','Tim','Rome'),
    ['Who lives in Rome?',inverse('Rome')],
    ['Actually, Ada now lives in Paris.',find('Ada'),write('d1','city','Paris','correct')],
    ['Who lives in Rome?',inverse('Rome')],
    ['How many live in Paris?',inverse('Paris')],
    ['How many live in Paris?',inverse('Paris'),say('result.1')],
    ['How many people do I know?',step('frame-related',{subject:'party.user',relation:'relation.role',direction:'direction.out'})],
    ['How many live in Paris?',inverse('Paris'),step('dialog-reply',{choice:'speech.ack',source:'user'})]
  ],
  lastCity:ellipsis('Where does Ada live?','city'),
  lastAge:ellipsis('How old is Ada?','age'),
  unknownCity:ellipsis('Where does Ada live?','city',false),
  unknownAge:ellipsis('How old is Ada?','age',false),
  provenance:[
    ['I live in Rome.',own('city','Rome')],
    ['Actually, I live in Oslo.',own('city','Oslo','correct')],
    ['Where do I live?',lookup('city','party.user'),say('d2')],
    ['How do you know?',lookup('city','party.user'),say('d2')],
    ['Where did I live before my correction?',lookup('city','party.user'),say('d2')],
    ['What is the capital of Italy?',
      step('knowledge-find',{query:'literal.Italy',source:'knowledge.places'}),
      step('knowledge-get',{batch:'batch.t1',field:'kb.capital',direction:'direction.out'})]
  ]
}
