"""Read the latest fully audited checkpoint. Emit a compact source breakdown for review."""
from collections import Counter,defaultdict
import json
from volume import measure,root

def report():
    volumes=measure()
    checkpoint=max(volumes)
    train=json.loads((root/'train.json').read_text())
    initial=json.loads((root.parent/'e11_scale/volume.json').read_text())['sources']
    current=json.loads((root/'audit.json').read_text())
    groups=defaultdict(Counter)
    done=train['episodes'][:checkpoint]
    counts=('items','wires','target_wires','circuits','target_circuits','positions')
    for wave in done:
        for name,info in wave['sources'].items():
            label='SODA' if name.startswith('scale-soda-') or name=='soda-spacy-v1' else name
            row=initial[name] if name in initial else current[name]['training']
            assert row['items']==info['items']
            groups[label].update({k:row.get(k,0) for k in counts})
            groups[label].update(words=info['words'],sources=1)
    total=sum(groups.values(),Counter())
    assert all(total[k]==volumes[checkpoint][k] for k in counts)
    assert total['words']==sum(w['words'] for w in done)
    updates=sum(w['steps'] for w in done)
    growth=done[10:]
    seconds=round(sum(w['seconds'] for w in growth),2)
    delta=total['wires']-volumes[10]['wires']
    extra=dict(wires=delta,seconds=seconds,updates=sum(w['steps'] for w in growth),
               wires_per_second=round(delta/seconds,1) if seconds else None)
    return dict(checkpoint=checkpoint,epoch_count=len({w['key'].split('/')[0] for w in done}),
                planned_sources=len(train['planned']),updates=updates,pretraining=total,
                by_source=groups,continuation_since_wave_10=extra)

if __name__=='__main__':print(json.dumps(report(),indent=2))
