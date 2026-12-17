"""Shared records. Training and inference see the current request and structured state."""
from dataclasses import asdict,replace
from collections import Counter
from hashlib import sha256
from pathlib import Path
import csv,gzip,io,json,os,re,random
from wirevm.sop import parse,serialize
from wirevm.tools.editor import Canvas,Session,Refused,context,PUBLIC,REPLIES
from wirevm.tools.editor_limits import LIMITS
from wirevm.tools.editor_scene import Figure
# Historical dataset names only. The executable menu is always application.json.
V2 = os.environ.get('WIREVM_EDITOR_VERSION','2')=='2'
DIALOGUE = os.environ.get('WIREVM_EDITOR_DIALOGUE')=='1'
from wirevm.reading import Readings
from wirevm.corpus import multiline

HERE = Path(__file__).resolve().parent
WORK = Path(os.environ['DR'])/('next' if V2 else 'common')
DATA = Path(os.getenv('SOP_LLM_DATASET','../sop-llm-dataset'))/'dataset'
SPACE = 'assistant/editor-v2' if V2 else 'assistant/editor-v1'
SPEC = HERE/'revision/dataset.json' if V2 else HERE/'dataset.json'
VARIED = os.environ.get('WIREVM_EDITOR_VARIATION')=='1'
if VARIED:
    if not V2 or os.environ.get('WIREVM_EDITOR_LITERAL_PARTS')!='1':
        raise RuntimeError('Varied inputs require editor-v2 with literal parts')
    WORK=Path(os.environ['DR'])/'varied'
    SPEC=HERE/'varied/dataset.json'
if DIALOGUE:
    assert VARIED
    WORK=Path(os.environ['DR'])/'dialogue'
    SPEC=HERE/'dialogue/dataset.json'
STATE=os.environ.get('WIREVM_EDITOR_STATE')=='1'
if STATE:
    if not DIALOGUE:raise RuntimeError('the state dataset requires both tool families')
    WORK=Path(os.environ['DR'])/'state'
    SPEC=HERE/'state/dataset.json'
REFERENCES=os.environ.get('WIREVM_EDITOR_REFERENCES')=='1'
if REFERENCES:
    if not STATE:raise RuntimeError('reference tools require structured state')
    WORK=Path(os.environ['DR'])/'reference-dialogue'
    SPEC=HERE/'references/dataset.json'
BACKGROUNDS=os.environ.get('WIREVM_EDITOR_BACKGROUNDS')=='1'
if BACKGROUNDS:
    if not REFERENCES:raise RuntimeError('background variation requires reference tools')
    WORK=Path(os.environ['DR'])/'backgrounds'
    SPEC=HERE/'backgrounds/dataset.json'
WORLD=os.getenv('WIREVM_EDITOR_WORLD')=='1'
if WORLD:
    if not REFERENCES or BACKGROUNDS:raise RuntimeError('world training needs the reference source')
    WORK=Path(os.environ['DR'])/'world'
    SPEC=HERE/'world/dataset.json'
CIRCUITS=os.getenv('WIREVM_EDITOR_CIRCUITS')=='1'
if CIRCUITS:
    if not WORLD:raise ValueError('Expected the world source')
    WORK=Path(os.environ['DR'])/'circuits'
    SPEC=HERE/'circuits/dataset.json'
HEADER = 'split source session turn text syntax state calls trace response state_sha256 svg_sha256'.split()
BLOCKED = set((HERE/'reserved.sha256').read_text().splitlines())
def digest(text):
    return sha256(text.encode()).hexdigest()

def normalized(text):
    return ' '.join(re.findall(r'\w+',text.casefold()))

def reserved(text):
    return digest(normalized(text)) in BLOCKED

def records(module):
    f = Path('dataset')/module/'manifest.csv'
    with f.open() as stream:
        for entry in csv.DictReader(stream):
            raw=gzip.decompress((DATA/module/entry['part']).read_bytes())
            if digest(raw.decode())!=entry['sha256_uncompressed'] or raw.count(b'\n')!=int(entry['records'])+1:
                raise ValueError(module)
            yield from csv.DictReader(io.StringIO(raw.decode()))

def single(wires):
    return ' '.join(map(str,wires))

def hash_scene(s):
    return digest(single(context(s)))

def close(vm):
    if vm.revision!='rev' or vm.trace[-1].type=='tool.draw-export':
        if vm.trace[-1].type=='tool.draw-export':
            image=vm.events[-1].id
        else:
            image,=vm.step(vm.call('tool.draw-render',revision=vm.revision))
        vm.step(vm.call('tool.draw-check',image=image))
    vm.step(vm.call('tool.halt',answer=vm.events[-1].id))
    return vm.finish()

def restore(state):
    """First board of an episode, supplied by the application (undo history starts empty)."""
    wires=parse(state)
    types={w.id:w.type for w in wires}
    objects=[]
    for w in wires:
        if w.type!='draw.view':
            continue
        key=w.get('object')
        o=Figure(key,types[key][5:],w.get('label'),w.get('colour'),w.get('fill'),
                 w.get('size'),w.get('shape'),w.get('style'),tuple(w.all('member')),w.get('from',''),
                 w.get('to',''),int(w.get('x')),int(w.get('y')))
        objects.append(o)
    scene=Canvas(tuple(objects),revision=0,serial=len(objects))
    s=Session.start(scene)
    if single(context(s))!=state:
        raise ValueError('initial state is not reproducible')
    return s

def renderer_version(row):
    """The first editor used the original connector router. Preserve its archived SVG hashes."""
    return 2 if row['source'].startswith(('studio-','talk-')) else 1


def archive_suffix(vm,s,prefix=()):
    """Only for checksumming pre-state archives. No runtime session receives this record."""
    if STATE or not s.pending:return ()
    if prefix:return prefix
    from wirevm.tools.dialogue import turn
    return tuple(turn(list(vm.messages[1:1+len(vm.messages[0].all('member'))]),vm.before.index,'user'))


def simulate(s,row):
    """A supervised step on the live runtime. Read only the current syntax and target program."""
    from wirevm.tools.session_client import sentences
    from wirevm.tools import runtime
    try:
        out=s._handle.call('simulate',sentences=sentences(row['syntax']),program=row['calls'],
            parts=True,lexicon=runtime.lexicon(s.role_types))
    except Refused as error:
        raise ValueError(f"{row['session']}, turn {row['turn']}: {error}") from error
    after=Session.attach(out.pop('state'),s.role_types)
    svg=out.pop('svg')
    current=dict(row,**out,state=single(context(s)),state_sha256=hash_scene(after),
                 svg_sha256=digest(svg) if svg else '')
    return after,current


def legacy_size_only(after,row):
    """Archive audit only. PIL and the browser round automatic label extents differently.
    Verify the entire old state against its frozen hash, substituting only computed widths.
    Never change a returned observation or any explicit user dimension.
    """
    if not row.get('trace'):return False
    auto={(o.id,k) for o in after.scene.objects if o.kind=='node'
          for k in ('width','height') if not getattr(o,k)}
    if not auto:return False
    views={w.get('object'):w for w in parse(row['trace']) if w.type=='draw.view'}
    projection=list(context(after))
    changed=False
    for w in projection:
        if w.type!='draw.view':continue
        key=w.get('object')
        if key not in views:continue
        for dimension in ('width','height'):
            value=views[key].get(dimension)
            if (key,dimension) in auto and value and value!=w.get(dimension):
                w.slots=[(k,t,value if k==dimension else v) for k,t,v in w.slots]
                changed=True
    return changed and digest(single(projection))==row['state_sha256']


def live_step(s,row):
    """Check the intended outcome, independently of the current observations and SVG bytes."""
    after,current=simulate(s,row)
    # A frozen outcome is an independent regression check, never a policy feature.
    # Old state_sha256 hashes the retired policy view. For the new wire
    # vocabulary require the independent effect replay across every split.
    for field in (('response',) if CIRCUITS else ('state_sha256','response')):
        if field in row and current[field]!=row[field]:
            if field=='state_sha256' and legacy_size_only(after,row):
                current['legacy_size_only']=True
                continue
            raise ValueError(f"{row['session']}, turn {row['turn']}: changed {field}, review the intended outcome")
    return after,current


def initial_state(row):
    # New sources can carry the complete SOP instance. Old mixed datasets
    # supply the first board as a policy projection with no private history.
    if row.get('initial_world'):
        return Session.load(row['initial_world'])
    return restore(row['state'])


def replay(s,row):
    archived=()
    if not STATE and s.pending:
        archived=tuple(parse(row['state']))[len(tuple(context(s))):]
        if archived and (archived[0].type!='dialog.turn' or any(not w.type.startswith('syntax.') for w in archived[1:])):
            raise ValueError('unexpected archival suffix')
    if single((*context(s),*archived))!=row['state']:
        raise ValueError('state mismatch')
    vm=s.begin(row['syntax'],svg_version=renderer_version(row))
    for w in parse(row['calls']):
        if w.type not in ('tool.draw-render','tool.draw-check','tool.halt'):
            vm.step(w)
        else:
            raise ValueError('unexpected model call')
    s=close(vm)
    post=single((*context(s),*archive_suffix(vm,s,archived)))
    if digest(post)!=row['state_sha256'] and not legacy_size_only(s,row):
        raise ValueError('Replay changed the requested effect')
    if vm.response!=row['response']:raise ValueError('Replay changed the response')
    # Archive traces and SVG bytes are checked separately by runtime_check.py.
    return s,vm

def literal(vm,text):
    options=[w for w in vm.messages if w.type=='vm.value' and w.get('text').casefold()==text.casefold()]
    exact=[w for w in options if w.get('text')==text]
    if len(exact or options)!=1:
        raise Refused('literal missing or ambiguous')
    return (exact or options)[0].id

def obj(vm,name,kind=None):
    matches=[o.id for o in vm.scene.objects if o.label.casefold()==name.casefold() and (kind is None or o.kind==kind)]
    if len(matches)!=1:
        raise Refused('ambiguous or missing object')
    return matches[0]

def do(vm,op,**args):
    return vm.step(vm.call(('tool.' if op.startswith('dialog-') else 'tool.draw-')+op,**args))

def link(vm,a,b):
    do(vm,'arrow',**{'from':a},to=b)
    e=vm.scene.get(vm.focus)
    assert (e.start,e.end)==(a,b)

def paint(vm,target,key,value):
    do(vm,'set',target=target,property='p.'+key,value=literal(vm,value))

def group(vm,a,b,name):
    pair,=do(vm,'pair',first=a,second=b)
    do(vm,'group',members=pair,name=literal(vm,name))

def utter(vm,choice):
    do(vm,'dialog-reply',source='user',choice='speech.'+choice)
    if not vm.reply_syntax or vm.scene!=vm.before.scene:
        raise ValueError('incomplete speech action')

class Episode:
    def __init__(self,source,uid,scene,readings=None):
        self.source,self.uid=source,uid
        self.readings=readings
        self.session=Session.start(replace(scene,revision=0))
        self.rows=[]

    def turn(self,text,run,syntax=None):
        if reserved(text):
            raise Refused('reserved')
        syntax=syntax or (self.readings or {}).get(text)
        if not syntax:
            raise Refused('no syntax')
        syntax=' || '.join(single(parse(part)) for part in re.split(r'\s+\|\|\s+',syntax))
        vm=self.session.begin(syntax,svg_version=2 if V2 else 1)
        run(vm)
        if not vm.trace or len(vm.trace)>LIMITS['limit']:
            raise Refused('action budget')
        calls=single(vm.trace)
        self.session=close(vm)
        if not vm.response.strip():
            raise ValueError('empty answer')
        row=dict(zip(HEADER,['',self.source,self.uid,str(len(self.rows)),text,syntax,single(vm.state),
                            calls,single(vm.events),vm.response,hash_scene(self.session),
                            digest(vm.svg) if vm.svg else ''],strict=True))
        if any('\r' in v or '\n' in v for v in row.values()):
            raise Refused('multiline field')
        self.rows.append(row)
        return vm

def scene_for(uid,names,avoid=()):
    from clients import NAMES
    r=random.Random(uid)
    pool=list(dict.fromkeys(names))
    used={k.casefold() for k in [*names,*avoid]}
    extras=r.sample([n for n in NAMES if n.casefold() not in used],r.randint(1,4))
    pool.extend(extras)
    r.shuffle(pool)
    shades=['blue','grey','purple','green','orange','teal']
    scene=Canvas.initial([(name,r.choice(shades)) for name in pool])
    # The same layout distribution for speech, single edits and composite commands.
    return replace(scene,objects=tuple(replace(o,y=r.choice([0,0,320,-320])) for o in scene.objects))

def output(name,producer):
    stats=Counter()
    with gzip.open(WORK/(name+'.csv.gz'),'wt') as f:
        w=csv.DictWriter(f,fieldnames=HEADER,lineterminator='\n')
        w.writeheader()
        for uid,make in producer:
            try:
                ep=make()
            except Refused as exc:
                stats['drop.'+str(exc).split(' obj')[0]]+=1
                continue
            w.writerows(ep.rows)
            stats['sessions']+=1
            stats['turns']+=len(ep.rows)
            if stats['sessions']%20000==0:
                print(name,stats,flush=True)
    print(name,stats,flush=True)
    (WORK/(name+'.counts')).write_text(json.dumps(stats,indent=2))
