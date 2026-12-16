"""A single ordered stream for the three trainers. Verify manifests before serving a sample."""
from itertools import groupby
from traces import *


def specification():
    return json.loads(SPEC.read_text())


def fingerprint():
    return digest(SPEC.read_text())


def episodes(splits=('train','dev')):
    spec=specification()
    for domain,stamp in [('public',spec['public']),*spec['manifests'].items()]:
        space=spec['base']['space'] if domain in spec.get('base',{}).get('domains',[]) else SPACE
        d=space+'/'+domain
        assert digest((Path('dataset')/d/'manifest.csv').read_text())==stamp
        if domain=='public':
            assert [r['wire'] for r in records(d)]==[str(w) for w in PUBLIC]
            continue
        for uid,rows in groupby(records(d),key=lambda r:r['session']):
            episode=list(rows)
            if episode[0]['split'] in splits:
                assert all(int(r['turn'])==i and r['split']==episode[0]['split'] for i,r in enumerate(episode))
                yield episode


def scene_text(s):
    """Public text view. No reader outputs, target, dataset names or answer choices."""
    bits=[]
    for o in s.scene.objects:
        name=o.id+' '+json.dumps(o.label,ensure_ascii=False)
        if o.kind=='edge':
            desc=f'{o.start}->{o.end} {o.style}'
            for key in ('tail','tip','route'):
                v=getattr(o,key)
                if v is not None and v!='':
                    desc+=f' {key} {v}'
        elif o.kind=='group':
            desc='group '+' '.join(o.members)
        else:
            desc=f'{o.shape} {o.size} {o.x},{o.y}'
            if o.width:
                desc+=f' {o.width}x{o.height}'
            if o.font:
                desc+=f' font {o.font}'
        bits.append(name+' '+desc+' '+o.colour+(' fill '+o.background if o.background else ''))
    if s.scene.bars:
        bits.append('bars '+', '.join(k+' '+str(v) for k,v in s.scene.bars))
    if s.focus:
        bits.append('selected '+s.focus)
    if s.pending:
        field,anchor,ids=s.pending
        bits.append('waiting '+field+' '+anchor+' '+' '.join(ids))
    for owner,name,n in s.names:
        bits.append(f'{owner} named {name}')
    bits.append(f'rev {s.scene.revision} undo {len(s.back)} redo {len(s.forward)}')
    if s.last:
        bits.append('last edit '+s.last)
    return '\n'.join(bits)


def prompt(scene,history,text):
    prior=''.join('User '+a+'\nAssistant '+b+'\n' for a,b in history)
    return '<start_of_turn>user\n'+prior+'Board\n'+scene+'\nRequest '+text+'<end_of_turn>\n<start_of_turn>model\n'


def prepared(episode):
    scene=restore(episode[0]['state'])
    history=[]
    for r in episode:
        yield scene,history.copy(),r
        scene,_=replay(scene,r)
        history.append((r['text'],r['response']))
