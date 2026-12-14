"""Count unknown labels over every pretraining window. Omit vector computation only."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json,os
from pathlib import Path
from wirevm import assistant as a,corpus,reading
from wirevm.stream import convert
root=Path(__file__).resolve().parent
base=Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))

class LabelCodec(a.Codec):
    def point(self,v,texts=()):return 0

def measure(name):
    vocab=json.loads((base/'models/e16/current/vocab.json').read_text())
    codec=LabelCodec(reading.declared_schema(),vocab,None,build_book=False)
    codec.enc.sentence=lambda s: [None]*len(s.splitlines())
    first=a.Codec(reading.declared_schema(),vocab,None,build_book=False)
    stop={codec.ids[a.TURN],codec.ids[a.SENT]}
    unk=codec.ids[a.UNKNOWN]
    stats=Counter()
    class CountMissing(dict):
        def get(self,key,default=None):
            value=super().get(key,default)
            if value==unk:stats['unknown_'+key[0]+'_actions']+=1
            return value
    codec.ids=CountMissing(codec.ids)
    for uid,split,raw in corpus.load(name):
        if split!='train' or not all(all(t['circuits']) for t in raw):continue
        ts=convert(raw)
        if not any(t['role']=='assistant' for t in ts):continue
        labels=[y for x,y in codec.chunks(ts)]
        if stats['items']==0:assert labels==[y for x,y in first.chunks(ts)]
        before=stats['unknown_labels']
        for group in labels:
            for _,ids,src in group:
                if ids[0] in stop:continue
                stats['target_wires']+=1
                if unk in ids:
                    stats['unknown_wires']+=1
                    stats['unknown_labels']+=ids.count(unk)
                if any(x>=0 for x in src):stats['copy_wires']+=1
        stats['items']+=1
        stats['affected_items']+=int(stats['unknown_labels']>before)
    assert sum(v for k,v in stats.items() if k.endswith('_actions'))==stats['unknown_labels']
    print(name,stats['items'],stats['unknown_wires'],flush=True)
    return name,stats
if __name__=='__main__':
    names=json.loads((root.parent/'e16_transfer/train.json').read_text())['planned']
    with ProcessPoolExecutor(6) as p:results=dict(p.map(measure,names))
    total=sum(results.values(),Counter())
    assert total['items']==1094661 and total['target_wires']==47755265
    out=base/'e28/coverage.json'
    out.with_suffix('.tmp').write_text(json.dumps(dict(total=total,modules=results),indent=2)+'\n')
    out.with_suffix('.tmp').replace(out)
    print(total,flush=True)
