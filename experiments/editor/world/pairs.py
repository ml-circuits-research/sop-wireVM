"""Keep every source request. Add the frozen training-only alternate boards in memory."""
from shared import WORK, HERE, Path, digest, json, records, dialogue_stream


def sessions(spec,splits):
    parent=HERE/'references/dataset.json'
    overlay=spec['overlay']
    module=overlay['space']
    if digest(parent.read_text())!=spec['parent'] or digest((Path('dataset')/module/'manifest.csv').read_text())!=overlay['manifest']:
        raise ValueError('changed sources for world training')
    edits=iter(records(module)) if 'train' in splits else None
    added=turns=0
    for ep in dialogue_stream(json.loads(parent.read_text()),splits,WORK.parent/'reference-dialogue'):
        yield ep
        first=ep[0]
        if first['split']!='train' or not all(r['example']!='context' and 'tool.dialog-' in r['calls']
                                             and 'tool.draw-' not in r['calls'] for r in ep):
            continue
        alt=next(edits)
        if (alt['source'],alt['session'],alt['old_state_sha256'],int(alt['turns']))!=(
                first['source'],first['session'],digest(first['state']),len(ep)):
            raise ValueError('unpaired alternate scene')
        # The original hash includes the old board. Check that hash on the original,
        # and require unchanged scene and identical expected replies on the variant.
        modified=[]
        for r in ep:
            row={k:v for k,v in r.items() if k not in ('state','state_sha256','trace','svg_sha256','input')}
            row.update(paired_board=True)
            modified.append(row)
        modified[0]['state']=alt['initial_state']
        yield modified
        added+=1
        turns+=len(modified)
    if edits is not None and (next(edits,None) is not None or added!=overlay['sessions'] or turns!=overlay['turns']):
        raise ValueError('incomplete training pairs')
