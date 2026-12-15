"""Frozen-weight interventions. No task hint, no forced first call and no retries."""
import hashlib,json,random
from collections import Counter,defaultdict
from pathlib import Path

from benchmark import MODEL,msg,judged
from emotions import WORK
from wirevm.converse import open_chat
from wirevm.tools import conversation as c

ROOT=Path(__file__).parent
PROMPTS=['What is the address?', 'What is its address?', 'And the address?', 'Can you tell me the address?',
         'What is the city?', 'Which city is it in?', 'And the city?', 'Can you tell me the city?']


def catalog(bot):
    path=WORK.parent/'e41/fixtures.json'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=json.loads((ROOT.parent/'e41_route/fixtures.json').read_text())['sha256']:
        raise ValueError('unexpected catalog')
    d=json.loads(path.read_text())
    keys=list(range(len(d['catalog'])))
    random.Random(2001).shuffle(keys)
    keys=keys[-100:]
    bot.reader.read(sorted({d['catalog'][i][k]+'.' for i in keys for k in ('city','address')}),jobs=4,chunk=60)
    counts=Counter()
    failures=[]
    for i,k in enumerate(keys):
        a=d['catalog'][k]
        b=next(d['catalog'][x] for x in keys[i+1:]+keys[:i]
               if all(a[t]!=d['catalog'][x][t] for t in ('address','city')))
        field,other=('address','city')[::1 if i%2==0 else -1]
        q=PROMPTS[4*(i%2)+(i//2)%4]
        triple=[]
        for action,visible in [('reuse',[('k.a',field)]),('lookup',[('k.a',other)]),
                               ('disambiguate',[('k.a',field),('k.b',field)])]:
            for changed in ([False,True] if action=='lookup' else [False]):
                bot.reset()
                record=dict(a)
                if changed:
                    record[field]=b[field]
                bot.attach_results({'k.a':record,'k.b':b},visible)
                result=bot.respond(dict(role='user',circuits=[d['query'][q]]))
                expected=record[field]+'.' if len(visible)==1 else d['clarify']
                proof=('k.a',field) if len(visible)==1 else None
                types=[w.type for w in bot.calls]
                ok=(bot.evidence==proof and result['text']==expected and
                    types==['tool.inspect','tool.'+action,'tool.say','tool.halt'])
                if not changed:
                    triple.append(ok)
                label='hidden_value_changed' if changed else action
                counts[label]+=int(ok)
                if not ok and len(failures)<3:
                    failures.append([q,label,result['text'],types])
        counts['all_three']+=int(all(triple))
        counts['records']+=1
    return dict(counts=counts,misses=failures)


def analyze(bot):
    result=defaultdict(Counter)
    pairs=defaultdict(lambda:defaultdict(list))
    tests=json.loads((WORK/'test.json').read_text())
    reason=c.reasoner()
    for task,gid,facts,q,gold in tests:
        if task!='join':
            continue
        # These interventions use the same two links. A type stated by the
        # user replaces the species to isolate lexical coverage. No gold name
        # is fed to a call. Bicycle remains outside the mammal branch.
        direct=[x[:x.index(' is ')]+' is a mammal.' if ' is ' in x and not x.endswith(' bicycle.') else x for x in facts]
        links=[x for x in facts if ' is ' not in x]
        for condition,world,expected in [('species',facts,gold),('explicit',direct,gold),('missing',links,None)]:
            seq=bot.reader.read(world+[q])
            proof=reason.ask(seq[:-1],seq[-1])
            score=result[condition]
            score['n']+=1
            score['engine_'+proof['status']]+=1
            oracle=(proof['status']=='supported' and proof['bindings']==[gold[:-1]]) if expected else proof['status']=='unknown'
            score['tool_correct']+=int(oracle)
            bot.reset()
            out=msg(bot,world+[q])
            ok=judged(bot,out,expected)
            score['correct']+=int(ok)
            score['first_infer']+=int(bool(bot.calls) and bot.calls[0].type=='tool.infer')
            score['empty']+=int(not out)
            score['factual_answer']+=int(any(w.type=='tool.answer' for w in bot.calls))
            pairs[condition][gid].append(ok)
            bot.reset()
            for fact in world:
                msg(bot,[fact])
            out=msg(bot,[q])
            score['session_correct']+=int(judged(bot,out,expected))
    for cond,groups in pairs.items():
        result[cond]['paired_both']=sum(all(v) for v in groups.values())
    return result


def run():
    bot=open_chat(MODEL,strategy='toolVSS')
    bot.keep_unanswered=False  # frozen E48 behavior
    report=dict(checkpoint=hashlib.sha256(MODEL.read_bytes()).hexdigest())
    report['catalog']=catalog(bot)
    print(report['catalog'],flush=True)
    report['reasoning']=analyze(bot)
    print(report['reasoning'],flush=True)
    (ROOT/'results.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    run()
