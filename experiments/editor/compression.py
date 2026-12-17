"""Deployment audit only. The first request of 128 hash-selected dev sessions has no history dependence."""
import sys
from compare import *
from gemma_data import tokenizer,encode

def audit():
    selected=sorted(episodes(('dev',)),key=lambda ep:digest('compression.731.'+ep[0]['source']+'/'+ep[0]['session']))[:128]
    for group in selected:
        row=group[0]
        yield row,Request(restore(row['state']),row['text'],row['syntax'])

def sheet():
    codec=tokenizer()
    out=[]
    for r,x in audit():
        out.append(dict(scene=asdict(x.session) | dict(pending=x.session.pending or None),text=x.text,
            tokens=encode(codec,x.session,x.text,x.syntax)))
    (WORK/'compression-inputs.json').write_text(json.dumps(out,ensure_ascii=False))

def check():
    sample=list(audit())
    raw=json.loads((WORK/'compression-browser.json').read_text())
    assert len(raw)==len(sample)
    m=Gemma()
    predictions=[]
    for i in range(0,len(sample),32):
        predictions.extend(m.run([x for r,x in sample[i:i+32]]))
    records=[]
    for i,((r,x),a,out) in enumerate(zip(sample,predictions,raw,strict=True)):
        assert x.text==out['text']
        b=verify(x,out['program'])
        goal,_=replay(x.session,r)
        left,right=[record(i,x.session,x.session,goal,y,r)['metrics']['success'] for y in (a,b)]
        records.append(dict(server=left,browser=right,agree=a.raw==b.raw,
            refused=bool(b.error),lost=left and not right,gained=right and not left,ms=out['ms']))
    counts={k:sum(r[k] for r in records) for k in ['server','browser','agree','refused','lost','gained']}
    info=dict(dataset=fingerprint(),first_dev_requests=len(records),counts=counts,
        browser_ms_p50_p95=np.percentile([r['ms'] for r in records],[50,95]).tolist())
    print(info)
    (WORK/'compression-report.json').write_text(json.dumps(info,indent=2)+'\n')

if __name__=='__main__':
    if sys.argv[1]=='prepare':
        sheet()
    elif sys.argv[1]=='measure':
        check()
    else:
        raise ValueError('prepare or measure')
