"""A single ordered stream for the three trainers. Verify manifests before serving a sample."""
from itertools import groupby
from traces import *


def specification():
    spec=json.loads(SPEC.read_text())
    if CIRCUITS:
        from circuits.manifest import freeze
        if freeze()!=spec:raise ValueError('Changed editor contracts, recheck the circuits edition')
    return spec


def fingerprint():
    return digest(SPEC.read_text())


def require_fit_checks():
    """Require the current replay, schema and encoder reports before touching any weights."""
    if not CIRCUITS:raise ValueError('Fitting requires the reviewed circuits edition')
    spec=specification()
    stamp=fingerprint()
    def report(name,key='dataset'):
        result=json.loads((SPEC.parent/(name+'.json')).read_text())
        if result.get(key)!=stamp:raise ValueError('Recheck '+name+' for this edition')
        return result
    original=json.loads((SPEC.parent/'previous-effects.json').read_text())
    if report('migration-effects','edition')['effects']!=original['effects']:
        raise ValueError('The source programs changed their effects')
    counts=report('runtime-inputs')['counts']
    for split in ('train','dev'):
        if counts[split]!=spec['counts'][split+'.turns']:
            raise ValueError('Incomplete input replay '+split)
    from wirevm.tools.editor_policy import OPS
    contracts=report('runtime-contracts')
    parity=report('runtime-parity')
    if parity['errors'] or parity['refused'] or parity['matched']!=contracts['turns']:
        raise ValueError('Browser execution differs from the saved programs')
    if set(contracts['by_tool'])!=set(OPS[1:]):
        raise ValueError('Incomplete tool coverage')
    if not report('sessions')['checks']['reloads']:
        raise ValueError('No session round trips')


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
    if CIRCUITS:
        # The parent manifest pins the original contract hashes and the stream.
        # The active schema and executable checksums are in the child manifest.
        current=specification()
        if spec!=json.loads((HERE/'references/dataset.json').read_text()):
            raise ValueError('Unexpected source for the migrated circuits')
        def contract(key,path):
            return current['files'][path]==sha256(Path(path).read_bytes()).hexdigest()
    else:
        def contract(key,path):
            return training[key]==digest(Path(path).read_text())
    if (training['base_digest']!=digest((HERE/'varied/dataset.json').read_text()) or
            not contract('contract','schemas/tools/conversation.sop')):
        raise ValueError('incompatible dialogue source')
    if STATE and (source==WORK or WORLD):
        if (training.get('input_contract')!='current-request-and-state' or
                not contract('completion','schemas/tools/completion.sop') or
                training.get('source_manifest')!=digest((HERE/'dialogue/dataset.json').read_text())):
            raise ValueError('state-only training inputs required')
    if BACKGROUNDS and source==WORK:
        if training.get('reference_parent')!=digest((HERE/'references/dataset.json').read_text()):
            raise ValueError('incorrect parent for board variation')
    if REFERENCES and (source==WORK or WORLD):
        if (training.get('parent')!=digest((HERE/'state/dataset.json').read_text()) or
                not contract('grammar','worlds/editor/references.sop') or
                not contract('references','schemas/tools/references.sop')):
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


def episodes(splits=('train','dev'),*,audit_all_sources=False):
    spec=specification()
    if WORLD:
        from world.pairs import sessions
        weak=spec.get('weak_labels',{})
        seen=Counter()
        for group in sessions(spec,splits):
            first=group[0]
            if first['source'] in weak and first['split']!='train':
                if len(group)!=1:raise ValueError('Review a multi-turn weak source before partitioning')
                seen[first['source'],first['split']]+=1
                if not audit_all_sources:continue
            yield group
        for name,counts in weak.items():
            for part in splits:
                if part!='train' and seen[name,part]!=counts[part]:
                    raise ValueError('Untracked weak labels in '+name)
        return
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
    return s.policy_text


def prepared(episode):
    scene=initial_state(episode[0])
    for r in episode:
        after,current=live_step(scene,r)
        if r.get('paired_board') and scene.scene!=after.scene:
            raise ValueError('a conversation changed a paired board')
        if r.get('example')!='context':yield scene,current
        scene=after


def batches_of_sessions(source,limit=256):
    """Only the initial state and source labels cross the worker boundary."""
    batch=[]
    n=0
    for episode in source:
        compact=[]
        for i,r in enumerate(episode):
            keep={k:r[k] for k in ('session','turn','split','text','syntax','calls','example','state_sha256','response','paired_board') if k in r}
            # Legacy audit metadata is read only after executing the target.
            if 'state_sha256' in r and 'trace' in r:keep['trace']=r['trace']
            if not i:
                key='initial_world' if r.get('initial_world') else 'state'
                keep[key]=r[key]
            compact.append(keep)
        batch.append(compact)
        n+=len(compact)
        if n>=limit:
            yield batch
            batch,n=[],0
    if batch:yield batch
