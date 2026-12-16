"""Replace the two legacy name actions. Preserve every old request and board."""
from shared import *
from wirevm.teach.contracts import execute
from multiprocessing import Pool
import sys

COLUMNS=[*HEADER,'input','example']
BASE=HERE/'varied/dataset.json'


def source():
    for f in [WORK.parent/'varied/stream.csv.gz',WORK/'prior-test.csv.gz']:
        h=sha256()
        with gzip.open(f,'rb') as stream:
            def lines():
                for raw in stream:
                    h.update(raw)
                    yield raw.decode()
            group=[]
            for r in csv.DictReader(lines(),fieldnames=COLUMNS):
                if r['turn']=='0' and group:
                    yield group
                    group=[]
                group.append(r)
            if group:yield group
        if f.name=='stream.csv.gz':assert h.hexdigest()==json.loads(BASE.read_text())['training']['stream']


def store(row,vm):
    if not 1<=len(vm.trace)<=12:raise ValueError('empty or oversized plan')
    calls=single(vm.trace)
    after=close(vm)
    row.update(calls=calls,trace=single(vm.events),state=single(vm.state),response=vm.response,
               state_sha256=hash_scene(after),svg_sha256=digest(vm.svg) if vm.svg else '',
               input=single(vm.messages))
    return after


def migrate(group):
    s=restore(group[0]['state'])
    for r in group:
        vm=s.begin(r['syntax'],svg_version=2 if r['source'].startswith('studio-') else 1)
        old=r['calls']
        if 'tool.dialog-name ' in old or 'tool.dialog-recall ' in old:
            for call in parse(old):
                who=call.get('owner')
                if who in ('p.user','p.assistant'):
                    key='party.'+who[2:]
                else:
                    role=vm.unpack(who).lower()
                    category='animal' if role in ANIMALS else 'person'
                    key,=do(vm,'dialog-relate',parent='party.user',role=who,kind='kind.'+category)
                slot,=do(vm,'dialog-field',subject=key,field='field.name')
                if call.type=='tool.dialog-name':
                    do(vm,'dialog-write',address=slot,value=call.get('name'))
                else:
                    assert call.type=='tool.dialog-recall'
                    result,=do(vm,'dialog-read',address=slot)
                    do(vm,'dialog-report',finding=result)
        else:execute(vm,parse(old))
        svg=r['svg_sha256']
        s=store(r,vm)
        assert r['svg_sha256']==svg
    return group


def convert(batch):
    total=0
    buffer=io.StringIO()
    out=csv.writer(buffer,lineterminator='\n')
    for group in batch:
        if any('tool.dialog-name ' in r['calls'] or 'tool.dialog-recall ' in r['calls'] for r in group):
            migrate(group)
            total+=len(group)
        out.writerows([[r[k] for k in COLUMNS] for r in group])
    return buffer.getvalue().encode(),total


def batches():
    block=[]
    for group in source():
        block.append(group)
        if len(block)>=256:
            yield block
            block=[]
    if block:yield block


ANIMALS=next(set(r['train'].split()) for r in csv.DictReader((HERE/'dialogue/relations.csv').open()) if r['category']=='animal')

if __name__=='__main__':
    assert DIALOGUE
    rows=changed=0
    h=sha256()
    with gzip.open(WORK/'prior.partial','wb',compresslevel=1) as f,Pool(8) as pool:
        for i,(payload,n) in enumerate(pool.imap(convert,batches())):
            rows+=payload.count(b'\n')
            changed+=n
            h.update(payload)
            f.write(payload)
            if i%200==0:print(rows,changed,flush=True)
    assert rows==447841+40425+12328+13213
    (WORK/'prior.partial').replace(WORK/'prior.csv.gz')
    print(rows,changed,h.hexdigest())
