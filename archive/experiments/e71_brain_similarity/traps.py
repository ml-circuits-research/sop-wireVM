"""Frozen E45 truth contrasts with a positive passive for each reference."""
import json
from inputs import traps, WORK
from paired import ARMS, THRESHOLD, measure, store
from stars71 import Bank
from wirevm.tools.brain_similarity import lexical

ERRORS = ('reversed','actor','relation','negated')


def main():
    bank = Bank('trap')
    tokens = {}
    for path in WORK.glob('trap*.jsonl'):
        with path.open() as f:
            for line in f:
                item = json.loads(line)
                tokens[item['text']] = item['words']
    trace, relative = [],[]
    for i,(group,_,p) in enumerate(traps()):
        a = p['reference']
        scores = {}
        for kind in ('passive',*ERRORS):
            b = p[kind]
            sims = [lexical(tokens[a],tokens[b])]+[bank.cosine(x,a,b) for x in ARMS[1:]]
            scores[kind] = sims
            trace.append([i,group,kind,a,b,*sims])
        relative.append([group,*(scores['passive'][j]>max(scores[k][j] for k in ERRORS) for j in range(5))])
    results = {'strict':measure(relative,71005)}
    assert len(relative)==1000 and len(trace)==5000
    for name in ('passive',*ERRORS,'false'):
        results[name] = measure(([r[1],*(s>=THRESHOLD for s in r[5:])] for r in trace
                                 if r[2]==name or name=='false' and r[2] in ERRORS),71005)
    store('traps',results,['index','group','kind','reference','comparison',*ARMS],trace,threshold=THRESHOLD)


if __name__=='__main__':
    main()
