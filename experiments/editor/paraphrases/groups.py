"""Form reusable text requests from editor-v2 TRAIN only. Never pass boards or SOP programs to a provider."""
from collections import defaultdict
from gateway import HOME,key,pack
from shared import *

DYNAMIC=re.compile(r'(?<!\w)X[0-9]+(?!\w)')
LABEL=re.compile(r' label=("(?:[^"\\]|\\.)*")')
def replace_values(row,calls):
    text=row['text']
    labels=set()
    if any(v.startswith('obj') for w in calls for _,v in w.refs()):
        labels.update(json.loads(s) for s in LABEL.findall(row['state']))
    for w in calls:
        for _,v in w.refs():
            if v.startswith('literal.'):
                b=re.sub(rb'_([a-f0-9]{2})',lambda m:bytes.fromhex(m[1].decode()),v[8:].encode())
                labels.add(b.decode())
    # Do not alter quantities in open dialogue, where a number can be part of an idiom.
    labels={x for x in labels if x.strip() and x in text and len(x)<=60}
    values=[]
    masked=text
    start=max([int(x[1:]) for x in DYNAMIC.findall(text)]+[0])+1
    if labels:
        expr='|'.join(map(re.escape,sorted(labels,key=lambda x:(-len(x),x))))
        def sub(match):
            if match[0] not in values:values.append(match[0])
            return 'X'+str(start+values.index(match[0]))
        masked=re.sub(r'(?<!\w)(?:'+expr+r')(?!\w)',sub,text)
    params={'X'+str(i+start):v for i,v in enumerate(values)}
    assert render(masked,params)==text
    return masked,params

def render(text,params):
    return DYNAMIC.sub(lambda m:params.get(m[0],m[0]),text)

def group(row):
    calls=parse(row['calls'])
    masked,params=replace_values(row,calls)
    family='chat' if any(w.type=='tool.dialog-reply' for w in calls) else 'editor'
    # A template identifies an utterance, NOT an intended answer.
    return key([family,masked.lower().strip()])[:24],family,masked,params

def inventory():
    if not V2:raise RuntimeError('use WIREVM_EDITOR_VERSION=2')
    counts=Counter()
    unit={}
    sources=defaultdict(set)
    roles=defaultdict(set)
    for ep in episodes(('train',)):
        for row in ep:
            i,f,m,_=group(row)
            counts[i]+=1
            sources[i].add(row['source'])
            roles[i].update(w.type for w in parse(row['calls']))
            unit.setdefault(i,dict(id=i,kind=f,text=m))
    assert sum(counts.values())==specification()['counts']['train.turns']
    data=[]
    for i,g in unit.items():
        data.append(dict(**g,n=counts[i],sources=sorted(sources[i]),tools=sorted(roles[i])))
    data.sort(key=lambda x:(-x['n'],x['id']))
    body=b''.join(pack(r)+b'\n' for r in data)
    (HOME/'groups.jsonl.gz').write_bytes(gzip.compress(body,mtime=0))
    meta=dict(dataset=fingerprint(),groups=len(data),train=sum(counts.values()),sha256=sha256(body).hexdigest(),
              top={str(n):sum(x['n'] for x in data[:n]) for n in (100,500,1000,5000,10000,20000,50000)})
    (HOME/'groups.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(meta)

def groups():
    body=gzip.decompress((HOME/'groups.jsonl.gz').read_bytes())
    meta=json.loads((HOME/'groups.json').read_text())
    assert meta['dataset']==fingerprint() and meta['sha256']==sha256(body).hexdigest()
    return [json.loads(r) for r in body.splitlines()]

if __name__=='__main__':inventory()
