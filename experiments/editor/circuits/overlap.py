"""Describe wording reuse and exact session overlap. Never drop a row or tune the split."""
from collections import Counter,defaultdict
from hashlib import sha256
import json
from shared import WORK, episodes, fingerprint, normalized, specification


def key(*parts):
    return sha256(json.dumps(parts,ensure_ascii=False,separators=(',',':')).encode()).digest()


def inspect():
    report={}
    for split in ('train','dev','test'):
        rows=Counter()
        subjects=defaultdict(Counter)
        texts=set()
        forms=set()
        sessions=set()
        for ep in episodes((split,)):
            first=ep[0]
            # Ignore session IDs and any regenerated features or answers.
            start=first.get('initial_world') or first['state']
            episode=key(start,[(r['text'],r['calls']) for r in ep])
            sessions.add(episode)
            rows['sessions']+=1
            if split!='train' and episode in train_sessions:rows['same_session_as_train']+=1
            for r in ep:
                if r.get('example')=='context':continue
                raw=key(r['text'])
                form=key(normalized(r['text']))
                texts.add(raw)
                forms.add(form)
                source=subjects[r['source']]
                source['requests']+=1
                rows['requests']+=1
                if split!='train':
                    source['same_text']+=int(raw in train_texts)
                    source['same_normalized']+=int(form in train_forms)
                    rows['same_text']+=int(raw in train_texts)
                    rows['same_normalized']+=int(form in train_forms)
        counts=specification()['counts']
        if (rows['sessions'],rows['requests'])!=(counts[split+'.sessions'],counts[split+'.turns']):
            raise ValueError('Incomplete split '+split)
        if split=='train':
            train_sessions,train_texts,train_forms=sessions,texts,forms
        else:
            rows.setdefault('same_session_as_train',0)
        rows.update(distinct_text=len(texts),distinct_normalized=len(forms),distinct_sessions=len(sessions))
        print(split,rows,flush=True)
        report[split]=dict(rows,sources=subjects)
    (WORK/'overlap.json').write_text(json.dumps(dict(dataset=fingerprint(),splits=report),indent=2,sort_keys=True)+'\n')


if __name__=='__main__':inspect()
