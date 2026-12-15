"""Validate reusable social phrases. Keep the source text and exact reader circuits."""
import csv,hashlib,json,io,subprocess
from collections import Counter
from mine import ROOT,WORK,bank,norm
from wirevm import decode_nl,parse,serialize,VM,textdata
from wirevm.converse import open_chat

# Imperatives, relational promises, unsupported capabilities, details or specific pets
# can supervise the broader move but are not safe as interchangeable realizations.
EXCLUDE={'practice':{1,2,14,17,21,27,33,35,38,39,40,41,54,64,65,68,77,94,95,101},
         'soda':{1236,2934,257,503,4275,4832,904}}

def build():
    b=open_chat(strategy='toolVSS')
    decoder=decode_nl.load(io.BytesIO(b.surfaces.decoder))
    samples=bank()
    texts=sorted({s for r in samples for s in textdata.sentences(r['text'])})
    read=b.reader.read(texts,jobs=6,chunk=60)
    syntax=dict(zip(texts,read))
    decoded={}
    for t,sop in syntax.items():
        if not sop:
            continue
        out=decoder.decode(sop)[0]
        if out.rstrip('!.?')==t.rstrip('!.?'):
            decoded[t]=t
    records=[]
    seen=set()
    for row in samples:
        t,group=row['text'],row['family']
        if int(row['rank']) in EXCLUDE[row['source']] or norm(t) in seen:
            continue
        seq=textdata.sentences(t)
        if not seq or not all(s in decoded for s in seq):
            continue
        seen.add(norm(t))
        records.append((group,row['source'],row['rank'],' '.join(seq),[syntax[s] for s in seq]))
    report=Counter(row[0] for row in records)
    flat=[(t,sop) for _,_,_,t,seq in records for t,sop in zip(textdata.sentences(t),seq,strict=True)]
    back=b.reader.read([x for x,_ in flat])
    if any(sop!=other for (_,sop),other in zip(flat,back,strict=True)):
        raise ValueError('failed readback')
    stream=''.join(json.dumps(['out',t,sop])+'\n' for t,sop in flat)
    result=subprocess.run(['node','experiments/e9_text/validate.mjs'],input=stream,text=True,capture_output=True,check=True)
    with (ROOT/'phrases.csv').open('w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['group','source','rank','text','circuits'])
        for group,source,rank,text,seq in records:
            writer.writerow([group,source,rank,text,' || '.join(s.replace('\n',' ') for s in seq)])
    print(len(records),dict(report),set(r['family'] for r in samples)-set(report),result.stdout[:150],flush=True)
    (ROOT/'phrase-validation.json').write_text(json.dumps(dict(reader=b.reader.cache_key,accepted=len(records),groups=report,
          native=json.loads(result.stdout),decoder=hashlib.sha256(b.surfaces.decoder).hexdigest()),indent=2)+'\n')


if __name__=='__main__':
    build()
