"""Paired counts. Source traces and all full worlds stay outside git."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import chain
from pathlib import Path
import csv
import gzip
import json
import os
import sys

def outcomes(rows):
    """First dimension is the published autonomous outcome. Second resets the entry state."""
    pairs=Counter((r['observed']['ok'],r['corrected']['ok']) for r in rows)
    own_only,reset_only,both,neither=(pairs[k] for k in ((True,False),(False,True),(True,True),(False,False)))
    return dict(n=len(rows),own=both+own_only,reset=both+reset_only,
                both=both,reset_only=reset_only,own_only=own_only,neither=neither)

def partition(groups):
    by=defaultdict(list)
    sessions=Counter()
    for group in groups:
        was_exact=True
        for i,r in enumerate(group):
            changed=bool(r['delta'])
            assert changed!=was_exact,'entry and preceding committed effect differ'
            was_exact=r['observed']['stateEqual']
            by['all'].append(r)
            by['continuation' if i else 'first'].append(r)
            by['different' if changed else 'equal'].append(r)
            by['turn '+str(i+1)].append(r)
            domain=r['domain']
            by[domain].append(r)
            if domain!='supplement':by['ordinary'].append(r)
            if i:by[domain+' continuation'].append(r)
            if changed:by[domain+' different'].append(r)
            if r['target']:by[r['target']['type']].append(r)
        if len(group)<2:continue
        sessions['multi']+=1
        for side in ('observed','corrected'):
            if all(r[side]['ok'] for r in group):sessions[side+'_all']+=1
        post=[r['observed']['stateEqual'] for r in group]
        if not all(post):
            sessions['different_after_turn']+=1
            if post[-1]:sessions['different_but_exact_at_end']+=1
            if not all(post[:-1]):sessions['different_before_later_turn']+=1
            if any(not a and b for a,b in zip(post,post[1:])):sessions['ever_restored']+=1
    return by,sessions

def directional_changes(rows):
    # Strict differences can come solely from previously committed effects.
    # Require both programs to equal the target before claiming the same calls.
    groups={}
    for key in ('observed','corrected'):
        changes=[r for r in rows if r[key]['ok'] and r['observed']['ok']!=r['corrected']['ok']]
        same_answer=[r for r in changes if r['observed']['answer']==r['corrected']['answer']]
        matching=lambda r:r['observed']['sameProgram'] and r['corrected']['sameProgram']
        groups[key+'_only']=dict(
            n=len(changes),same_answer=len(same_answer),both_programs_exact=sum(map(matching,changes)),
            both_programs_exact_and_same_answer=sum(map(matching,same_answer)),
            first_call_changed=sum(r['observed'].get('first')!=r['corrected'].get('first') for r in changes))
    return groups

def persistence(rows):
    assert all(r['delta'] and r.get('referenceOnOwn') for r in rows)
    n=len(rows)
    restored=sum(r['observed']['stateEqual'] for r in rows)
    return dict(n=n,restored=restored,persisted=n-restored,
        own_exact_text=sum(r['observed']['answer']==r['expected'] for r in rows),
        own_same_program=sum(r['observed']['sameProgram'] for r in rows),
        reset_program_on_own=dict(
            accepted=sum(not r['referenceOnOwn']['error'] for r in rows),
            exact_text=sum(r['referenceOnOwn']['responseEqual'] for r in rows),
            strict=sum(r['referenceOnOwn']['ok'] for r in rows)),
        component_differences=Counter(k for r in rows for k in r['delta']))

def picks(rows):
    counts=outcomes(rows)
    for side,key in [('correct','corrected'),('self','observed')]:
        candidates=[r['pick'][side] for r in rows]
        c=dict(type_legal=sum(q['pointer'] for q in candidates),
               open=sum(q['open'] for q in candidates),
               open_and_all_shown=sum(q['visible'] for q in candidates),
               counts_of_candidates=Counter(q['size'] for q in candidates),
               executable=sum(bool(q.get('resolved')) for q in candidates),
               executable_matching_field=sum(bool(q.get('resolved')) and q['field']==r['pick']['correct']['field']
                                             for q,r in zip(candidates,rows,strict=True)),
               reason_if_rejected=Counter(q['error'] for q in candidates if q.get('error')),
               predicted_pick=sum((r[key].get('first') or {}).get('type')=='tool.dialog-pick' for r in rows),
               predicted_correct_choice=sum(r[key].get('first')==r['target'] for r in rows),
               same_answer=sum(r[key]['answer']==r['expected'] for r in rows))
        counts[side]=c
    counts['different_entry']=sum(bool(r['delta']) for r in rows)
    counts['different_reference_program_exact_answer']=sum(bool(r['delta']) and r['referenceOnOwn']['responseEqual'] for r in rows)
    counts['predicted_on_own_when_executable']=outcomes([r for r in rows if r['pick']['self'].get('resolved')])
    return counts

def contexts(group):
    for i,r in enumerate(group):
        if 'pick' in r:
            yield r,any(p['target'] and p['target']['type'].startswith('tool.draw-') for p in group[:i])

def first_call(prior):
    # Describe the first call only. The entire plan need not diverge here.
    want=prior['target']
    got=prior['observed'].get('first')
    if not got:return 'no call'
    if got['type']!=want['type']:return 'different operation'
    keys=sorted(k for k,v in want['args'].items() if got['args'].get(k)!=v)
    return '+'.join(keys) if keys else 'identical first call'

def path_to_pick(groups):
    count=Counter()
    first_effect=Counter()
    first_move=Counter()
    previous=[]
    for group in groups:
        for i,r in enumerate(group):
            if 'pick' not in r:continue
            prior=group[:i]
            different=next((j for j,p in enumerate(prior) if not p['observed']['stateEqual']),None)
            if different is not None:
                count['different_before_pick_at_least_once']+=1
                first_effect[different+1]+=1
                x=prior[different]
                key=x['target']['type'] if x['target'] else 'no target'
                first_move[key+' / '+first_call(x)]+=1
            clarification=next((p for p in reversed(prior) if p['target'] and p['target']['type']=='tool.dialog-resolve'),None)
            if clarification:
                previous.append(clarification)
                count['resolve_before_pick']+=1
                for k in ('corrected','observed'):
                    if clarification[k]['answer']==clarification['expected']:
                        count[k+'_resolve_same_text']+=1
            if any(p['target'] and p['target']['type'].startswith('tool.draw-') for p in prior):
                count['drawing_before_pick']+=1
    return dict(counts=count,first_post_state_difference_at_turn=first_effect,
                first_call_mismatches_on_that_turn=first_move,preceding_resolve=outcomes(previous))

def example(group,i):
    r=group[i]
    def describe(x):
        return {k:x[k] for k in ('text','expected','delta')}|{'own':x['observed']['answer'] or x['observed']['error'],
          'reset':x['corrected']['answer'] or x['corrected']['error']}
    return dict(source=r['source'],session=r['session'],turn=r['turn'],
        previous=[describe(x) for x in group[max(0,i-(5 if 'pick' in r else 2)):i]],current=describe(r))

def report(groups,split):
    rows=list(chain.from_iterable(groups))
    samples={}
    def record(key,g,i):
        if key not in samples:samples[key]=example(g,i)
    for g in groups:
        for i,x in enumerate(g):
            if 'pick' in x:
                q=x['pick']['self']
                if not q['open']:record('no_open_question',g,i)
                elif not q.get('resolved'):record('choice_cannot_resolve',g,i)
                elif not x['observed']['ok']:record('valid_choice_missed',g,i)
            if split=='dev':
                a,b=x['observed'],x['corrected']
                if a['ok']!=b['ok']:record(x['domain']+(' own only' if a['ok'] else ' reset only'),g,i)
                if x['delta'] and a['stateEqual']:record('restored',g,i)
                if x['delta'] and a['sameProgram'] and not a['error'] and a['answer']==x['expected'] and not a['ok']:
                    record('same program and text, wrong state',g,i)
    cases=[entry for g in groups for entry in contexts(g)]
    answer={'pick':picks([x for x,_ in cases]),'path_to_pick':path_to_pick(groups),'examples':samples}
    for flag,name in [(False,'no_drawing'),(True,'drawing_earlier')]:
        answer['pick_'+name]=picks([r for r,drawing in cases if flag==drawing])
    if split=='dev':
        by,sessions=partition(groups)
        answer['outcomes']={key:outcomes(chunk) for key,chunk in by.items()}
        answer['sessions']=sessions
        answer['directional_changes']=directional_changes(rows)
        answer['persistence']=persistence(by['different'])
        answer['exact_entry_program_changed']=sum(x['observed']['sameProgram']!=x['corrected']['sameProgram'] for x in by['equal'])
        assert answer['outcomes']['first']['reset_only']==answer['outcomes']['first']['own_only']==0
    return answer

def write_pick_audit(path,groups):
    # Identifiers and observations only. The test text and labels remain in
    # the original data. Each row corresponds to one scored selection.
    common=['source','session','turn','first_changed_turn','first_call_mismatch']
    signals=['pointer_legal','open','candidate_count','all_visible','choice_accepted',
             'predicted_pick','correct_first_call','strict']
    with path.open('w',newline='') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow(common+[prefix+'_'+key for prefix in ('own','reset') for key in signals])
        for group in groups:
            j=next(i for i,r in enumerate(group) if 'pick' in r)
            k=next((i for i in range(j) if not group[i]['observed']['stateEqual']),None)
            r=group[j]
            row=[r['source'],r['session'],r['turn'],k+1 if k is not None else '',
                 first_call(group[k]) if k is not None else '']
            for side,entry in [('observed','self'),('corrected','correct')]:
                q,a=r['pick'][entry],r[side]
                first=a.get('first') or {}
                row.extend(int(v) for v in (q['pointer'],q['open'],q['size'],q['visible'],
                    bool(q.get('resolved')),first.get('type')=='tool.dialog-pick',
                    first==r['target'],a['ok']))
            out.writerow(row)

def publish(root,mode,split):
    f=root/'turn-audit'/(mode+'-'+split+'.jsonl')
    meta=json.loads(f.with_suffix('.jsonl.meta').read_bytes())
    raw=f.read_bytes()
    assert sha256(raw).hexdigest()==meta.pop('output')
    groups=[json.loads(line) for line in raw.splitlines()]
    assert len(groups)==meta['sessions']
    rows=list(chain.from_iterable(groups))
    assert len(rows)==meta['count']
    assert len({(r['source'],r['session'],r['turn']) for r in rows})==len(rows)
    assert meta['picks']==sum('pick' in r for r in rows)
    assert (meta['split'],meta['mode'])==(split,mode)
    raw_input=(root/'turn-audit'/(split+'.jsonl.gz')).read_bytes()
    assert meta.pop('input')==sha256(raw_input).hexdigest()
    meta['input_jsonl_sha256']=sha256(gzip.decompress(raw_input)).hexdigest()
    if split=='dev':
        prior=(root/(mode+'-own.jsonl')).read_bytes()
        assert meta['log']==sha256(prior).hexdigest()
        # Prior traces include host-dependent elapsed times. Publish a
        # comparison hash excluding only the measured wall clock.
        signature=sha256()
        for line in prior.splitlines():
            record=json.loads(line)
            record.pop('elapsed')
            signature.update(json.dumps(record,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()+b'\n')
        meta['own_without_elapsed_sha256']=signature.hexdigest()
        assert len(rows)==20604 and meta['picks']==96
    else:
        assert meta['picks']==len(groups)==120 and all(sum('pick' in r for r in g)==1 for g in groups)
    meta.pop('log')
    data=report(groups,split)
    d=Path(__file__).parent/'results'
    d.mkdir(exist_ok=True)
    if split=='test':write_pick_audit(d/(mode+'-pick-cases.csv'),groups)
    (d/(mode+'-'+split+'.json')).write_text(json.dumps({'inputs':meta,**data},ensure_ascii=False,indent=2,sort_keys=True)+'\n')
    print(mode,split,data.get('outcomes',{}).get('all'),data.get('persistence'),data['pick'])

if __name__=='__main__':
    root=Path(os.environ['R'])
    for mode in ('toolVSS','wireVSS'):
        for split in (sys.argv[1:] or ['dev','test']):
            publish(root,mode,split)
