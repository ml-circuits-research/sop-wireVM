"""Count turns, unique requests, full target strings and operation sequences separately."""
from collections import Counter
import json, re, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'experiments/editor'))
from shared import episodes

for part in ('train','dev','test'):
    texts,calls,paths=set(),set(),Counter()
    sessions=single=context=0
    for rows in episodes((part,)):
        sessions+=1
        single+=len(rows)==1
        for row in rows:
            if row['example']=='context':
                context+=1
                continue
            texts.add(row['text'])
            calls.add(row['calls'])
            seq=' '.join(re.findall(r'@t\d+ (tool\.[a-z-]+)',row['calls']))
            if not seq:raise ValueError(row['calls'])
            paths[seq]+=1
    print(json.dumps(dict(part=part,turns=sum(paths.values()),context=context,sessions=sessions,
        single_turn=single,texts=len(texts),targets=len(calls),operation_sequences=len(paths),
        most_common=paths.most_common(3))))
