"""Add synthetic interruptions, retaining the origin of each client turn."""
from traces import *
from itertools import groupby

def original(name):
    with gzip.open(WORK/(name+'.csv.gz'),'rt') as f:
        yield from csv.DictReader(f)

def mixed():
    rng=random.Random(3677)
    speech=[r for r in original('speech') if r['source']=='clinc' and not any(
        key in r['calls'] for key in ('self-name','bye'))]
    for key,rows in groupby(original('varied'),key=lambda r:r['session']):
        rows=list(rows)
        if rng.random()>.6:
            continue
        a=rng.choice(speech)
        gap=rng.randrange(1,len(rows))
        uid=key+'+clinc-'+a['session']
        def make():
            ep=Episode('interruptions',uid,restore(rows[0]['state']).scene)
            for i,r in enumerate(rows):
                if i==gap:
                    ep.turn(a['text'],lambda vm:vm.step(parse(a['calls'])[0]),a['syntax'])
                def play(vm):
                    for call in parse(r['calls']):
                        vm.step(call)
                ep.turn(r['text'],play,r['syntax'])
            return ep
        yield uid,make

if __name__=='__main__':
    output('mixed',mixed())
