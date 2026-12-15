"""Fixed controls and disjoint SODA prompts. No reference reaches the chat policy."""
from collections import Counter,defaultdict
import csv,hashlib,json
from pathlib import Path
import random
from emotions import WORK,ROOT
from harvest import rows
from cases import moods
from wirevm import parse
from wirevm.corpus import multiline
from wirevm.converse import open_chat
from wirevm.tools import conversation as c
from prepare import joined

MODEL=Path('models/toolVSS-e48.zip')


def held():
    with (WORK/'social.csv').open() as f:
        seen={multiline(r['input']) for r in csv.DictReader(f)}
    # Remove repeats of each selected syntax input before any outcome is scored.
    by=defaultdict(list)
    for _,uid,n,text,sop,target,family,nx,ny in rows(range(120,145)):
        if family!='follow' and ny>1:
            continue
        key=joined([sop])
        if key in seen:
            continue
        seen.add(key)
        by[family].append((text,sop,target,family))
    rng=random.Random(481)
    for family,part in sorted(by.items()):
        rng.shuffle(part)
        yield from part[:300]


def warm():
    reader=open_chat(strategy='toolVSS').reader
    samples=list(held())
    probes=['I started learning the piano.', 'My wife is helping me.', 'I got a new job.',
            'I am not sad.', 'My wife is sad.', 'I am happy.', 'I am angry.', 'How are you?',
            'Hello!', 'Thanks!', 'Mia owns Rex.', 'Dan owns Leo.', 'Rex is a poodle.',
            'Leo is a bicycle.', 'Who owns a mammal?', 'Is Rex a reptile?', 'Is Rex a mammal?',
            'Every mammal needs water.', 'Does Rex need water?', 'Rex is not a mammal.']
    reader.read(probes)
    (WORK/'probes.json').write_text(json.dumps(probes))
    poses=set(probes)
    for _,_,ctx,q,ans in json.loads((WORK/'test.json').read_text()):
        poses.update(ctx+[q])
        if ans:
            poses.add(ans)
    poses.update(t for _,t,_ in moods('test'))
    so=reader.read(sorted(poses))
    possible={t for _,_,t,_ in samples}
    for sop in so+[s for _,s,_,_ in samples]:
        for w in parse(sop or ''):
            if w.type=='syntax.nominal':
                possible.update(t for _,t in c.topic_variants(w))
    possible.update(['Yes.','No.'])
    print(len(possible),Counter(f for *_,f in samples),flush=True)
    reader.read(sorted(possible),jobs=8,chunk=100)


def msg(bot,texts):
    return bot.respond(dict(role='user',circuits=bot.reader.read(texts)))['text']


def judged(bot,out,gold):
    info=bot.explanation.get('reasoning',{})
    if gold is None:
        return (out and any(w.type=='tool.withhold' for w in bot.calls)
                and info.get('status') in ('unknown','conflict','multiple')) or False
    return (out==gold and any(w.type=='tool.answer' for w in bot.calls) and bool(info.get('proofs')))


def evaluate():
    bot=open_chat(MODEL,strategy='toolVSS')
    bot.keep_unanswered=False  # frozen E48 behavior
    report={}
    grouped=defaultdict(Counter)
    fails=defaultdict(list)
    paired=defaultdict(list)
    for family,gid,facts,q,gold in json.loads((WORK/'test.json').read_text()):
        bot.reset()
        got=msg(bot,facts+[q])
        counts=grouped[family]
        ok=judged(bot,got,gold)
        counts['attempts']+=1
        counts['correct']+=int(ok)
        counts['infer']+=int(any(x.type=='tool.infer' for x in bot.calls))
        counts['empty']+=int(not got)
        counts['unsupported_claim']+=int(bool(got) and got!=gold and any(x.type=='tool.answer' for x in bot.calls))
        if not ok and len(fails[family])<3:
            fails[family].append([facts,q,gold,got,[w.type for w in bot.calls],bot.explanation.get('reasoning',{}).get('status')])
        if family=='join':
            paired[gid].append(ok)
    report['single']=dict(grouped)
    report['paired']=dict(n=len(paired),both=sum(all(x) for x in paired.values()))
    print('reason',report,flush=True)
    turns=Counter()
    for key in ('direct','scope'):
        for mask in (False,True):
            score=Counter()
            bot.kb['mask_cues']=mask
            for kind,text,target in moods('test'):
                if key!=kind:
                    continue
                bot.reset()
                out=msg(bot,[text])
                group=next((w.get('group') for w in bot.history.values() if w.type=='dialog.ready'),None)
                score['n']+=1
                score['correct_group']+=int(group==target)
                score['positive_or_negative']+=int(group in ('positive','negative'))
                score['assessed']+=int('affect' in bot.explanation)
                score['empty']+=int(not out)
                if group!=target and not mask and len(fails[key])<3:
                    fails[key].append([text,target,out])
            report[key+('_masked' if mask else '')]=score
    bot.kb['mask_cues']=False
    for text,sop,target,family in held():
        bot.reset()
        result=bot.respond(dict(role='user',circuits=[sop]))
        out=result['text']
        group=next((w.get('group') for w in bot.history.values() if w.type=='dialog.ready'),None)
        cat='follow' if family=='follow' else 'social'
        scores=report.setdefault(cat,Counter())
        scores['n']+=1
        scores['correct_group']+=int(group==family)
        scores['exact']+=int(out==target)
        scores['empty']+=int(not out)
        scores['same_head']+=int(group=='follow' and bot.explanation['source'][1]==target[:-1].split()[-1])
        if group!=family and len(fails[cat])<3:
            fails[cat].append([text,target,out])
    print('dialogue',report['direct'],report['scope'],report['follow'],report['social'],flush=True)
    # Closed loop. Do not inject successful prior calls or correct the replies.
    paired=defaultdict(list)
    for family,gid,facts,q,gold in json.loads((WORK/'test.json').read_text()):
        if not facts:
            continue
        bot.reset()
        intermediate=[msg(bot,[text]) for text in facts]
        got=msg(bot,[q])
        clean=all(t in [bot.surfaces[s]['output'] for s in bot.kb['phrases']['confirm']] for t in intermediate)
        ok=judged(bot,got,gold)
        score=report.setdefault('session',{}).setdefault(family,Counter())
        score['n']+=1
        score['final']+=int(ok)
        score['all']+=int(ok and clean)
        if family=='join':
            paired[gid].append(ok)
        if not ok and len(fails['sessions'])<4:
            fails['sessions'].append([facts,intermediate,q,gold,got])
    report['sessions_paired']=dict(n=len(paired),both=sum(all(x) for x in paired.values()))
    report['examples']=fails
    report['model']=hashlib.sha256(MODEL.read_bytes()).hexdigest()
    (ROOT/'evaluation.json').write_text(json.dumps(report,indent=2)+'\n')
    print('sessions',report['sessions_paired'],flush=True)


if __name__=='__main__':
    import sys
    warm() if '--warm' in sys.argv else evaluate()
