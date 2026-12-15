"""Semantic-points, small check: a control with no learning and no syntax. TF-IDF of the plain text of the last turn
(or of the whole context) against the same 100 candidates and the same 5,000 test examples as run.py.

  python3 -I tfidf_control.py [frames.pkl]
"""
import os, sys, pickle, json, re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

OUT = os.environ.get('SP_OUT', 'out').rstrip('/') + '/'
frames = sys.argv[1] if len(sys.argv) > 1 else OUT + 'frames.pkl'
data = pickle.load(open(frames, 'rb'))
train_texts = [text for _, turns in data['train'] for _, text, _ in turns]
tmeta, tconvs = [], []
for item, turns in data['test']:
    ids = []
    for role, text, _ in turns:
        ids.append(len(tmeta)); tmeta.append((role, text))
    tconvs.append(ids)
del data

K = 4
tctx, tflag, ttgt = [], [], []
for ids in tconvs:                                   # same construction as examples() in run.py
    for t in range(1, len(ids)):
        c = ids[max(0, t - K):t]
        f = [1 if tmeta[i][0] == tmeta[ids[t]][0] else 2 for i in c]
        pad = K - len(c)
        tctx.append([0] * pad + c); tflag.append([0] * pad + f); ttgt.append(ids[t])
tctx, tflag, ttgt = np.asarray(tctx), np.asarray(tflag), np.asarray(ttgt)

norm = lambda s: re.sub(r'[^a-z0-9 ]', '', s.lower()).strip()
rng = np.random.default_rng(20261215)                # the same panel as run.py
pick = rng.choice(len(ttgt), size=min(5000, len(ttgt)), replace=False)
texts = np.array([norm(m[1]) for m in tmeta])
cands = np.zeros((len(pick), 100), dtype=np.int64)
for n, e in enumerate(pick):
    cands[n, 0] = ttgt[e]
    got = 1
    while got < 100:
        j = int(rng.integers(len(tmeta)))
        if texts[j] != texts[ttgt[e]] and len(texts[j]) > 0:
            cands[n, got] = j; got += 1
conv_of = {i: ids for ids in tconvs for i in ids}

vec = TfidfVectorizer(sublinear_tf=True).fit(train_texts)
T = vec.transform([m[1] for m in tmeta])             # rows are L2-normalised

def measure(queries):
    Q = vec.transform(queries)
    first = top5 = same = 0; chance = 0.0
    same2 = used2 = 0; chance2 = 0.0
    for n, e in enumerate(pick):
        s = (T[cands[n]] @ Q[n].T).toarray().ravel()
        r = int((s[1:] >= s[0]).sum()) + 1            # ties count against us
        first += r == 1; top5 += r <= 5
        others = [i for i in conv_of[ttgt[e]] if i != ttgt[e] and texts[i] != texts[ttgt[e]]]
        if others:
            so = (T[others] @ Q[n].T).toarray().ravel()
            same += s[0] > so.max(); chance += 1 / (len(others) + 1)
        shown = set(tctx[e][tflag[e] > 0].tolist())
        rest = [i for i in others if i not in shown]   # the turns the query was built from are not candidates
        if rest:
            so = (T[rest] @ Q[n].T).toarray().ravel()
            used2 += 1; same2 += s[0] > so.max(); chance2 += 1 / (len(rest) + 1)
    k = len(pick)
    return {'first %': round(100 * first / k, 2), 'top5 %': round(100 * top5 / k, 2),
            'same conversation first %': round(100 * same / k, 2), 'same conversation chance %': round(100 * chance / k, 2),
            'same conversation, shown turns left out': {'first %': round(100 * same2 / used2, 2),
                                                        'chance %': round(100 * chance2 / used2, 2), 'examples': used2}}

last = [tmeta[tctx[e, -1]][1] for e in pick]
whole = [' '.join(tmeta[i][1] for i, f in zip(tctx[e], tflag[e]) if f > 0) for e in pick]
out = {'test_examples': int(len(pick)), 'tf-idf, last turn': measure(last), 'tf-idf, whole context': measure(whole)}
json.dump(out, open(OUT + 'result-tfidf-control.json', 'w'), indent=1)
print(json.dumps(out, indent=1))
