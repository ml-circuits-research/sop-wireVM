"""Incremental claims in the fixed long development panel. Keep strict scoring separate."""
from collections import Counter
import csv,gzip,sys,json
from metrics import ROOT, OUT, MODES, read, sha, save


def roles():
    terms=set()
    def include(program):
        for segment in program.split('@t'):
            if 'tool.dialog-relate ' in segment or 'tool.frame-link ' in segment:
                role,=[s[6:] for s in segment.split() if s.startswith('role=$literal.')]
                terms.add(role)
    with gzip.open(ROOT.parent/'coverage/base.gz','rb') as f:
        assert json.loads(next(f))[-1]==read(ROOT/'growth/supplements.json')['base']
        for line in f:
            if b'role=$literal.' not in line:continue
            row=json.loads(line)
            if row[8]=='train':include(row[7])
    assert len(terms)==314
    for group in read(ROOT/'multi-train.json'):
        for r in group:
            assert r['split']=='train'
            include(r['calls'])
    return terms


def main(arms):
    vocab=roles()
    stamp=read(OUT/'long-inputs.json')
    sessions={}
    for name,panel in stamp['panels'].items():
        path=ROOT/(name+'-development.json')
        assert sha(path)==panel['digest']
        data=read(path)
        for i,e in enumerate(data['episodes']):
            if not e['ids']:continue
            assert i not in sessions
            sessions[i]=(e['id'],[data['donors'][j] for j in e['ids']])
    assert set(sessions)==set(range(53))
    with (OUT/('long-growth-requests.csv' if 'growth' in arms else 'long-requests.csv')).open() as f:
        strict={(r['model'],r['arm'],int(r['i'])):int(r['first']) for r in csv.DictReader(f)}
    summary=[];details=[];failures=[]
    for model in MODES:
        for arm in arms:
            path=ROOT/'runs'/model/arm/'5'
            archive=read(path/'training.json')['archive']
            assert archive==sha(path/'model.zip')
            counts=Counter()
            marks={}
            by_group={}
            for k in range(8):
                record=read(ROOT/f'local-{model}-{arm}-{k}.json')
                assert (model,arm,k,8,archive,stamp)==tuple(record[x] for x in ('model','arm','k','n','archive','stamp'))
                for seq in record['rows']:
                    i=seq['i']
                    assert i%8==k and i not in marks
                    sid,inputs=sessions[i]
                    assert sid==seq['id']
                    series=seq['log']
                    first=next((j for j,r in enumerate(series) if not r['global']),len(series))
                    initial=strict[model,arm,i]
                    assert first==(min(initial,len(series)) if initial>=0 else len(series))
                    marks[i]=first
                    for t,(r,x) in enumerate(zip(series,inputs,strict=True)):
                        assert r['t']==t and r['clock']<=t
                        role=x['actions'][0]['args']['role']
                        known=role in vocab
                        bucket='initial' if t==0 else 'before10' if t<10 else 'after10'
                        for group in ['all','seen' if known else 'unseen',bucket,
                                      'long' if r['depth']>100 and r['clock']>=10 else 'short']:
                            c=by_group.setdefault(group,Counter())
                            c.update(total=1,clean=r['clean'],kept=r['preserved'],strict=r['global'],
                                     reply=r['reply'],lost=r['lost'],refused=bool(r['error']))
                            c[r['result']]+=1
                        counts[r['mismatch']]+=1
                        details.append(dict(model=model,arm=arm,session=sid,turn=t,
                            role=role,seen=known,**{f:r[f] for f in ('depth','clock','field','category','result',
                            'clean','preserved','global','reply','lost','mismatch')}))
            assert set(marks)==set(sessions) and sum(counts.values())==2184
            for group,c in by_group.items():
                summary.append(dict(model=model,arm=arm,group=group,**{f:c[f] for f in
                    ('total','clean','correct','kind','field','value','missing','ambiguous','kept',
                     'strict','reply','lost','refused')},archive=archive))
                if group in ('all','seen','unseen'):print(model,arm,group,c['clean'],c['total'],c['kind'])
            failures.extend(dict(model=model,arm=arm,first_call_difference=k,n=v) for k,v in sorted(counts.items()))
    save('incremental.csv',summary)
    save('incremental-steps.csv',details)
    save('incremental-calls.csv',failures)


if __name__=='__main__':
    main(sys.argv[1:] or ['steps','growth'])
