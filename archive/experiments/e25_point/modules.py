"""Select training sources without confusing SODA shard boundaries with topics."""
import csv,json
from pathlib import Path
from hashlib import sha256
root=Path(__file__).resolve().parent
families={'paired-recall':'memory','practice-values':'memory','paired-polarity':'tone',
          'practice-continuity':'continuity','paired-social':'social','social-practice':'social'}
def family(name):
    return 'soda' if name.startswith('scale-soda-') else families[name]

def sources():
    items=json.loads((root.parent/'e18_topics/brief.json').read_text())['sources']
    for name,spec in json.loads((root.parent/'e16_transfer/batches.json').read_text())['sources'].items():
        items.setdefault(name,spec)
    return items

def select(items,modules):
    if modules is None:return items,''
    names=set(modules.split(','))
    unknown=names-set(items)-{family(k) for k in items}
    if unknown:raise ValueError(f'unknown selection {sorted(unknown)}')
    result={k:v for k,v in items.items() if family(k) in names or k in names}
    if not result:raise ValueError('no training sources')
    return result,'-'+sha256(json.dumps(result,sort_keys=True).encode()).hexdigest()[:12]

if __name__=='__main__':
    keys=('items','circuits','wires','target_circuits','target_wires','turn_ends','batches','digest')
    with (root/'modules.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['source','family',*keys])
        for name,spec in sources().items():w.writerow([name,family(name),*[spec[k] for k in keys]])
