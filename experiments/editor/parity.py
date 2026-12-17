"""Independent fixtures for the JS VM and quantized networks. Keep inputs outside the distribution."""
from distribute import *
from wirevm.sop import serialize
from wirevm.tools.editor_policy import HOST
from wirevm.tools.editor import ALLOWED

def scene(s):
    return dict(scene=asdict(s.scene),focus=s.focus,pending=s.pending or None,names=s.names,
                **({'world':asdict(s.world)} if DIALOGUE else {}),
                last=s.last,undo=len(s.back),redo=len(s.forward))

def sample():
    if '--people' in sys.argv:
        from itertools import groupby
        meta=json.loads((HERE/'references/people.json').read_text())
        assert digest((Path('dataset')/meta['module']/'manifest.csv').read_text())==meta['manifest']
        return [list(ep) for _,ep in groupby(records(meta['module']),key=lambda r:r['session'])]
    # Take two examples of each tool and a random dev sample. Include complete sessions.
    hits=Counter()
    chosen=[]
    for episode in episodes(('dev',)):
        ops={w.type for row in episode for w in parse(row['calls'])}
        if min(hits[k] for k in ops)<2 or int(digest(episode[0]['session'])[:8],16)%64==0:
            hits.update(ops)
            chosen.append(episode)
    if ALLOWED-HOST-hits.keys():
        for episode in episodes(('train',)):
            ops={w.type for row in episode for w in parse(row['calls'])}
            if ops-hits.keys():
                hits.update(ops)
                chosen.append(episode)
            if not ALLOWED-HOST-hits.keys():
                break
    print('cases',len(chosen),'tools',len(hits),'not seen',ALLOWED-HOST-hits.keys())
    return chosen

def examples():
    fixtures=[]
    people='--people' in sys.argv
    if people:
        import zipfile
        from types import MappingProxyType
        with zipfile.ZipFile(WORK/'typed'/'catalog.zip') as archive:
            types=MappingProxyType(json.loads(archive.read('catalog.json'))['book']['talk-role-types'])
    for episode in sample():
        s=initial_state(episode[0])
        if people:s=replace(s,role_types=types)
        for row in episode:
            x=Request(s,row['text'],row['syntax'])
            after,current=live_step(s,row)
            fixture=dict(beforeSOP=s.dump(),afterSOP=after.dump(),trace=current['trace'],
                before=scene(s),initial=asdict(s.initial),
                index=s.index,back=[[asdict(a),b] for a,b in s.back],forward=[[asdict(a),b] for a,b in s.forward],
                text=x.text,input=[serialize(parse(a)) for a in x.syntax.split(' || ')],gold=row['calls'],
                response=current['response'],expected=scene(after),prompt=prompt(scene_text(s),x.text))
            fixtures.append((x,fixture))
            s=after
    for mode in ([] if '--replay' in sys.argv else ['toolVSS','wireVSS']):
        _,weights=quantize(mode)
        m=Wires(mode,weights=weights)
        for i in range(0,len(fixtures),48):
            batch=fixtures[i:i+48]
            for y,(_,f) in zip(m.run([x for x,f in batch]),batch,strict=True):
                f[mode]=dict(program=single(y.calls),refused=bool(y.error),after=scene(y.session),response=y.response)
    (WORK/('people-parity.json' if people else 'replay.json' if '--replay' in sys.argv else 'parity.json')).write_bytes(packed([f for _,f in fixtures]))
    print('turns',len(fixtures))

if __name__=='__main__':
    examples()
