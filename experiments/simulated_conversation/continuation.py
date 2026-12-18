"""Continue a real training session. Its committed turns are context only."""
from functools import lru_cache
from itertools import groupby
import json
from pathlib import Path
import sys

from curate import Edition, digest, executor_source, held_concepts, held_text, require


@lru_cache(maxsize=1)
def parents(root, number):
    folder=root/f'simulated-conversation-human-open-{number}-v1'
    edition=Edition(folder)
    source=executor_source(edition.info)
    require(source['design']=='open' and source['seed']==f'open-{number}', 'Only original open training sessions')
    rank=[]
    styles={r['session']:json.loads(r['value']) for r in edition.rows('objectives')}
    for sid, stream in groupby(edition.rows('turns'), key=lambda r:r['session']):
        rows=list(stream)
        if any(held_concepts({'calls':r['program']}) or held_text(r['text']) for r in rows):
            continue
        prior=[]
        for i,r in enumerate(rows):
            require(int(r['turn'])==i and (i==0 or r['before']==rows[i-1]['after']), 'Broken parent chain')
            if r['error']:
                require(r['before']==r['after'] and not r['program'], 'Unexpected partial commit')
                continue
            require(r['program'] and r['syntax'] and r['response'],'Missing committed parent evidence')
            prior.append({**{k:r[k] for k in ['text','syntax','response','program']},
                          'after':digest(r['after'].encode())})
        if len(prior)<10:
            continue
        style=styles[sid]
        require('parent' not in style, 'Nested parent session')
        parent=dict(**edition.stamp,session=sid,turns=len(prior),end=prior[-1]['after'])
        brief=json.dumps(dict(**style,parent=parent),ensure_ascii=False,separators=(',',':'))
        # Prioritize existing projects with more material to revisit. The
        # measurement of the actual public input is separate from this ranking.
        objects=sum(line.split(' ',2)[1] in ('draw.node','draw.edge','dialog.claim')
                    for line in rows[-1]['after'].splitlines() if line.startswith('@'))
        rank.append((-objects,-len(prior),sid,dict(family='continued-'+style['interests'],
                    style=brief,prior=prior,nodes=[],entities=[],arrows=[],questions=[])))
    return [r[-1] for r in sorted(rank)]


def goals(root,seed,count):
    flag,number,offset=seed.split('-')
    require(flag=='continue' and number.isdecimal() and offset.isdecimal() and count>0, 'Bad continuation seed')
    pool=parents(root,int(number))
    result=pool[int(offset):int(offset)+count]
    require(len(result)==count,f'Insufficient eligible training parents ({len(pool)})')
    return result


def attach(root,batch,seed):
    if not seed.startswith('continue-'):
        return
    require(batch['edition']['design']=='open','Only open training can continue a session')
    brief=batch['objectives'][0]['value']
    candidates=parents(root,int(seed.split('-')[1]))
    match,=[c for c in candidates if c['style']==brief]
    require(batch['edition']['stamps']==json.loads(brief)['parent']['stamps'],'Different reader or contract')
    batch['prior']=match['prior']


def context_only(source,meta,batch):
    from wirevm.sop import parse
    sid=meta['session']
    for i,old in enumerate(batch.get('prior',[])):
        n=len(parse(old['program']))+1
        # Negative indices distinguish inherited turns from new actor turns.
        yield dict(row=dict(source=source,module='simulated',split='train',session=sid,turn=i,
                            text=old['text'],syntax=old['syntax'],calls=old['program'],
                            expected=old['response'],example='context'),
                   status=dict(source=source,family=meta['family'],session=sid,turn=i-len(batch['prior']),
                               judges={},committed_turn=i,repaired=False,attempted=n,decisions=n,
                               rejected_steps=[],rolled_back_steps=[],reason='inherited'))


if __name__=='__main__':
    root=Path(__file__).resolve().parents[3]/'sop-llm-dataset/dataset/assistant'
    print(json.dumps(goals(root,sys.argv[1],int(sys.argv[2])),ensure_ascii=False))
