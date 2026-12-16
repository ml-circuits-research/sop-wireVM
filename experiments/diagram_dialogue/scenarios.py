"""Construct goals independently of the editor. A paired case has the same words and a different scene."""
from __future__ import annotations

from dataclasses import dataclass,asdict
from pathlib import Path
from hashlib import sha256
import os,csv,json,random
from wirevm.reading import Readings

HERE=Path(__file__).resolve().parent
WORK=Path(os.environ['DR'])
TRAIN_NAMES='Atlas Pine Leaf North Gate Grove Beam Peak Ridge Flint Pearl West South Panel'.split()
HELD_NAMES='Cedar Harbor Hazel Maple Dune Iris Elm Delta Coral Sky Falcon Nova Amber Brook Tide Stone'.split()
COLOURS='blue green red purple teal orange'.split()
VERBS={
 'group':'Group XNAME and YNAME as ZNAME.',
 'add':'Create a node called XNAME.',
 'rename':'Rename XNAME as YNAME.',
 'colour':'Colour XNAME COLOUR.',
 'large':'Make XNAME larger.',
 'from':'Start an arrow at the COLOUR node.',
 'to':'End an arrow at the COLOUR node.',
 'forward':'Connect the COLOUR node to XNAME.',
 'back':'Connect XNAME to the COLOUR node.',
 'correct':'No, change the arrow destination to XNAME.',
 'label':'Set the arrow label to XNAME.',
 'answer_from':'From XNAME.',
 'answer_to':'To XNAME.',
 'which':'XNAME.'}
STANDARD={
 'group':'Put XNAME and YNAME in a group named ZNAME.',
 'add':'Add a new node named XNAME.',
 'rename':'Rename XNAME to YNAME.',
 'colour':'Make XNAME COLOUR.',
 'large':'Enlarge XNAME.',
 'from':'Draw an arrow from the COLOUR node.',
 'to':'Draw an arrow pointing to the COLOUR node.',
 'forward':'Draw an arrow from the COLOUR node to XNAME.',
 'back':'Draw an arrow from XNAME to the COLOUR node.',
 'correct':'No, change the destination of that arrow to XNAME.',
 'label':'Label the arrow XNAME.',
 'answer_from':'The source is XNAME.',
 'answer_to':'The destination is XNAME.',
 'which':'I mean XNAME.'}

TRAIN_FORMS={k:[v] for k,v in VERBS.items()}
with (HERE/'command_forms.csv').open() as f:
    for row in csv.DictReader(f):
        TRAIN_FORMS[row['intent']].append(row['template'])
VOLUME=4096


def forms():
    # Qwen4 wording only. Exclude copies, ambiguities and extra assumptions before scoring.
    select=dict(group=[0,1,2],add=[0,1,2],rename=[0,2],colour=[0],large=[0,1,2],**{
      'from':[0,1,2],'to':[0,1,2]},forward=[0,1],back=[1,2],correct=[0,1,2],
      label=[0,1,2],answer_from=[0,1,2],answer_to=[2])
    data={}
    for k,ids in select.items():
        words=json.loads((WORK/f'words-{k}.json').read_text())
        data[k]=[words[i] for i in ids]
    data['which']=['The one named XNAME.']
    return data

@dataclass
class Task:
    uid:str
    family:str
    style:str
    nodes:list
    turns:list

def make(train,number,variant,style,words):
    r=random.Random((127 if train else 3299)+number)
    a,b,c,d,team,new,title=r.sample(TRAIN_NAMES if train else HELD_NAMES,7)
    colour,col2,col3,col4,paint,_=r.sample(COLOURS,6)
    # Contact a named endpoint c and an endpoint identified by its appearance.
    mode=number%4
    ambiguous=number%8>=6
    by_description=b if variant else a
    initial=[(a,col2 if variant and not ambiguous else colour),(b,colour if variant else col2),(c,col3),(d,col4)]
    if ambiguous and variant:
        initial[0]=(a,colour)
    r.shuffle(initial)
    def line(key,x='',y='',z=''):
        phrase=(VERBS if train else STANDARD)[key] if style!='varied' else r.choice(words[key])
        if train and number>=20:
            phrase=r.choice(TRAIN_FORMS[key])
        return (phrase.replace('XNAME',x).replace('YNAME',y).replace('ZNAME',z)
                .replace('COLOUR',paint if key=='colour' else colour))
    start='group' if (number//2)%2==0 else 'add'
    prefix=(dict(text=line(start,c,d,team),change=['group',c,d,team]) if start=='group'
            else dict(text=line(start,new),change=['add',new]))
    kind=('from','to','forward','back')[mode]
    source,dest=(by_description,c) if mode in (0,2) else (c,by_description)
    link=dict(text=line(kind,c),change=['arrow',source,dest],selector=colour)
    if mode<2:
        slot=('to','from')[mode]
        link.update(question=slot,reply=line('answer_'+slot,c))
    elif ambiguous and variant:
        link.update(question='which',reply=line('which',by_description))
    if mode>=2:
        last=d if mode==2 else (b if variant==0 else a)
        # A correction has to be about a different destination.
        link['correction']=True
        edit=dict(text=line('correct',last),change=['redirect',last])
    else:
        edit=dict(text=line('label',title),change=['label',title])
    key=('large','colour','rename')[(number//2+mode)%3]
    value={'large':'large','colour':paint,'rename':title}[key]
    # Avoid a collision with the group or with the arrow label.
    if key=='rename' and mode<2:
        value=new if start=='group' else team
    extra=dict(text=line(key,d,value),change=[key,d,value])
    turns=[prefix,link,edit,extra] if number%2==0 else [link,edit,prefix,extra]
    family=('train' if train else 'held')+str(number)
    if train and number>=20:
        # Keep references valid. Corrections always follow the original link.
        turns=r.choice([[prefix,extra,link,edit],[link,edit,prefix,extra],
                        [prefix,link,edit,extra],[prefix,link,edit]])
    return Task(f'{family}-{variant}-{style}',family,style,initial,turns)


def groups():
    words=json.loads((HERE/'held-forms.json').read_text())
    return dict(train=[make(True,i,i%2 if i%8<6 else 1,'train',words) for i in range(VOLUME)],
                test=[make(False,i,v,style,words) for i in range(24) for v in range(2)
                      for style in ('standard','varied')])


def freeze():
    (HERE/'held-forms.json').write_text(json.dumps(forms(),indent=2)+'\n')
    pack=groups()
    stamps={}
    for split,tasks in pack.items():
        stamps[split]={t.uid:sha256(json.dumps(asdict(t),sort_keys=True).encode()).hexdigest() for t in tasks}
        assert len(stamps[split])==len(tasks)
        print(split,len(tasks))
    assert not set(TRAIN_NAMES)&set(HELD_NAMES)
    previous=json.loads((HERE/'split.json').read_text())
    assert previous['test']==stamps['test']
    assert previous['train'].items()<=stamps['train'].items()
    assert len({(tuple(sorted(t.nodes)),str([s['change'] for s in t.turns])) for t in pack['train']})==VOLUME
    (HERE/'split.json').write_text(json.dumps(stamps,indent=2)+'\n')
    reader=Readings('rvss')
    messages=sorted({s[k] for rows in pack.values() for t in rows for s in t.turns for k in ('text','reply') if k in s})
    answers=reader.read(messages,jobs=8)
    print(reader.cache_key,len(messages),'missing',sum(not x for x in answers))
    with (WORK/'readings.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['text','sop'])
        for msg,sop in zip(messages,answers,strict=True):
            w.writerow([msg,(sop or '').replace('\n','\\n')])


def frozen(split):
    cases=groups()[split]
    stamps=json.loads((HERE/'split.json').read_text())[split]
    assert {t.uid:sha256(json.dumps(asdict(t),sort_keys=True).encode()).hexdigest() for t in cases}==stamps
    with (WORK/'readings.csv').open() as f:
        inputs={r['text']:r['sop'].replace('\\n','\n') for r in csv.DictReader(f)}
    return cases,inputs


if __name__=='__main__':
    freeze()
