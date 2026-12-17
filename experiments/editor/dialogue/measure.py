"""Separate executed requests, local answers, carried errors, interference, and dialogue-level results."""
from compare import *
from report import estimates
from collections import Counter,defaultdict
import shutil


def attribution(original):
    # Compare the resolved participant, not positional text or the order of two writes.
    def bindings(program):
        try:calls=parse(program)
        except SopError:return {}
        if [w.type for w in calls]!=['tool.dialog-field','tool.dialog-write']*2:return {}
        if any(w.get('field')!='field.name' for w in calls[::2]):return {}
        if [a.get('address') for a in calls[1::2]]!=['d1','d4']:return {}
        return {w.get('subject'):v.get('value') for w,v in zip(calls[::2],calls[1::2])}
    first={r['i']:r for r in original if r['turn']=='0'}
    counts=defaultdict(Counter)
    for r in original:
        if 'answered' not in r['metrics']:continue
        intro=first[r['i']]
        want=bindings(intro['target'])
        if len(want)!=2:continue
        got=bindings(intro['program']) if not intro['error'] else {}
        reversed_names=got==dict(zip(want,reversed(list(want.values()))))
        name=counts[r['source']]
        name.update(questions=1,matched_write=int(want==got),reversed_write=int(reversed_names),
                    text_matches=int(r['metrics']['answered']),supported=int(r['metrics']['grounded']),
                    text_matches_after_two_reversals=int(reversed_names and r['metrics'].get('wrong_subject',False)
                                                          and r['metrics']['answered']))
    return counts


def wording_groups(rows,training_text,training_normalized):
    # Group only after the free run. Reuse of a question across worlds is a
    # meaningful test of state dependence, distinct from a new wording.
    partitions=defaultdict(list)
    counts=Counter()
    for row in rows:
        text=row['text']
        exact=text in training_text
        seen=normalized(text) in training_normalized
        counts['same_text']+=int(exact)
        counts['same_normalized']+=int(seen)
        bucket='seen' if seen else 'unseen'
        family=parse(row['target'])[0].type.partition('-')[0]
        partitions[bucket].append(row)
        partitions[family+'/'+bucket].append(row)
    expected=json.loads((SPEC.parent/'overlap.json').read_text())
    if expected['dataset']!=fingerprint():raise ValueError('Stale wording audit')
    test=expected['splits']['test']
    if test['requests']!=len(rows) or any(counts[k]!=test[k] for k in counts):
        raise ValueError('The evaluation panel differs from the wording audit')
    return {k:totals(values) for k,values in partitions.items()}


def summarize(mode):
    path=SPEC.parent/'comparison'
    rows=json.loads((WORK/(mode+'-test.json')).read_text())
    info=json.loads((WORK/(mode+'-test-report.json')).read_text())
    assert info['manifest']==fingerprint() and totals(rows)==info['counts']
    original=[r for r in rows if not r['source'].startswith('talk-')]
    new=[r for r in rows if r['source'].startswith('talk-')]
    assert len(original)==specification()['counts']['test.turns']-specification()['counts']['test.additional_turns'] and len(new)==specification()['counts']['test.additional_turns']
    # The former models could use earlier syntax on open questions. Do not treat those
    # outputs as the control for an identical input contract.
    prior=None
    if not STATE:
        prior=json.loads((WORK.parent/'varied'/(mode+'-test.json')).read_text())
        assert all([a[k] for k in ('source','session','turn','text')]==[b[k] for k in ('source','session','turn','text')]
                   for a,b in zip(original,prior,strict=True))
    groups=defaultdict(list)
    findings=defaultdict(list)
    exchanges=defaultdict(list)
    novel=Counter()
    texts={r['text'] for ep in episodes(('train',)) for r in ep if r['example']!='context'}
    training={normalized(t) for t in texts}
    for r in new:
        family=r['source']
        exchanges[r['session']].append(r)
        groups[family].append(r)
        groups['unseen' if normalized(r['text']) not in training else 'seen'].append(r)
        if family.startswith('talk-reference-'):
            groups['references'].append(r)
        else:
            domain=('roles','forms','values')[int(r['session'].split('-')[-1])//8%3]
            groups['split-'+domain].append(r)
            groups['initial-dialogue'].append(r)
        if 'answered' in r['metrics']:
            for kind in ('owner','test','find','resume','resolve','pick'):
                if 'tool.dialog-'+kind+' ' in r['target']:findings[kind].append(r)
        if 'tool.draw-' in r['target']:groups['drawing'].append(r)
        else:groups['dialogue'].append(r)
    for ep in exchanges.values():
        r=next((line for line in ep if not line['metrics']['success']),None)
        if r:novel[parse(r['target'])[0].type]+=1
        answers=[line for line in ep if 'answered' in line['metrics']]
        if answers:findings['last'].append(answers[-1])
        if len(ep)>=10:groups['at_least_ten'].extend(ep)
    sample=[]
    for family in sorted(k for k in groups if k.startswith('talk-')):
        keys={r['session'] for r in groups[family]}
        for uid in sorted(keys,key=digest)[:3]:
            sample.append(dict(session=uid,family=family,turns=[
                dict(user=r['text'],reply=r['reply'],error=r['error'],program=r['program']) for r in exchanges[uid]]))
    detail=dict(model=mode,attribution=attribution(original),dataset=fingerprint(),control=totals(prior) if prior else None,original=totals(original),additional=totals(new),
                separate_goals=info['wording'],by_family={k:totals(a) for k,a in groups.items()},
                answers={k:{score:totals(a)[score] for score in ('answered','grounded')} for k,a in findings.items()},first_failure=novel,timing=info['timing'])
    if CIRCUITS:detail['all_by_wording']=wording_groups(rows,texts,training)
    (path/(mode+'.json')).write_text(json.dumps(detail,indent=2)+'\n')
    (path/(mode+'-examples.json')).write_text(json.dumps(sample,ensure_ascii=False,indent=2)+'\n')
    print(mode,'original',detail['original']['success'],'new',detail['additional']['success'],
          'full sessions',detail['additional']['complete'],'answers',detail['answers'],flush=True)


def paired():
    modes=['toolVSS','wireVSS','toolLLM']
    path=SPEC.parent/'comparison'
    tests={}
    for m in modes:
        r=json.loads((WORK/(m+'-test.json')).read_text())
        for row in r:
            # A rate among each model's own assertions has a different denominator across policies.
            row['metrics']={k:v for k,v in row['metrics'].items() if k not in ('unsupported_answer','wrong_subject','wrong_field','wrong_source_turn','writes_without_support','wrong_binding','type_only','unexpected_empty_board')}
            for key in ('success','complete','board','first_tool','unwanted','answered','grounded','unexpected_drawing'):
                if key in row['metrics']:
                    group='additional' if row['source'].startswith('talk-') else 'original'
                    row['metrics'][group+'_'+key]=row['metrics'][key]
        tests[m]=r
    (path/'paired.json').write_text(json.dumps(estimates(tests,modes,921),indent=2)+'\n')
    for name in [*(m+'-fit' for m in modes[:2]),'gemma-fit']:
        shutil.copyfile(WORK/(name+'.json'),path/(name+'.json'))


if __name__=='__main__':
    if sys.argv[1]=='paired':paired()
    else:summarize(sys.argv[1])
