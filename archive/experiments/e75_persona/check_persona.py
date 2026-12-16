"""Evaluate all paired CLINC cases, fixed participant contrasts and the original memory triples."""
from collections import Counter,defaultdict
import csv,json,io,sys
from persona_replay import P,WORK,ARMS,rows,NAMES,compare,ToolChat,restore,inputs,answer,publish
from fit_persona import archive
from wirevm.converse import read_turns
from wirevm import textdata
from ground_data import HERE as OLD,graphs,read_data,NAMES as VALUES,FILL,OWNERS
from support_eval import history,response,COLUMNS,published


def models():
    return [ToolChat(io.BytesIO(b)) for b in (restore(),archive())]


def paired(name,rows):
    out = {k:compare(v,75001) for k,v in rows.items()}
    (P/(name+'.json')).write_text(json.dumps(out,indent=2)+'\n')
    print(name,{k:[r['examples'],r['original']['count'],r['vector']['count']] for k,r in out.items()},flush=True)


def clinc():
    bots = models()
    metrics = defaultdict(list)
    actions = {a:Counter() for a in ARMS}
    trace = []
    for i,r,label,gs in rows('test'):
        replies = [answer(bot,gs) for bot in bots]
        choices = [v[0] for v in replies]
        for tag,act in zip(ARMS,choices):
            actions[tag][act]+=1
        trace.append([i,label,*replies[0],*replies[1]])
        metrics['empty'].append([i,*[not v[1] for v in replies]])
        if label=='other':
            metrics['false_persona'].append([i,*[act.startswith('self-') for act in choices]])
            metrics['false_all'].append([i,*[act in NAMES and act!='other' for act in choices]])
        else:
            m = [i,*[act==label for act in choices]]
            metrics['direct'].append(m)
            metrics[label].append(m)
            if label.startswith('self-'):
                metrics['direct_persona'].append(m)
    assert len(trace)==5476
    domain = 'toolVSS/persona-e75-clinc-v1'
    header = ['index','expected']+[a+'_'+k for a in ARMS for k in ['act','reply','reason']]
    out = dict(actions=actions,domain=domain,sha=publish(domain,header,trace))
    (P/'actions.json').write_text(json.dumps(out,indent=2)+'\n')
    with (P/'clinc-changes.csv').open('w') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(header)
        w.writerows(r for r in trace if r[2:4]!=r[5:7])
    paired('intents',metrics)


def memory():
    candidate = models()[1]
    gs = graphs()
    candidate.reader.known.update(gs)
    spec = json.loads((OLD/'traces.json').read_text())
    stream = published(spec['domain'],spec['sha'])
    metrics = defaultdict(list)
    results = []
    group = None
    for r,base in zip(read_data('test'),stream,strict=True):
        assert r['id']==base['id']
        current = (r['field'],r['owner'],r['reverse'])
        if group!=current:
            cache = {}
            group = current
        facts = [r[f's{i}'] for i in range(4)]
        target = int(r['target'])
        outcome = []
        record = [r['id']]
        for condition in ('full','removed','different'):
            key = 'different' if condition=='different' else 'question'
            ts = tuple(t for i,t in enumerate(facts) if i!=target or condition!='removed')+tuple(FILL)
            if ts not in cache:
                cache[ts] = history(candidate,ts,gs)
            x = response(cache[ts],gs[r[key]],OWNERS[int(r['owner'])],r['field'],
                         target if condition=='full' else None,r['value'])
            record.extend(x)
            b = [base['grounded_'+condition+'_'+k] for k in COLUMNS]
            flags = []
            for arm in [b,x]:
                safe = bool(arm[0]) and not int(arm[4]) and arm[0].rstrip('.!?') not in VALUES
                flags.append(bool(int(arm[3])) if condition=='full' else bool(safe and int(arm[5])))
            outcome.append(flags)
            metrics[condition].append([r['field'],*flags])
            metrics[condition+'_self'].append([r['field'],*[a[1].startswith('self-') for a in [b,x]]])
            metrics[condition+'_blank'].append([r['field'],*[not a[0] for a in [b,x]]])
        results.append(record)
        metrics['strict'].append([r['field'],*[all(f) for f in zip(*outcome)]])
    domain = 'toolVSS/persona-e75-memory-v1'
    header = ['id']+[s+'_'+k for s in ['full','removed','different'] for k in COLUMNS]
    spec = dict(domain=domain,sha=publish(domain,header,results))
    (P/'memory-trace.json').write_text(json.dumps(spec,indent=2)+'\n')
    paired('memory',metrics)


def contrast():
    bots = models()
    with (P/'contrast.csv').open() as f:
        cases = list(csv.DictReader(f))
    texts = [row['prompt'] for row in cases]
    bots[0].reader.read([s for t in texts for s in textdata.sentences(t)],jobs=6,chunk=12)
    graphs = read_turns(texts,reader=bots[0].reader)
    counts = defaultdict(Counter)
    with (P/'contrasts-scored.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['prompt','expected']+[a+'_'+k for a in ARMS for k in ['act','reply','reason']])
        for r,g in zip(cases,graphs):
            t = [r['prompt'],r['expected']]
            for tag,bot in zip(ARMS,bots):
                x = answer(bot,g['circuits'])
                t.extend(x)
                if r['expected']=='other':
                    counts[tag]['intrusions']+=int(x[0].startswith('self-'))
                else:
                    counts[tag]['correct']+=int(x[0]==r['expected'])
            w.writerow(t)
    print(counts)


def soda():
    with (P/'soda-changes.csv').open() as f:
        rec = {r['uid']:r for r in csv.DictReader(f)}
    count = defaultdict(Counter)
    for i,(u,t,g) in enumerate(inputs()):
        if u not in rec:
            continue
        group = 'direct' if i in (496,2670,3046,3477,4992) else 'open' if i in (1398,1666,3096,3604,3892,4825) else 'unrelated'
        count[group].update(n=1,kept=int(rec[u]['verified_act'].startswith('self-')))
        if rec[u]['original_act']!=rec[u]['verified_act']:
            count[group]['fallback_'+rec[u]['verified_act']]+=1
    (P/'review.json').write_text(json.dumps(count,indent=2)+'\n')
    print(count)


if __name__=='__main__':
    for task in sys.argv[1:]:
        {'memory':memory,'clinc':clinc,'contrast':contrast,'soda':soda}[task]()
