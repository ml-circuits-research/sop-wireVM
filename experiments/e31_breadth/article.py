"""Measure what is recoverable from a long article before any language prediction."""
import hashlib,json,os
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
from wirevm import corpus,reading,textdata,assistant
from wirevm.reply import ReplyFields
from wirevm.sop import parse

base=Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))
def article():
    path=base.parent/'simplewiki-2023-11-01/simplewiki-20231101-train-00000-of-00001.parquet'
    for batch in pq.ParquetFile(path).iter_batches(512):
        for item in batch.to_pylist():
            if str(item['id'])=='219' and item['title']=='Earth':return item
    raise ValueError('missing source')

def run():
    item=article()
    original=item['text']
    cuts=textdata.sentences(' '.join(original.split()))
    sops=reading.read(cuts,jobs=1)
    assert len(sops)==len(cuts)
    segments=[]
    for i,s in enumerate(sops):
        if not s:continue
        wires=parse(s)
        ids={w.id for w in wires}
        assert len(wires)==len(ids)
        refs=[t for w in wires for _,t in w.refs()]
        assert all(t in ids for t in refs)
        segments.append((i,len(wires),len(refs)))
    example=next(ts for uid,split,ts in corpus.load('facts-science-v1') if uid=='219-follow' and split=='train')
    assert example[-1]['text']==cuts[0] and example[-1]['circuits']==sops[:1]
    enc=ReplyFields(8192,reading.declared_schema())
    x=enc.reply(sops[:2])
    y=enc.reply(sops[:2][::-1])
    assert not np.array_equal(x,y)
    lengths=[n+1 for _,n,_ in segments]
    total=sum(lengths)+3
    retained=0
    budget=assistant.CONTEXT-2
    for n in reversed(lengths):
        if n>budget:break
        retained+=1
        budget-=n
    report=dict(page_id=item['id'],url=item['url'],snapshot='20231101.simple',
                sha256=hashlib.sha256(original.encode()).hexdigest(),words=len(original.split()),
                cuts=len(cuts),read=len(segments),missing=[i for i,t in enumerate(sops) if not t],
                wires=sum(n for _,n,_ in segments),local_references=sum(n for _,_,n in segments),
                first_two_reversed_cosine=round(float(x@y/np.linalg.norm(x)/np.linalg.norm(y)),5),
                wire_positions_if_read_segments_only=total,wire_context=assistant.CONTEXT,
                full_trailing_segments_if_read_only=retained,training_target_words=len(cuts[0].split()),
                training_target_wires=segments[0][1],training_item='facts-science-v1/219-follow')
    print(report)
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':run()
