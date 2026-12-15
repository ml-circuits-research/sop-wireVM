"""Population audit. Read each pinned module. Keep potential matches separate from proofs."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
import json
import os
from pathlib import Path
import re
from time import perf_counter

from wirevm import corpus
from wirevm.tools.ontology import Inference, Ambiguous, OutsideFragment
from wirevm.tools.proofs import start, discover, certify
from wirevm import Refused

ROOT = Path(__file__).parent
WORK = Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))/'e47'
HEAD = re.compile(r'\bhead="([^"\\]+)"')
WORD = re.compile(r"[A-Za-z]+(?:'[a-z]+)?")
ENGINE = None


def scan(i):
    name = f'scale-soda-{i:04}'
    counts, frames = Counter(),Counter()
    with gzip.open(WORK/f'{i:03}.csv.gz','wt',newline='') as f:
        out = csv.writer(f,lineterminator='\n')
        out.writerow(['id','turn','shape','source','target'])
        for uid,split,ts in corpus.load(name):
            if split!='train':
                continue
            counts['sessions'] += 1
            for n,(x,y) in enumerate(zip(ts,ts[1:])):
                counts['turns'] += 1
                counts['alternating'] += int(x['role']!=y['role'])
                if len(y['texts'])==1:
                    counts['single_sentence'] += 1
                    counts['phrase_bank'] += int(y['text'] in BANK)
                # Necessary conditions for a who clause, over all input sentences.
                for q in x['circuits']:
                    if not q or 'form=interrogative' not in q:
                        continue
                    if 'head="who"' not in q.lower():
                        continue
                    counts['who_sentences'] += 1
                    if not any(v in q.lower() for v in PREDICATES):
                        continue
                    counts['who_predicate'] += 1
                    try:
                        qwire,_ = ENGINE.lift(q,'q',True)
                        if qwire.type!='logic.who':
                            continue
                    except (Ambiguous,OutsideFragment):
                        continue
                    counts['who_projected'] += 1
                    earlier = [s for prev in ts[:n] for s in prev['circuits']]
                    if not earlier:
                        continue
                    try:
                        vm = start(ENGINE,earlier,q)
                        counts['admissible_history'] += 1
                        m,_,status = discover(vm)
                        counts[status] += 1
                        if m:
                            certify(ENGINE,earlier,q,m.trace)
                            counts['proved'] += 1
                    except (Ambiguous,OutsideFragment,Refused):
                        counts['rejected'] += 1
                # Diagnostic only. Examine first-sentence questions with an explicit
                # echo of a nominal head from the other speaker's final sentence.
                target = y['texts'][0]
                if not target.endswith('?') or len(target)>80:
                    continue
                words = WORD.findall(target.lower())
                if not 1<=len(words)<=6:
                    continue
                counts['short_first_question'] += 1
                heads = set(HEAD.findall(x['circuits'][-1].lower())) if x['circuits'][-1] else set()
                same = set(words)&heads
                if not same:
                    continue
                counts['shared_head'] += 1
                shape = ' '.join('*' if w in same else w for w in words)
                if i<120:
                    frames[shape] += 1
                out.writerow([uid,n,shape,x['texts'][-1],target])
    return counts, frames


def run():
    global ENGINE, BANK, PREDICATES
    from wirevm.converse import open_chat
    import multiprocessing
    BANK = {t for _,t in open_chat(strategy='toolVSS').kb['options']}
    ENGINE = Inference()
    PREDICATES = tuple('verb="'+v+'"' for v in ENGINE.verbs)
    WORK.mkdir(exist_ok=True,parents=True)
    counts = {'development':Counter(),'held':Counter()}
    frames = Counter()
    begin = perf_counter()
    with ProcessPoolExecutor(10,mp_context=multiprocessing.get_context('fork')) as pool:
        for i,(part,shapes) in enumerate(pool.map(scan,range(145))):
            counts['development' if i<120 else 'held'].update(part)
            frames.update(shapes)
            if i%20==19:
                print(i+1,round(perf_counter()-begin,1),counts['development'],flush=True)
    report = dict(counts=counts,development_frames=frames.most_common(35))
    (ROOT/'population.json').write_text(json.dumps(report,indent=2)+'\n')
    print(counts,frames.most_common(20),flush=True)


if __name__=='__main__':
    run()
