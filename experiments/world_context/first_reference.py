"""Join the small-board probe to the autonomous dev traces. No attribution from text rules."""
from collections import Counter,defaultdict
import json,sys
from reference_panel import ROOT,read,sha,panel,load,save,directory,parts
from metrics import OUT


def diagnose(groups,stats,model,arm):
    rows=load(groups,stats,model,arm)
    folder=ROOT/'runs'/model/arm/'5'
    meta=read(folder/'development.json')
    trace=folder/'development.jsonl'
    pair='referents' if arm=='referents' else 'growth'
    if arm.endswith('-returns'):pair='returns'
    pin=read(OUT/f'paired-{pair}-{model}-dev.json')['trace_sha256'][int(arm not in ('steps','short-returns'))]
    assert pin==sha(trace) and meta['archive']==stats['models'][model+'/'+arm]
    with trace.open() as f:
        traces=[r for r in map(json.loads,f) if (r['source'] or '').startswith('talk-reference-')]
    assert len(rows)==len(traces)
    seen=set()
    first={}
    totals=Counter()
    affected=Counter()
    confusion=Counter()
    transitions=defaultdict(Counter)
    for t in traces:
        sid=t['source'],t['session']
        k=(*sid,t['turn'])
        assert k in rows and k not in seen
        seen.add(k)
        r=rows[k]['short']
        assert r['operation']==t['gold_calls'][0]['type']
        assert r['own']==(t['ok'] and t['response']==t['gold_response'])
        if not r['own'] and sid not in first:
            label=t['first'][2] if t['first'] else 'effect_or_response'
            assert r['restored']==r['own'] or t['altered']
            first[sid]=label
            totals[label]+=1
            transitions[label]['same_text']+=int(t['response']==t['gold_response'])
            transitions[label]['rejected']+=int(bool(t['error']))
            if label=='tool.frame-link.kind':
                assert t['first'][0]==0
                confusion[t['gold_calls'][0]['args']['kind'],t['calls'][0]['args']['kind']]+=1
        if r['operation']=='tool.dialog-resolve':
            x=first.get(sid,'no_previous_failure')
            if not r['own']:affected[x]+=1
            transitions[x]['resolve_requests']+=1
            transitions[x]['recoverable_on_reference_state']+=int(not r['own'] and r['restored'])
            transitions[x]['correct_own_wrong_restored']+=int(r['own'] and not r['restored'])
            transitions[x]['wrong_own_already_different']+=int(not r['own'] and t['altered'])
            transitions[x]['same_answer_but_failed']+=int(not r['own'] and t['response']==t['gold_response'])
            transitions[x]['identical_program_but_failed']+=int(not r['own'] and not t['first'])
    assert sum(c['resolve_requests'] for c in transitions.values())==600
    summary=[dict(model=model,arm=arm,first=label,sessions=totals[label],
                  first_same_text=values['same_text'],first_rejected=values['rejected'],
                  resolve=values['resolve_requests'],resolve_failed=affected[label],
                  restored_recovers=values['recoverable_on_reference_state'],
                  restored_loses=values['correct_own_wrong_restored'],
                  failed_input_already_different=values['wrong_own_already_different'],
                  failed_same_text=values['same_answer_but_failed'],
                  failed_same_program=values['identical_program_but_failed'])
             for label,values in sorted(transitions.items())]
    return dict(model=model,arm=arm,trace=pin,archive=meta['archive'],sessions=540,
        complete=540-len(first),requests=len(rows),first_kind=[dict(expected=k,chosen=l,sessions=n)
        for (k,l),n in confusion.most_common()]),summary


def destructive_probe(groups,stats):
    """Compare the re-run first proposal with the score recorded for that session."""
    model,arm='toolVSS','growth'
    previous=load(groups,stats,model,arm)
    first={}
    for key,entry in previous.items():
        first.setdefault(key[:2],entry['long'])
    cases={}
    indices=set()
    for k in range(parts):
        batch=read(directory/f'dev-{k}-{parts}.json.initial.{model}-{arm}')
        assert batch['digest']==stats['dev'] and batch['archive']==stats['models'][model+'/'+arm]
        for row in batch['rows']:
            key=row['source'],row['session']
            prior=first[key]
            assert row['i']%parts==k and row['i'] not in indices and key not in cases
            assert row['reference']==prior['operation'] and not row['reference'].startswith('tool.draw-')
            assert row['ok']==prior['own'] and row['refused']==prior['refused']
            if row['before']!=row['after']:assert row['changed'] and not row['refused']
            cases[key]=row
            indices.add(row['i'])
    assert cases.keys()==first.keys() and indices==groups.keys()
    rows=list(cases.values())
    return dict(sessions=len(rows),first=Counter(r['first'] for r in rows),
                originally=Counter(r['before'] for r in rows),scene_changed=sum(r['changed'] for r in rows),
                removed=Counter(r['before']-r['after'] for r in rows),refused=sum(r['refused'] for r in rows),
                success=sum(r['ok'] for r in rows),scope='Autonomous executor before UI confirmation')


if __name__=='__main__':
    groups,stats=panel()
    stats['models']={}
    reports=[];summary=[]
    trial='--referents' in sys.argv
    selection=[('wireVSS','steps'),('toolVSS','growth')]
    returns='--returns' in sys.argv
    assert not (returns and trial)
    if returns:
        selection=[(model,arm) for model in ('toolVSS','wireVSS') for arm in ('short-returns','mixed-returns')]
    if trial:selection.extend([('toolVSS','steps'),('wireVSS','referents'),('toolVSS','referents')])
    for model,arm in selection:
        report,tally=diagnose(groups,stats,model,arm)
        if arm=='growth':report['first_on_large_boards']=destructive_probe(groups,stats)
        reports.append(report)
        summary.extend(tally)
    name='first-returns' if returns else 'first-referents' if trial else 'first-public'
    save(name+'.csv',summary)
    (OUT/(name+'.json')).write_text(json.dumps(reports,indent=2)+'\n')
