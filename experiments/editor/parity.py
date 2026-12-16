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
    for episode in sample():
        s=restore(episode[0]['state'])
        history=()
        for row in episode:
            x=Request(s,row['text'],row['syntax'],history)
            after,vm=replay(s,row)
            fixture=dict(before=scene(s),initial=asdict(s.initial),previous=[vars(w) for w in s.previous],
                index=s.index,back=[[asdict(a),b] for a,b in s.back],forward=[[asdict(a),b] for a,b in s.forward],
                text=x.text,input=[serialize(parse(a)) for a in x.syntax.split(' || ')],gold=row['calls'],
                response=row['response'],expected=scene(after),prompt=prompt(scene_text(s),history,x.text),history=history)
            fixtures.append((x,fixture))
            s=after
            history+=((x.text,row['response']),)
    for mode in ([] if '--replay' in sys.argv else ['toolVSS','wireVSS']):
        _,weights=quantize(mode)
        m=Wires(mode,weights=weights)
        for i in range(0,len(fixtures),48):
            batch=fixtures[i:i+48]
            for y,(_,f) in zip(m.run([x for x,f in batch]),batch,strict=True):
                f[mode]=dict(program=single(y.calls),refused=bool(y.error),after=scene(y.session),response=y.response)
    (WORK/('replay.json' if '--replay' in sys.argv else 'parity.json')).write_bytes(packed([f for _,f in fixtures]))
    print('turns',len(fixtures))

if __name__=='__main__':
    examples()
