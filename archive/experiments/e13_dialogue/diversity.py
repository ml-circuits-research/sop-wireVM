"""Count entire assistant turns and completed training sentences, before any sampling."""
from collections import Counter
from pathlib import Path
import json
import sys
from wirevm import corpus

def profile(name):
    exchanges,answers,sentences=Counter(),Counter(),Counter()
    for _,split,ts in corpus.load(name):
        if split!='train':continue
        responses=[t for t in ts if t['role']=='assistant']
        exchanges[len(responses)]+=1
        for r in responses:
            answers[r['text']]+=1
            sentences.update(r['circuits'])
    return dict(training_dialogues=sum(exchanges.values()),exchange_histogram=dict(sorted(exchanges.items())),
                turns=answers.total(),distinct_turns=len(answers),distinct_circuits=len(sentences),
                top10_turn_fraction=round(sum(c for _,c in answers.most_common(10))/answers.total(),4),
                most_frequent=answers.most_common(5))

if __name__=='__main__':
    print(json.dumps({n:profile(n) for n in sys.argv[1:]},indent=2))
