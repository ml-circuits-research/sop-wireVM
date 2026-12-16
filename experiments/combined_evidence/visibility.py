"""Map upper bounds to information accessible locally and to unobserved responses."""
import argparse
from collections import Counter
from multiprocessing import get_context
import json
import torch
from run import q,HERE,STORE,f
from hidden import publish,rows_from
from wirevm.tools.joint_transition import transitions
from probe import observe, match, FLAG, TYPES, category

LEVELS=('offered','same_role','witnessed','state','any_row','public','with_system','method')
FIELDS=('dialogue','turn','exact','same_role','witnessed','state','any_row','public','with_system','method',
        'public_first','transaction','missing','types','errors','first_call')
DIRECT=FLAG['user'] | FLAG['converted_user'] | FLAG['call'] | FLAG['stable']
INDIRECT=FLAG['history'] | FLAG['other']
FINITE=FLAG['enum'] | FLAG['default']
SPEAKER=FLAG['system'] | FLAG['converted_system']


def choices(pair,views,spoken,method,gold):
    core=q.policy.base.policy.dialogue
    machine=core.interpreter
    entries=[d for menu in pair for d in menu.decisions if d.projection.contract.name==method]
    if not entries:
        return (*([0]*9),0,0,0)
    assert len(entries)==2
    if any(d.complete and d.values==gold for d in entries):
        return (*([1]*9),0,0,0)
    c=entries[0].projection.contract
    valid=set(c.required)<=gold.keys()<=set(c.required+c.optional)
    grid={k:{cell.value for d in entries for cell in d.projection.grid[k]} |
           {d.values.get(k) for d in entries} for k in gold}
    missing={k:v for k,v in gold.items() if v not in grid[k]}
    def errors(d):
        values=d.values
        return (int(bool(gold.keys()-values.keys()))+2*int(bool(values.keys()-gold.keys()))+
                4*int(any(gold[k]!=values[k] for k in values.keys()&gold.keys())))
    err=errors(entries[0])+8*errors(entries[1])
    if not missing:
        return (0,*([int(valid)]*6),1,int(valid),0,0,err)
    levels=[int(valid)]*5
    finite_first=int(valid)
    hidden=[]
    for view,d in zip(views,entries,strict=True):
        state,_=machine.context(view)
        hidden.append(observe(view,state,d,q.policy.base.evidence.origin))
    historical=observe(spoken,machine.context(spoken)[0],entries[0],q.policy.base.evidence.origin)
    types=0
    for k,v in missing.items():
        spec=core.sources.fields[c.service][k]
        types |= 1<<TYPES.index(category(spec,v))
        def mask(history):
            return match(*history,k,spec,core.sources.defaults[method].get(k))(v)
        m=mask(hidden[0])|mask(hidden[1])
        assert not m&SPEAKER
        local=bool(m&DIRECT)
        projected=local or bool(m&INDIRECT)
        row=projected or bool(m&FLAG['any_row'])
        public=row or bool(m&FINITE)
        finite_first &= int(projected or bool(m&FINITE))
        full=public or bool(mask(historical)&SPEAKER)
        levels=[a&int(b) for a,b in zip(levels,(local,projected,row,public,full),strict=True)]
    return (0,0,*levels,1,finite_first,len(missing),types,err)


@torch.inference_mode()
def inspect(uid):
    history=[]
    spoken=[]
    out=[]
    for j,(text,obs) in enumerate(q.ds[uid]):
        if j%2==0:
            history.append((text,q.syntax[text],None))
            spoken.append(history[-1])
            continue
        if obs:
            name,args,_=obs
            initial=transitions(q.policy,history)
            edits=f.table.episode(history)
            alt=f.table.alternate(history,edits,f.syntax.__getitem__)
            second=initial if history==alt else transitions(q.policy,history,binding_view=alt)
            details=choices((initial,second),(history,alt),spoken,name,args)
            out.append((uid,j-1,*details[:9],int(q.methods[name].transactional),*details[9:],int(not out)))
        history.append(('',None,obs))
        spoken.append((text,q.syntax[text],obs))
    return out


def report(split,rows):
    from itertools import groupby
    paths=Counter()
    several=Counter()
    first=Counter()
    slices=Counter()
    targets=Counter()
    previous=q.load(HERE/'reach.json')[split]
    columns=FIELDS[2:11]
    for uid,series in groupby(rows,key=lambda a:a['dialogue']):
        calls=list(series)
        assert all([r[k] for k in columns[:8]]==sorted(r[k] for k in columns[:8]) for r in calls)
        for k in columns:
            value=int(all(r[k] for r in calls))
            paths[k]+=value
            if len(calls)>1:
                several[k]+=value
        row=next((r for r in calls if not r['exact']),None)
        if row is None:
            first['finished']+=1
        elif not row['method']:
            first['method_absent']+=1
        else:
            key=next(k for k in columns[:8] if row[k])
            first[key]+=1
            slices['opening' if row['first_call'] else 'subsequent']+=1
            slices['transactional' if row['transaction'] else 'lookup']+=1
            for j,k in enumerate(TYPES):
                targets[k]+=int(bool(row['types']&(1<<j)))
            targets['invalid_or_extra_only']+=int(not row['missing'] and not row['same_role'])
    assert paths['exact']==previous['union'] and several['exact']==previous['multiple']
    assert first['method_absent']==previous['method_absent'] and sum(first.values())==previous['n']
    return dict(calls=len(rows),paths=paths,multiple=several,first=first,where=slices,missing_types=targets)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    check=parser.parse_args().verify
    path=HERE/'visibility.json'
    result=dict(design=q.sha((HERE/'visibility.md').read_bytes()))
    torch.set_num_threads(1)
    for split in ('dev','test'):
        tag='observable-arguments-'+split
        if check:
            digest=q.load(path)[split]['manifest']
        else:
            f.setup(split)
            with get_context('fork').Pool(14) as pool:
                raw=[r for group in pool.imap(inspect,q.ds,chunksize=6) for r in group]
            assert all(len(r)==len(FIELDS) for r in raw)
            rows=[dict(zip(FIELDS,r)) for r in raw]
            report(split,rows)
            digest=publish('toolVSS/'+tag+'-v1',FIELDS,raw)
        rows=rows_from(tag,digest,FIELDS)
        if not check:
            assert raw==[tuple(r[k] for k in FIELDS) for r in rows]
        result[split]=dict(report(split,rows),manifest=digest)
        print(split,result[split],flush=True)
    if check:
        assert result==q.load(path)
    else:
        path.write_text(json.dumps(result,indent=2)+'\n')
