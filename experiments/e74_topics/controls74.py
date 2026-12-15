"""Replay the E73 memory triples and the full earlier CLINC check without changing their definitions."""
from collections import Counter,defaultdict
import csv,json,sys
from assemble_topics import agents
from event_data import HERE
from ground_data import HERE as LAST,graphs,read_data,NAMES,FILL,OWNERS
from support_eval import history,response,COLUMNS,published
from regress import rows,NAMES as INTENTS


def memory():
    candidate = agents()[1]
    gs = graphs()
    candidate.reader.known.update(gs)
    spec = json.loads((LAST/'traces.json').read_text())
    trace = published(spec['domain'],spec['sha'])
    tally = Counter()
    group = None
    for r,base in zip(read_data('test'),trace,strict=True):
        assert r['id']==base['id']
        current = (r['field'],r['owner'],r['reverse'])
        if group!=current:
            cache = {}
            group = current
        facts = [r[f's{i}'] for i in range(4)]
        target = int(r['target'])
        for condition in ('full','removed','different'):
            key = 'different' if condition=='different' else 'question'
            ts = tuple(t for i,t in enumerate(facts) if i!=target or condition!='removed')+tuple(FILL)
            if ts not in cache:
                cache[ts] = history(candidate,ts,gs)
            actual = response(cache[ts],gs[r[key]],OWNERS[int(r['owner'])],r['field'],
                              target if condition=='full' else None,r['value'])
            tally['replays']+=1
            for k,v in zip(COLUMNS,actual,strict=True):
                if str(v)!=base['grounded_'+condition+'_'+k]:
                    tally['changed_'+k]+=1
    print(tally)
    (HERE/'memory-check.json').write_text(json.dumps(tally,indent=2)+'\n')


def intents():
    both = agents()
    tally = defaultdict(Counter)
    changes = []
    for index,_,label,circuits in rows('test'):
        record = [index,label]
        for tag,bot in zip(('parent','candidate'),both):
            bot.reset()
            text = bot.respond(dict(circuits=circuits))['text']
            act = bot.explanation.get('act','')
            tally[tag].update(correct=bool(act==label!='other' and text),
                              false=bool(label=='other' and act in INTENTS and act!='other' and text),blank=not text,n=1)
            record += [act,text]
        if record[2:4]!=record[4:]:
            changes.append(record)
    print(tally,len(changes))
    (HERE/'intents-check.json').write_text(json.dumps(dict(counts=tally,changes=changes),indent=2)+'\n')


if __name__=='__main__':
    for task in sys.argv[1:]:
        {'memory':memory,'intents':intents}[task]()
