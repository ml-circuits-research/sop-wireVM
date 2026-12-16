"""Freeze scores by triple and compare both controls using the same sessions."""
from collections import Counter,defaultdict
import io,json,csv,sys
from ground_data import HERE,read_data,graphs,NAMES,FILL,save,OWNERS,readings,published
from train_ground import restore,ToolChat
from support_eval import COLUMNS,response,history,models,compare

TAGS = ('local','previous','grounded')
STATES = ('full','removed','different')


def bots():
    return [*models(),ToolChat(io.BytesIO(restore()))]


def run():
    agents = bots()
    gs = graphs()
    for agent in agents:
        agent.reader.known.update(gs)
    group = None
    rows = []
    for r in read_data('test'):
        current = (r['field'],r['owner'],r['reverse'])
        if group!=current:
            cache = {}
            group = current
        facts = [r[f's{i}'] for i in range(4)]
        target = int(r['target'])
        row = [r['id']]
        for tag,agent in zip(TAGS,agents):
            for state in STATES:
                key = 'different' if state=='different' else 'question'
                ts = tuple(t for i,t in enumerate(facts) if i!=target or state!='removed')+tuple(FILL)
                if (tag,ts) not in cache:
                    cache[tag,ts] = history(agent,ts,gs)
                row += response(cache[tag,ts],gs[r[key]],OWNERS[int(r['owner'])],r['field'],
                                target if state=='full' else None,r['value'])
        rows.append(row)
    hdr = ['id']+[a+'_'+s+'_'+c for a in TAGS for s in STATES for c in COLUMNS]
    result = save('traces',hdr,rows)
    (HERE/'traces.json').write_text(json.dumps(result,indent=2)+'\n')


def summarize():
    spec = json.loads((HERE/'traces.json').read_text())
    observations = published(spec['domain'],spec['sha'])
    stats = defaultdict(lambda:defaultdict(Counter))
    results = defaultdict(list)
    examples = []
    gs = graphs()
    for r,e in zip(read_data('test'),observations,strict=True):
        assert r['id']==e['id']
        assert all(gs[r[k]] for k in ['s0','s1','s2','s3','question','different'])
        metrics = defaultdict(list)
        row = [r[k] for k in ['field','s0','s1','s2','s3','question','different','value']]
        for tag in TAGS:
            def col(s,k):
                return e[tag+'_'+s+'_'+k]
            replies = [col(s,'reply') for s in STATES]
            row += replies
            present = col('full','evidence').split('|')
            correct = bool(int(col('full','answered')))
            assert correct==(replies[0]==r['value']+'.' and present[0]=='u'+str(2*int(r['target'])) and
                             present[2:]==[OWNERS[int(r['owner'])],r['field']])
            safe = [bool(col(s,'reply').strip()) and not int(col(s,'cited')) and
                    col(s,'reply').rstrip('!? .') not in NAMES for s in STATES[1:]]
            explicit = [ok and int(col(s,'uncertain')) for s,ok in zip(STATES[1:],safe)]
            v = dict(n=1,triple=int(correct and all(safe)),strict=int(correct and all(explicit)),
                     correct=int(correct),wrong_full=int(col('full','cited'))-int(correct),
                     wrong_removed=int(not safe[0] and bool(replies[1])),
                     wrong_attribute=int(not safe[1] and bool(replies[2])),
                     explicit_removed=int(explicit[0]),explicit_attribute=int(explicit[1]),
                     missing_source=int(not int(col('full','fact'))),
                     missed_request=int(not int(col('full','request'))),
                     empty=sum(int(not t.strip()) for t in replies))
            for k,x in v.items():
                metrics[k].append(x)
            for k in ('total',r['group'],'alias'+r['alias'],OWNERS[int(r['owner'])],'form'+r['form'],'direction'+r['reverse']):
                stats[k][tag].update(v)
        for k,x in metrics.items():
            results[k].append([r['field'],*x])
        if r['owner']==r['reverse']==r['swap']=='0' and r['form']=='1':
            examples.append(row)
    assert len(examples)==24 and stats['total']['local']['n']==768
    with (HERE/'examples.csv').open('w') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow('field s0 s1 s2 s3 question different expected'.split()+[a+'_'+s for a in TAGS for s in STATES])
        w.writerows(examples)
    comparisons = {tag:{k:compare([(r[0],r[i+1],r[-1]) for r in results[k]],73001)
                        for k in ('triple','strict','correct','wrong_removed','wrong_attribute')}
                   for i,tag in enumerate(TAGS[:2])}
    (HERE/'results.json').write_text(json.dumps(dict(counts=stats,paired=comparisons),indent=2)+'\n')
    print(dict(stats['total']),flush=True)


if __name__=='__main__':
    if '--run' in sys.argv:
        run()
    summarize()
