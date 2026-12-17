"""A single ordered stream for the three trainers. Verify manifests before serving a sample."""
from traces import *


def specification():
    spec=json.loads(SPEC.read_text())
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
    from circuits.edition import metadata
    migration=json.loads((SPEC.parent/'migration-effects.json').read_text())
    if (migration['source']!=metadata() or migration['dataset']!=stamp or
            migration['validator']!=sha256((SPEC.parent/'outcomes.py').read_bytes()).hexdigest()
            or migration['effects']!=original['effects']):
        raise ValueError('Recheck the source programs and their effects')
    from circuits.semantics import verify_report
    verify_report(report('semantic-check'),spec)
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


def episodes(splits=('train','dev'),*,audit_all_sources=False):
    from circuits.edition import groups
    spec=specification()
    weak=spec['weak_labels']
    seen=Counter()
    for group in groups(splits):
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
            keep={k:r[k] for k in ('source','session','turn','split','text','syntax','calls','example','state_sha256','response','paired_board') if k in r}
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
