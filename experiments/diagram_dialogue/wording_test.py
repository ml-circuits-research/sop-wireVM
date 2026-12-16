"""Freeze a harder full-dialogue test before either fit. No assistant is imported here."""
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
import csv,io,json,random,re,subprocess,os

from scenarios import HERE,WORK,Task,Readings,frozen
from webmeet import REV,SOURCE,load
from wirevm.tools.drawing_scene import CAT

DEST=Path(os.environ['NX'])
RESERVED=set('append cluster magnify retarget caption route tint rechristen'.split())
STYLE='wording-test.csv'
FIRST=[
 'Would you create a node by the name of {z} for me?',
 'For this version, I want {z} added as a node.',
 'One more node, if you will. Its name is {z}.',
 'I could use another node here, called {z}.',
 'A node for {z} would help. Could you put it in?',
 'Can we get a new node called {z} on here?',
 'I have a request. Put in a node named {z}.',
 'Please put a node on the canvas with the name {z}.']
FULL=[
 'Have the {q} node send an arrow to {b}, would you?',
 'From the {q} node, draw an arrow ending at {b}.',
 'Take an arrow out of the {q} node and into {b}.',
 'I want {b} to receive an arrow from the {q} node.',
 'Can you put in a link running from the {q} node to {b}?',
 'On my diagram I need the {q} node connected to {b} with a one-way arrow.',
 'For the next part please draw an arrow from the {q} node towards {b}.',
 'I was thinking of an arrow starting at the {q} node and ending at {b}.']
HALF=[
 'Could I have an arrow coming from the {q} node?',
 'Start me a link from the node in {q}, please.',
 'For the arrow, use the {q} node as the source.',
 'The {q} node should have an outgoing arrow, if possible.']
ANS=['Point it at {b}, please.','I want it going to {b}.','Let it end at {b}.','It should go towards {b}.']
NO_CHANGE=[
 'Thanks, looks good.', 'There is nothing else I need today.', 'I like the way this turned out.',
 'Great, I am happy with this layout.', 'I think {b} looks good in this diagram.',
 'That was exactly what I had in mind.', 'This version is fine with me.',
 'It is clear why {b} belongs here.', 'I like how this arrow looks.',
 'I am showing the drawing to a colleague later.', 'The colour of {a} works for me.',
 'I see what you did there.', 'Okay, thanks for your help!', 'It looks perfect as it is.',
 'This is ready for review.', 'Yes, that looks just right.']
UNSUPPORTED=[
 'Rotate the diagram.', 'Could you animate that arrow?', 'Print two copies for me.',
 'Mirror the whole drawing horizontally.', 'Please send the diagram to my team.',
 'Can you run a spellcheck on the labels?', 'Save this as a PowerPoint presentation.',
 'I would like you to play music.', 'Show me the version history.',
 'Publish it on our intranet.', 'Can you lock {a} so nobody edits it?',
 'Embed a video in {b}.', 'Schedule a design review.', 'Could you read this diagram aloud?',
 'Turn the canvas upside down.', 'Make the diagram accessible by a public link.']
VERB_ADD=['Append a node called {z} to this diagram.','Can you append {z} as a node?',
          'Append a node for {z}, if you can.','We need to append a new node named {z}.']
VERB_ARROW=['Route an arrow from the {q} node to {b}.','Please route a link from the {q} node into {b}.',
            'Could you route an arrow to {b} from the {q} node?', 'I want you to route an arrow from the {q} node towards {b}.']
VERB_LAST=[
 ('colour','Tint {d} {shade}.',['{d}','{shade}']),
 ('rename','Rechristen {d} as {title}.',['{d}','{title}']),
 ('label','Caption the arrow with {title}.',['{title}']),
 ('group','Cluster {d} and {b} under the name {title}.',['{d}','{b}','{title}'])]
PAIR=[
 ('Could you enlarge {d}?','Could you redirect the arrow to {d}?'),
 ('Now make {d} bigger, please.','Now make the arrow point to {d}, please.'),
 ('I would like to increase the size of {d}.','I would like to change the arrow target to {d}.'),
 ('For clarity, grow {d}.','For clarity, send the arrow to {d} instead.'),
 ('Can you scale up {d} for me?', 'Can you move the arrowhead to {d} for me?'),
 ('Would you increase the size of {d}?','Would you switch the destination to {d}?'),
 ('I think we should enlarge {d}.','I think we should redirect that link to {d}.'),
 ('Please make {d} larger for this version.', 'Please point it at {d} for this version.')]
NAMES='Sable Mica Topaz Delta Harbor Grovea Aster Orion Bay Opal Stone Coral Juniper Oak Lotus Rain Finch Palm Mars'.split()


def sample_web():
    # No trial transcripts or previous rVSS input. Select by digest, never by policy output.
    previous,oldread=load()
    excluded=set(oldread)
    for part in ('train','test'):
        excluded.update(frozen(part)[1])
    excluded.update(json.loads(row)['text'] for f in (WORK/'reader').glob('*.jsonl') for row in f.open())
    prefix=r'(?:please,? |i need you to |could you |can you )?'
    colour='|'.join(CAT['colour'])
    rule=re.compile(prefix+r'(?:make|paint|color|colour) ((?-i:[a-z]{4,})) ('+colour+r')[.!?]?(?: thanks!| i appreciate it\.)?',re.I)
    def git(*args):
        return subprocess.check_output(['git','-C',str(SOURCE),*args])
    files=git('ls-tree','-r','--name-only',REV,'--','syntax/train/diagram','syntax/train/drawing')
    matches={}
    for path in files.decode().splitlines():
        if not path.endswith('.csv'):
            continue
        source=io.StringIO(git('show',REV+':'+path).decode())
        for n,row in enumerate(csv.DictReader(source),1):
            text=row['text']
            m=rule.fullmatch(text)
            if m and text not in excluded and m[1] not in CAT['colour']:
                matches.setdefault(text,(path,n,m[1],m[2].lower()))
    sample=[]
    for text in sorted(matches,key=lambda x:sha256(('diagram-transfer'+x).encode()).digest()):
        path,n,label,colour=matches[text]
        if label not in [s[3] for s in sample]:
            sample.append((text,path,n,label,colour))
        if len(sample)==32:
            break
    assert len(sample)==32,len(sample)
    return sample


def generate():
    external=sample_web()
    tasks=[]
    for name in ('verb','pair','web','quiet'):
        for i in range(32):
            j=i//2 if name=='pair' else i
            r=random.Random(name+'-'+str(j))
            a,b,d,z,title=r.sample(NAMES,5)
            q,shade=r.sample(['purple','teal','orange','red','blue','green'],2)
            origin=''
            if name=='web':
                text,file,record,d,shade=external[i]
                origin=f'{file}#{record}'
                if d in {x.casefold() for x in (a,b,z,title)}:
                    a,b,z,title=r.sample([x for x in NAMES if x.casefold()!=d],4)
            nodes=[(a,q),(b,'grey'),(d,next(c for c in CAT['colour'] if c not in (q,shade)))]
            r.shuffle(nodes)
            def say(t):
                return t.format(a=a,b=b,d=d,z=z,title=title,q=q,shade=shade)
            novel=name=='verb'
            start=say(VERB_ADD[i%4] if novel else FIRST[j%8])
            link=say(VERB_ARROW[i//4%4] if novel else FULL[(j//2+2)%8])
            arrow=dict(text=link,change=['arrow',a,b],selector=q)
            if not novel and j%2:
                arrow.update(text=say(HALF[j//2%4]),question='to',reply=say(ANS[j//4%4]))
            turns=[dict(text=start,change=['add',z]),arrow]
            if novel:
                kind,phrase,args=VERB_LAST[(i//4+i)%4]
                if i>=16:
                    kind,phrase,args=(('large','Would you magnify {d}?',['{d}','large']) if i%2==0 else
                                      ('redirect','Retarget that arrow to {d}, please.',['{d}']))
                turns.append(dict(text=say(phrase),change=[kind,*map(say,args)]))
            elif name=='pair':
                turns.append(dict(text=say(PAIR[j%8][i%2]),change=['redirect',d] if i%2 else ['large',d,'large']))
            elif name=='web':
                turns.append(dict(text=text,change=['colour',d,shade],source=origin))
            else:
                turns.append(dict(text=say((NO_CHANGE+UNSUPPORTED)[i]),change=['stop']))
            tasks.append(Task(f'{name}-{i}',f'{name}-{j}',name,nodes,turns))
    return tasks


def save():
    tasks=generate()
    with (HERE/STYLE).open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('uid family style nodes turn text change selector question reply source'.split())
        for t in tasks:
            for i,s in enumerate(t.turns):
                w.writerow([t.uid,t.family,t.style,'|'.join('='.join(n) for n in t.nodes),i,s['text'],
                            '|'.join(s['change']),*(s.get(k,'') for k in ('selector','question','reply','source'))])
    assert tasks==test()
    print(len(tasks),sha256((HERE/STYLE).read_bytes()).hexdigest())


def test():
    tasks={}
    with (HERE/STYLE).open() as f:
        for r in csv.DictReader(f):
            t=tasks.setdefault(r['uid'],Task(r['uid'],r['family'],r['style'],
                 [tuple(n.split('=')) for n in r['nodes'].split('|')],[]))
            s=dict(text=r['text'],change=r['change'].split('|'))
            s.update({k:r[k] for k in ('selector','question','reply','source') if r[k]})
            t.turns.append(s)
    return list(tasks.values())


if __name__=='__main__':
    save()
