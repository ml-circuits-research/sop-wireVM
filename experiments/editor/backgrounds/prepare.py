"""Training only. Intervene on the board, with byte-identical language, calls, effects and targets."""
from shared import *
from publish import publish
from multiprocessing import get_context
from itertools import islice
import sys

PARENT=HERE/'references/dataset.json'
MODULE='assistant/editor-board-context-v1'
COLUMNS=['source','session','old_state_sha256','initial_state','turns']
PATTERN=re.compile(r' draw.view object=\$obj\d+ revision=\$rev label="([A-Za-z][A-Za-z0-9]{1,19})" colour="([a-z]+)"')


def parent():
    return dialogue_stream(json.loads(PARENT.read_text()),('train','dev','test'),WORK.parent/'reference-dialogue')


def eligible(ep):
    return (ep[0]['split']=='train' and all(r['example']!='context' and 'tool.dialog-' in r['calls']
           and 'tool.draw-' not in r['calls'] for r in ep))


def pool():
    labels=Counter()
    shades=Counter()
    for ep in islice((ep for ep in parent() if ep[0]['split']=='train'),20000):
        for label,colour in PATTERN.findall(ep[0]['state']):
            labels[label]+=1
            shades[colour]+=1
    # Use common training labels, without case collisions. No test boards are consulted.
    names=list({name.casefold():name for name,count in labels.items() if count>=20}.values())
    assert len(names)>=8 and len(shades)>1,(len(names),shades)
    return sorted(names),sorted(shades)


def repack(item):
    ep,override=item
    if override is None:return ep,None
    first=ep[0]
    if isinstance(override,int):
        rng=random.Random(override)
        nodes=[(name,rng.choice(SHADES)) for name in rng.sample(NAMES,rng.randrange(9))]
        s=Session.start(Canvas.initial(nodes))
    else:
        s=restore(override['initial_state'])
    initial=single(context(s))
    info=[first['source'],first['session'],digest(first['state']),initial,str(len(ep))]
    if isinstance(override,dict):assert info==[override[k] for k in COLUMNS]
    for r in ep:
        vm=s.begin(r['syntax'])
        for w in parse(r['calls']):
            assert w.type.startswith('tool.dialog-')
            vm.step(w)
        s=close(vm)
        assert not vm.svg and not r['svg_sha256']
        assert single(vm.messages)==r['input'] and single(vm.events)==r['trace'] and vm.response==r['response']
        r['state']=single(vm.state)
        r['state_sha256']=hash_scene(s)
    return ep,info


def batches(rows):
    # Avoid interprocess serialization of long stretches of unchanged data.
    part=[]
    for ep,info in rows:
        part.append((ep,info))
        if len(part)==100:
            yield part
            part=[]
    if part:yield part


def work(batch):
    return [repack(x) for x in batch]


def main(rebuild):
    global NAMES,SHADES
    meta=json.loads(PARENT.read_text())
    if rebuild:
        overlay=iter(records(MODULE))
        assert digest((Path('dataset')/MODULE/'manifest.csv').read_text())==specification()['backgrounds']['manifest']
    else:
        NAMES,SHADES=pool()
        print('training pool',len(NAMES),'labels',len(SHADES),'colours',flush=True)
    def jobs():
        rng=random.Random('wirevm-independent-backgrounds-v1')
        for ep in parent():
            override=None
            if eligible(ep):
                override=next(overlay) if rebuild else rng.getrandbits(64)
            yield ep,override
        if rebuild:assert next(overlay,None) is None
    additions=[]
    sizes=Counter()
    changes=Counter()
    h=sha256()
    temp=WORK/'backgrounds.partial'
    with gzip.open(temp,'wb',compresslevel=1) as stream,get_context('fork').Pool(8) as workers:
        buf=io.StringIO(newline='')
        writer=csv.DictWriter(buf,fieldnames=meta['training']['columns'],lineterminator='\n')
        for i,batch in enumerate(workers.imap(work,batches(jobs()))):
            for ep,info in batch:
                if info:
                    additions.append(info)
                    sizes[str(info[3].count(' draw.node '))]+=1
                    changes[ep[0]['source']]+=len(ep)
                writer.writerows(ep)
            data=buf.getvalue().encode()
            h.update(data)
            stream.write(data)
            buf.seek(0)
            buf.truncate()
            if i%500==0:print(i,len(additions),sum(changes.values()),flush=True)
    seal=publish(MODULE,COLUMNS,additions)
    meta['training'].update(reference_parent=digest(PARENT.read_text()),stream=h.hexdigest())
    meta['backgrounds']=dict(space=MODULE,manifest=seal,sessions=len(additions),turns=sum(changes.values()),
                           by_source=changes,by_size=sizes)
    text=json.dumps(meta,sort_keys=True,indent=2)+'\n'
    if SPEC.exists() or rebuild:assert SPEC.read_text()==text
    else:SPEC.write_text(text)
    temp.replace(WORK/'stream.csv.gz')
    print(meta['backgrounds'],h.hexdigest(),flush=True)


if __name__=='__main__':
    assert BACKGROUNDS
    main('--rebuild' in sys.argv)
