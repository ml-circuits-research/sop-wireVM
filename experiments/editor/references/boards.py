"""Hold conversations, syntax, reference tools and weights fixed. Only the unrelated board changes."""
from collections import defaultdict
from itertools import groupby
from people import MODULE,META,situations,WithTypes,build
from sessions import board
from compare import (SPEC,WORK,CIRCUITS,Session,Canvas,initial_state,live_step,records,digest,run,totals,Gemma,Wires,fingerprint,REFERENCES)
from wirevm.tools.role_types import wordnet_root, from_wordnet
import json,os,sys
from pathlib import Path

DEMO=[('Client','blue'),('API','teal'),('Cache','orange')]


def contexts():
    meta=json.loads(META.read_text())
    assert digest((Path('dataset')/MODULE/'manifest.csv').read_text())==meta['manifest']
    groups=[list(ep) for _,ep in groupby(records(MODULE),key=lambda r:r['session'])]
    build.syntax={r['text']:r['syntax'] for ep in groups for r in ep}
    assert len(groups)==meta['sessions'] and len(build.syntax)==meta['texts']
    yield 'original',groups
    for name,init in [('first-three',lambda uid:board(uid)[:3]),('demo',lambda uid:DEMO),('empty',lambda uid:[])]:
        episodes=[]
        for case,original in zip(situations(),groups,strict=True):
            if CIRCUITS:
                # Vary the initial board only. A retired trace is not an annotation.
                start=Session.start(Canvas.initial(init(case[2]))).dump()
                episodes.append([dict(original[0],initial_world=start),*original[1:]])
                continue
            ep=[dict(zip(build.FIELDS,values,strict=True)) for values in build.run(case,initial=init(case[2]))]
            for before,after in zip(original,ep,strict=True):
                assert all(before[k]==after[k] for k in ('session','source','turn','text','syntax','calls','response','trace'))
            episodes.append(ep)
        yield name,episodes


def measure(mode,boards,types):
    policy=Gemma() if mode=='toolLLM' else Wires(mode,'cuda')
    if not CIRCUITS:policy=WithTypes(policy,types)
    out=dict(dataset=fingerprint(),model=mode,panel=json.loads(META.read_text())['manifest'],
             lexicon=digest(json.dumps(dict(types),sort_keys=True)),boards={})
    base=None
    for name,groups in boards:
        rows,_=run(policy,'test',64 if mode=='toolLLM' else 96,paired_groups=groups)
        if base is None:base=rows
        assert [(r['session'],r['turn']) for r in base]==[(r['session'],r['turn']) for r in rows]
        segments=defaultdict(list)
        for r in rows:
            segments[r['source']].append(r)
            if r['turn']=='0':segments['first'].append(r)
        table={k:totals(v) for k,v in segments.items()}
        if name=='original':
            previous=json.loads((SPEC.parent/'comparison'/(mode+'-people.json')).read_text())
            assert all(table[k]==previous['catalog' if CIRCUITS else 'lexicon'][k] for k in ('single','absent','ambiguous'))
        answered=[(x,y) for x,y in zip(base,rows) if 'resolve_grounded' in x['metrics']]
        assert len(answered)==len(groups)
        out['boards'][name]=dict(counts=table,
            first_changed=sum(a['program']!=b['program'] for a,b in zip(base,rows) if a['turn']=='0'),
            first_social=sum('tool.dialog-reply ' in r['program'] for r in segments['first']),
            answer_lost=sum(x['metrics']['resolve_grounded'] and not y['metrics']['resolve_grounded'] for x,y in answered),
            answer_gained=sum(y['metrics']['resolve_grounded'] and not x['metrics']['resolve_grounded'] for x,y in answered),
            unrequested_edits=totals(rows)['unexpected_drawing'])
        (WORK/(mode+'-board-'+name+'.json')).write_text(json.dumps(rows,ensure_ascii=False))
        print(mode,name,table['single']['resolve_grounded'],table['ambiguous']['resolve_grounded'],
              'first social',out['boards'][name]['first_social'],flush=True)
    (SPEC.parent/'comparison'/(mode+'-boards.json')).write_text(json.dumps(out,indent=2)+'\n')


def verify(boards):
    # Compare the new executable traces with one another. Hold the programs and
    # expected replies fixed and check that each drawing really stays untouched.
    reference=None
    for name,groups in boards:
        result=[]
        for group in groups:
            s=initial_state(group[0])
            for row in group:
                after,current=live_step(s,row)
                if s.scene!=after.scene or s.focus!=after.focus:
                    raise ValueError('Unrequested drawing edit')
                result.append([row['session'],row['turn'],row['calls'],current['trace'],current['response']])
                s=after
        if reference is None:reference=result
        if result!=reference:raise ValueError('Reference changed with board '+name)
        print(name,len(groups),len(result),'supplied operations reproduced')


if __name__=='__main__':
    assert REFERENCES
    types=from_wordnet(wordnet_root())
    boards=list(contexts())
    if CIRCUITS:verify(boards)
    for mode in sys.argv[1:]:measure(mode,boards,types)
