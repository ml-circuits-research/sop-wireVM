"""A single ordered stream for the three trainers. Verify manifests before serving a sample."""
from itertools import groupby
from traces import *


def specification():
    return json.loads(SPEC.read_text())


def fingerprint():
    return digest(SPEC.read_text())


def fit_stream(spec,splits):
    training=spec['training']
    assert training['base_digest']==digest((HERE/'revision/dataset.json').read_text())
    h=sha256()
    counts=Counter()
    with gzip.open(WORK/'stream.csv.gz','rb') as source:
        def lines():
            for line in source:
                h.update(line)
                yield line.decode()
        ep=[]
        for row in csv.DictReader(lines(),fieldnames=training['columns']):
            flag=row['example']
            assert flag in ('context','base','alternative') and row['split'] in ('train','dev')
            assert flag=='base' or row['split']=='train'
            counts[row['split'] if flag=='base' else flag]+=1
            if row['turn']=='0' and ep:
                if ep[0]['split'] in splits:yield ep
                ep=[]
            assert int(row['turn'])==len(ep)
            if ep:
                assert (row['source'],row['session'],row['split'])==(ep[0]['source'],ep[0]['session'],ep[0]['split'])
            ep.append(row)
        if ep and ep[0]['split'] in splits:yield ep
    if h.hexdigest()!=training['stream'] or counts!=training['rows']:
        raise ValueError('Training cache does not match the frozen stream')


def dialogue_stream(spec,splits,source=WORK):
    training=spec['training']
    if (training['base_digest']!=digest((HERE/'varied/dataset.json').read_text()) or
            training['contract']!=digest(Path('schemas/tools/conversation.sop').read_text())):
        raise ValueError('incompatible dialogue source')
    if STATE and source==WORK:
        if (training.get('input_contract')!='current-request-and-state' or
                training.get('completion')!=digest(Path('schemas/tools/completion.sop').read_text()) or
                training.get('source_manifest')!=digest((HERE/'dialogue/dataset.json').read_text())):
            raise ValueError('state-only training inputs required')
    if BACKGROUNDS and source==WORK:
        if training.get('reference_parent')!=digest((HERE/'references/dataset.json').read_text()):
            raise ValueError('incorrect parent for board variation')
    if REFERENCES and source==WORK:
        if (training.get('parent')!=digest((HERE/'state/dataset.json').read_text()) or
                training.get('grammar')!=digest(Path('worlds/editor/references.sop').read_text()) or
                training.get('references')!=digest(Path('schemas/tools/references.sop').read_text())):
            raise ValueError('changed reference contracts')
    h=sha256()
    counts=Counter()
    with gzip.open(source/'stream.csv.gz','rb') as f:
        def lines():
            for line in f:
                h.update(line)
                yield line.decode()
        ep=[]
        for row in csv.DictReader(lines(),fieldnames=training['columns']):
            if row['turn']=='0' and ep:
                if ep[0]['split'] in splits:yield ep
                ep=[]
            assert int(row['turn'])==len(ep)
            if ep:assert (row['session'],row['source'],row['split'])==(ep[0]['session'],ep[0]['source'],ep[0]['split'])
            if row['example']!='context':counts[row['split']]+=1
            ep.append(row)
        if ep and ep[0]['split'] in splits:yield ep
    if h.hexdigest()!=training['stream'] or any(counts[k]!=spec['counts'][k+'.turns'] for k in ('train','dev','test')):
        raise ValueError('mismatched mixed training stream')


def episodes(splits=('train','dev')):
    spec=specification()
    if DIALOGUE:
        yield from dialogue_stream(spec,splits)
        return
    if VARIED and 'train' in splits:
        yield from fit_stream(spec,splits)
        splits=tuple(s for s in splits if s not in ('train','dev'))
        if not splits:return
    for domain,stamp in [('public',spec['public']),*spec['manifests'].items()]:
        space=spec['base']['space'] if domain in spec.get('base',{}).get('domains',[]) else SPACE
        d=space+'/'+domain
        assert digest((Path('dataset')/d/'manifest.csv').read_text())==stamp
        if domain=='public':
            assert [r['wire'] for r in records(d)]==[str(w) for w in PUBLIC]
            continue
        for uid,rows in groupby(records(d),key=lambda r:r['session']):
            episode=list(rows)
            if episode[0]['split'] in splits:
                assert all(int(r['turn'])==i and r['split']==episode[0]['split'] for i,r in enumerate(episode))
                yield episode


def scene_text(s):
    """Public text view. No reader outputs, target, dataset names or answer choices."""
    bits=[]
    for o in s.scene.objects:
        name=o.id+' '+json.dumps(o.label,ensure_ascii=False)
        if o.kind=='edge':
            desc=f'{o.start}->{o.end} {o.style}'
            for key in ('tail','tip','route'):
                v=getattr(o,key)
                if v is not None and v!='':
                    desc+=f' {key} {v}'
        elif o.kind=='group':
            desc='group '+' '.join(o.members)
        else:
            desc=f'{o.shape} {o.size} {o.x},{o.y}'
            if o.width:
                desc+=f' {o.width}x{o.height}'
            if o.font:
                desc+=f' font {o.font}'
        bits.append(name+' '+desc+' '+o.colour+(' fill '+o.background if o.background else ''))
    if s.scene.bars:
        bits.append('bars '+', '.join(k+' '+str(v) for k,v in s.scene.bars))
    if s.focus:
        bits.append('selected '+s.focus)
    if s.pending:
        field,anchor,ids=s.pending
        bits.append('waiting '+field+' '+anchor+' '+' '.join(ids))
    if DIALOGUE:
        for key,(category,n) in s.world.links().items():
            if '/' in key:
                bits.append('relation '+key+' ('+category+') turn '+str(n))
        for f in s.world.current().values():
            bits.append(f'{f.subject} ({f.category}) {f.field} {"is" if f.positive else "is not"} {json.dumps(f.value)} turn {f.turn} speaker {f.speaker}')
        if s.world.topic:bits.append('topic '+s.world.topic)
        if s.world.waiting:bits.append('question '+' '.join(s.world.waiting))
        if s.world.clarification:
            field,keys=s.world.clarification
            bits.append('clarify '+field+' '+' '.join(keys))
    for owner,name,n in s.names if not DIALOGUE else ():
        bits.append(f'{owner} named {name}')
    bits.append(f'rev {s.scene.revision} undo {len(s.back)} redo {len(s.forward)}')
    if s.last:
        bits.append('last edit '+s.last)
    return '\n'.join(bits)


def prompt(scene,text):
    def clean(s):
        return s.replace('<','‹').replace('>','›')
    return '<start_of_turn>user\nBoard\n'+clean(scene)+'\nRequest '+clean(text)+'<end_of_turn>\n<start_of_turn>model\n'


def prepared(episode):
    scene=restore(episode[0]['state'])
    for r in episode:
        if r.get('example')!='context':yield scene,r
        scene,_=replay(scene,r)
