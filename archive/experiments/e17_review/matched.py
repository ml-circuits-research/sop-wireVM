"""Verify source counts and dialogue adaptation IDs across the two representations."""
from pathlib import Path
import csv,json,sys
from blind import root,prev,write

def compare(wave):
    def read(path):return json.loads(path.read_text())
    wire=read(prev/'train.json')
    bpe=read(root/'bpe-train.json')
    sources=read(root/'bpe-data.json')
    assert len(wire['episodes'])>=wave and len(bpe['episodes'])>=wave
    total=modules=0
    steps=[0,0]
    for a,b in zip(wire['episodes'][:wave],bpe['episodes'][:wave],strict=True):
        assert set(a['sources'])==set(b['sources'])
        assert a.get('batch',wire['batch'])==b['batch']
        assert a['items']==b['items']
        for name,stats in a['sources'].items():
            with (Path('dataset')/name/'manifest.csv').open() as f:
                digest=next(csv.DictReader(f))['sha256']
            assert sources[name]['source']==digest and stats['items']==sources[name]['items']
            modules+=1
        total+=a['items']
        steps[0]+=a['steps']
        steps[1]+=b['steps']
    batch=read(prev/'batches.json')['sources']
    adapt=read(root/'bpe-practice.json')
    assert set(adapt)=={'adapt-'+name for name in batch}
    for name,meta in batch.items():
        row=adapt['adapt-'+name]
        assert meta['digest']==row['ids'] and meta['items']==row['items']
    doc=dict(sources=modules,examples=total,wire_updates=steps[0],bpe_updates=steps[1],
             practice_sources=len(batch),mixed=sum(v['items'] for v in adapt.values()),
             focused=sum(v['items'] for v in adapt.values() if v['practice']))
    (root/f'wave-{wave}').mkdir(exist_ok=True)
    write(root/f'wave-{wave}/matched.json',doc)
    print(doc)
if __name__=='__main__':compare(int(sys.argv[1]))
