"""Measure collateral changes on the same old task and dialogue inputs."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import csv,hashlib,json
from wirevm import VM,serialize,corpus
from wirevm.converse import read_turns
from wirevm.tools import session,toolvss,dialogue,chat
from experiments.e55_session.controls import CASES
from experiments.e60_intents.train import rows,NAMES
from support_eval import ARMS, models, ROOT, save

OLD = ROOT.parent/'e66_reactions'


def verify_attribution(bots,dest=ROOT):
    records = []
    counts = Counter()
    for label,prior,now,gold in CASES:
        history = {}
        reader = bots[0].reader
        for i,(role,text) in enumerate(prior):
            for w in dialogue.turn(reader.read([text])[0],i,role):
                history[w.id] = w
        current = {}
        for i,text in enumerate(now):
            VM(ctxt=current,name='s'+str(i)).remember(reader.read([text])[0])
        row = [label,gold]
        for tag,bot in zip(ARMS,bots):
            vm = toolvss.begin(bot.kb,serialize(current.values()),len(prior),dict(history),machine=chat.ChatVM)
            result = session.lookup(vm,next(iter(vm.wmem.values()))) or {}
            row.extend([result.get('value'),result.get('status'),result.get('turn'),result.get('clause')])
            counts[tag] += result.get('value')==gold
        records.append(row)
    with (dest/'attribution.csv').open('w') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['case','target',*[a+'_'+k for a in ARMS for k in ('value','status','turn','clause')]])
        w.writerows(records)
    return dict(n=len(records),correct=counts)


def intents(bots):
    tally = defaultdict(Counter)
    trace = []
    for index,_,label,circuits in rows('test'):
        r = [index,label]
        for tag,bot in zip(ARMS,bots):
            bot.reset()
            text = bot.respond(dict(circuits=circuits))['text']
            act = bot.explanation.get('act','')
            r += [act,text]
            tally[tag].update(correct=act==label!='other' and bool(text),
                              false=label=='other' and act in NAMES and act!='other' and bool(text),blank=not text)
        trace.append(r)
    assert len(trace)==5476 and (tally['base']['correct'],tally['base']['false'])==(186,39)
    return tally,[row for row in trace if row[2:4]!=row[4:]]


def source(task):
    i,ids = task
    selected = {}
    for uid,_,ts in corpus.load(f'scale-soda-{i:04}'):
        if uid in ids:
            turns = [t for t in ts if t['role']==ts[0]['role']][:10]
            raw = json.dumps(turns,sort_keys=True).encode()
            assert hashlib.sha256(raw).hexdigest()==ids[uid]
            selected[uid] = [t['text'] for t in turns]
    assert selected.keys()==ids.keys()
    return selected


def conversations():
    with (OLD/'long-sources.csv').open() as f:
        manifest = list(csv.DictReader(f))
    tasks = defaultdict(dict)
    for r in manifest:
        tasks[int(r['module'])][r['uid']] = r['sha256_first_ten']
    all_rows = {}
    with ProcessPoolExecutor(6) as pool:
        for part in pool.map(source,tasks.items()):
            all_rows.update(part)
    return [(r['uid'],all_rows[r['uid']]) for r in manifest]


def long_replay(bots,dialogs,dest):
    records,stats,distinct = [],defaultdict(Counter),defaultdict(set)
    h = hashlib.sha256()
    for uid,turns in dialogs:
        past = defaultdict(set)
        for bot in bots:
            bot.reset()
        for i,text in enumerate(turns):
            user = read_turns([text],reader=bots[0].reader)[0]
            h.update(json.dumps(user['circuits'],separators=(',',':')).encode()+b'\n')
            row = [uid,i,text]
            for tag,bot in zip(ARMS,bots):
                reply = bot.respond(user)['text']
                stats[tag].update(turns=1,empty=not reply,repeat=reply in past[tag],question='?' in reply,
                                  tone=bool(bot.explanation.get('appraisal')))
                distinct[tag].add(reply)
                past[tag].add(reply)
                row.extend([reply,bot.explanation.get('act','')])
            records.append(row)
    for tag in ARMS:
        stats[tag]['distinct'] = len(distinct[tag])
    expected = json.loads((OLD/'long-results.json').read_text())
    assert h.hexdigest()==expected['input_sha256'] and stats['base']==expected['e66']
    with (dest/'dialogues.csv').open('w') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['uid','turn','user','base','base_act','learned','learned_act'])
        w.writerows(records)
    return dict(metrics=stats,changed=sum(r[3]!=r[5] for r in records),sha=h.hexdigest())


if __name__=='__main__':
    dialogs = conversations()
    bots = models()
    result = dict(attribution=verify_attribution(bots),long=long_replay(bots,dialogs,ROOT))
    result['intents'],diffs = intents(bots)
    result['changed_intents'] = len(diffs)
    with (ROOT/'changed-intents.csv').open('w') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['index','label','base_act','base','learned_act','learned'])
        w.writerows(diffs)
    (ROOT/'regression.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)
