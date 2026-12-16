"""Derive a training-only replacement. Keep the original v2 reproduction and all evaluation rows frozen."""
import random
from multiprocessing import get_context
from collections import Counter, defaultdict
from revision import board,command,examples,validate,publish
from shared import (SPACE, SPEC, V2, HEADER, Episode, digest, fingerprint, json, parse, records, replace, single,
                    specification, Path)

DOMAIN='studio-connections'
MODULE='assistant/editor-connection-order-v1'


def adjust(pair):
    case,old=pair
    (text,op,source,destination,*args),=case.turns
    assert case.split==old['split']=='train' and old['text']==text and old['turn']=='0'
    # The two requests about one board must still see the same scene.
    uid=case.uid.rsplit('-',1)[0]
    physical=list(case.scene[5:])
    order=list(physical)
    random.Random('visual/'+uid).shuffle(physical)
    random.Random('edges/'+uid).shuffle(order)
    scene=board(replace(case,scene=case.scene[:5]+tuple(physical)),edge_order=order)
    episode=Episode(DOMAIN,case.uid,scene)
    vm=episode.turn(text,lambda v:command(v,op,source,destination,*args),syntax=old['syntax'])
    row,=episode.rows
    row.update(split='train',input=single(vm.messages))
    assert all(row[k]==old[k] for k in ('source','session','turn','text','syntax'))
    edges=[o for o in scene.objects if o.kind=='edge']
    call,=parse(row['calls'])
    obj=call.get('target') or call.get('edge')
    edge=next(e for e in edges if e.id==obj)
    assert (scene.get(edge.start).label,scene.get(edge.end).label)==(source,destination)
    oldcall,=parse(old['calls'])
    before=oldcall.get('target') or oldcall.get('edge')
    assert call.type==oldcall.type
    return row,op,before,obj,physical.index(destination)+1


def build():
    assert V2
    base=SPACE+'/'+DOMAIN
    assert digest((Path('dataset')/base/'manifest.csv').read_text())==specification()['manifests'][DOMAIN]
    training={r['session']:r for r in records(base) if r['split']=='train'}
    assert len(training)==specification()['by_source'][DOMAIN]['train']
    pairs=[(c,training.pop(c.uid)) for c in examples() if c.domain=='connections' and c.split=='train'
           and c.uid in training]
    assert pairs and not training
    old,after,visual=Counter(),Counter(),Counter()
    by_action=defaultdict(Counter)
    cross=Counter()
    rows=[]
    with get_context('fork').Pool(8) as pool:
        for row,op,prev,obj,place in pool.imap(adjust,pairs,chunksize=64):
            old[prev]+=1
            after[obj]+=1
            visual[place]+=1
            by_action[op][obj]+=1
            cross[f'{obj} / {place}']+=1
            rows.append(row)
    assert len(after)==3 and len(cross)==9
    assert all(set(v)==set(after) for v in by_action.values())
    print('train',len(rows),'previous',old,'replacement',after,'visual',visual,flush=True)
    replayed=validate([[r] for r in rows])
    header=[*HEADER,'input']
    stamp=publish(MODULE,header,[[r[k] for k in header] for r in rows])
    assert list(records(MODULE))==rows
    out=dict(base=fingerprint(),module=MODULE,manifest=stamp,source=DOMAIN,split='train',
             replacement_rows=len(rows),before=old,after=after,by_action=by_action,
             visual_position=visual,joint=cross,replayed=replayed)
    (SPEC.parent/'comparison'/'connection-order.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
    print(replayed,flush=True)


if __name__=='__main__':build()
