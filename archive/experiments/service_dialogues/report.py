"""Publish the visible conversations and recompute verdicts entirely from recorded actions."""
from collections import Counter, defaultdict
from math import sqrt
import json
import pickle
import sys
from urllib.parse import urlencode, parse_qsl

import numpy as np

from client import LEVELS
from world import HERE, STORE, digest, BACK, FIELDS
from trial import prepare, run, STYLES, ask_text
from freeze import save, load, training
from reference import assistant, CACHE, catalog, body
from wirevm.tools.intervention import Act
from wirevm.tools.dialogue_space import pieces
from variation import tokens

ARMS = ('toolVSS','required','confirm','Qwen4')
KEY = ('goal','level','style')
HEAD = (*KEY,'policy','turn','customer','disclosed','kind','service','method','fields','arguments',
        'assistant','offer','sources','outcome','reference_request')
SUMMARY = (*KEY,'policy','fallback','outcome','questions','wrong_executed','first','terminal',
           'called','result_count','unrequested_offer')
OPEN = (*KEY,'empty','missing_literals','rank','absent_options','visible_match','ready',
        'original','revised','verified_offer')
READER = 'rvss-1494a483bc701735'


def read_cache(name):
    with (STORE/(name+'.pkl')).open('rb') as f:
        return pickle.load(f)


def value(row):
    return row['outcome']=='resolved'


def rate(k,n):
    if not n:
        return None
    z = 1.95996398454
    p = k/n
    center = (k+z*z/2)/(n+z*z)
    half = z*sqrt(n*p*(1-p)+z*z/4)/(n+z*z)
    return dict(k=int(k),n=n,pc=round(100*p,2),
                ci=[round(max(0,100*(center-half)),2),round(min(100,100*(center+half)),2)])


def paired(a,b):
    rng = np.random.default_rng(731)
    d = np.array([int(value(x))-int(value(y)) for x,y in zip(a,b,strict=True)])
    # The first and second halves are the two operation strata.
    assert len(d)==96
    ids = rng.integers(0,48,size=(10000,2,48))+np.array([0,48])[None,:,None]
    estimates = d[ids].mean((1,2))*100
    return dict(points=round(100*d.mean(),2),ci=np.percentile(estimates,[2.5,97.5]).round(2).tolist(),
                wins=int((d>0).sum()),losses=int((d<0).sum()))


def describe(rows):
    n = len(rows)
    def fraction(test):
        return rate(sum(test(r) for r in rows),n)
    outcomes = dict(Counter(r['outcome'] for r in rows))
    original = [r for r in rows if not r['fallback']]
    questions = [r['questions'] for r in rows]
    return dict(n=n,success=fraction(value),wrong=fraction(lambda x:x['wrong_executed']),
                asked=fraction(lambda x:x['questions']>0),mean_questions=round(sum(questions)/n,3),
                direct=fraction(lambda x:value(x) and x['questions']==0),
                stop=fraction(lambda x:x['outcome']=='stop'),unjudgeable=rate(0,n),
                visible_wrong=fraction(lambda x:x['unrequested_offer']),
                model_frame=rate(sum(map(value,original)),len(original)),
                outcomes=outcomes,first=dict(Counter(r['first'] or 'none' for r in rows)),
                terminal=dict(Counter(r['terminal'] or 'none' for r in rows)))


def snapshot(case,w,info):
    args = info['proposed']
    refs=[]
    for a in args:
        if info['ready']:
            # Replay of a real nominated option. Never used to choose a policy action.
            result = run(case,w,lambda *unused: ((case.goal[2],a),None))
            if value(result):
                refs.append(result['ref'])
    assert bool(refs)==info['ready']
    return (*case.key,int(info['empty']),'|'.join(info['missing']),info['rank'],
            '|'.join(info['absent']),int(info['selected']),int(info['ready']),
            *(urlencode(x) for x in (args or [{},{}])),refs[0] if refs else '')


def transcript(case, arm, result, world, prompt):
    assert result['key']==case.key
    turns, own = result['turns'],result['questions']
    for j,(text,sent) in enumerate(turns):
        key = digest(body(prompt,[t for t,_ in turns[:j+1]],own[:j])) if arm=='Qwen4' else ''
        op = result['operation']
        act = own[j] if j<len(own) else result.get('pending')
        if act:
            meta = ('ask' if j<len(own) else 'budget',act.service,'','|'.join(act.fields),'')
        elif op:
            meta = ('call',*op[0],'',urlencode(op[1]))
        else:
            meta = ('stop','','','','')
        reply = ask_text(act) if j<len(own) else result['final']
        offer = result['ref'] if j==len(own) else ''
        yield (*case.key,arm,j,text,urlencode(sent),*meta,reply,offer or '',
               '|'.join(world.sources[offer]) if offer else '',
               result['outcome'] if j==len(own) else '',key)


def recorded(records):
    def choose(texts,own):
        d = records[len(own)]
        assert d['customer']==texts[-1]
        if d['kind'] in ('ask','budget'):
            return None,Act.ask(d['service'],d['fields'].split('|'))
        if d['kind']=='call':
            return ((d['service'],d['method']),dict(parse_qsl(d['arguments'],keep_blank_values=True))),None
        assert d['kind']=='stop'
        return None,None
    return choose


def summarize(cases,rows,opening):
    report = {}
    for level in LEVELS:
        stats = {}
        bystyle = {}
        for style in STYLES:
            tests = [c for c in cases if (c.level,c.style)==(level,style)]
            assert [BACK in c.goal[3] for c in tests]==[False]*48+[True]*48
            groups = {arm:[rows[c.key,arm] for c in tests] for arm in ARMS}
            bystyle[style] = groups
            entry = [opening[c.key] for c in tests]
            active = [r for r,d in zip(groups['toolVSS'],entry) if int(d['ready'])]
            stats[style] = dict(policies={k:describe(v) for k,v in groups.items()},
                differences={k:paired(v,groups['toolVSS']) for k,v in groups.items() if k!='toolVSS'},
                opening=dict(literals=sum(not d['missing_literals'] for d in entry),
                             first_method=sum(int(d['rank'])==1 for d in entry),
                             available=sum(int(d['rank'])>0 and not d['absent_options'] for d in entry),
                             matched=sum(int(d['visible_match']) for d in entry),
                             verified=len(active),when_ready=describe(active) if active else None))
        stats['varied_minus_protected'] = {
            arm:paired(bystyle['varied'][arm],bystyle['protected'][arm]) for arm in ARMS}
        report[level] = stats
    return report


def main(replay):
    w,cases,schema,checks = prepare()
    known = training()
    assert all(tuple(pieces(c.opening)) not in known for c in cases)
    prompt = catalog(schema)[1]
    out = HERE/'results.json'
    tables = {}
    if replay:
        saved = json.loads(out.read_text())
        for name, manifest in saved['manifests'].items():
            tables[name] = load(name,manifest)
        records = defaultdict(list)
        for row in tables['turns']:
            records[tuple(row[k] for k in KEY),row['policy']].append(row)
        opening = {tuple(row[k] for k in KEY):row for row in tables['openings']}
        for c in cases:
            d = opening[c.key]
            if int(d['ready']):
                assert any(run(c,w,lambda *unused:((c.goal[2],dict(parse_qsl(d[k]))),None))['ref']
                           ==d['verified_offer'] for k in ('original','revised'))
    else:
        local = {k:r for k,_,r in read_cache('policies')}
        stored = {path.stem:json.loads(path.read_text()) for path in CACHE.glob('*.json')}
        llm = assistant(schema,stored)
        details = read_cache('openings')
        assert [x['key'] for x in details]==[c.key for c in cases]
        opening = {c.key:dict(zip(OPEN,snapshot(c,w,d),strict=True)) for c,d in zip(cases,details)}
    logs,rows = [],{}
    for c in cases:
        for arm in ARMS:
            if replay:
                r = run(c,w,recorded(records[c.key,arm]))
            elif arm=='Qwen4':
                r = run(c,w,llm)
            else:
                r = local[c.key][arm]
            logs.extend(transcript(c,arm,r,w,prompt))
            row = (*c.key,arm,int(c.fallback),r['outcome'],len(r['questions']),int(r['error']),
                   r['first'],r['problem'],int(bool(r['read'])),len(r['read'].rows) if r['read'] else 0,
                   int(bool(r['ref']) and not value(r)))
            rows[c.key,arm] = dict(zip(SUMMARY,row,strict=True))
    user_texts = sorted({r[5] for r in logs if r[3]!='Qwen4'})
    if replay:
        circuits = [(r['reader'],r['text'],r['syntax']) for r in tables['readings']]
        assert [r[1] for r in circuits]==user_texts
    else:
        syntax = read_cache('readings')
        circuits = [(READER,t,(syntax[t] or '').replace('\n','\\n')) for t in user_texts]
    exports = {'turns':(HEAD,logs),'scores':(SUMMARY,[tuple(r.values()) for r in rows.values()]),
               'openings':(OPEN,[tuple(r.values()) for r in opening.values()]),
               'readings':(('reader','text','syntax'),circuits)}
    evidence = {}
    for name,(header,items) in exports.items():
        if replay:
            assert [dict(zip(header,map(str,item))) for item in items]==tables[name],name
            evidence[name]=saved['manifests'][name]
        else:
            evidence[name]=save(name,header,items)
    places = [(k,v) for c in cases if c.style=='varied' and c.level=='complete'
              for k,v in tokens(c.goal).items() if k in FIELDS[:2] and v!=c.goal[3][k]]
    report = dict(manifests=evidence,checks=checks,reader=READER,dialogues=len(rows),
                  menu=digest(prompt),unique_assistant_prompts=len({r[-1] for r in logs if r[-1]}),
                  openings=len(cases),distinct=len(set(c.opening for c in cases)),
                  novel=len(cases),changed=sum(a.opening!=b.opening for a,b in zip(cases[::2],cases[1::2])),
                  city_variants=len(places),distinct_reader_inputs=len(circuits),
                  empty_readings=sum(not r[-1] for r in circuits),levels=summarize(cases,rows,opening))
    if replay:
        assert saved==report
    else:
        out.write_text(json.dumps(report,indent=2)+'\n')
    print('verified' if replay else 'saved',len(rows),'dialogues',len(logs),'turns')
    for level,data in report['levels'].items():
        for style in STYLES:
            print(level,style,[d['success']['k'] for d in data[style]['policies'].values()])


if __name__=='__main__':
    main('--verify' in sys.argv)
