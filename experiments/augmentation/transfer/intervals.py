"""Paired strict-effect rates with whole-session bootstrap intervals."""
from collections import defaultdict

import numpy as np

TAGS = ('reference','correction','return','multipart','other')


def compare(rows, left, right, *, seed=731, draws=5000):
    by_session = defaultdict(lambda: [0,0,0])
    both = 0
    for row in rows:
        a,b = row[left],row[right]
        if type(a) is not bool or type(b) is not bool:
            raise ValueError('Missing strict effect verdict')
        group = by_session[row['session']]
        group[0] += a
        group[1] += b
        group[2] += 1
        both += a and b
    if not by_session:
        return None
    counts = np.array([by_session[k] for k in sorted(by_session)], dtype=np.int64)
    a,b,n = map(int, counts.sum(axis=0))
    size = len(counts)
    interval = None
    if size>=2:
        # The denominator changes when the sampled sessions have different lengths.
        rng = np.random.default_rng(seed)
        deltas = []
        for offset in range(0,draws,128):
            weights = rng.multinomial(size, np.full(size,1/size), size=min(128,draws-offset))
            first,second,total = (weights @ counts).T
            deltas.extend(100*(second-first)/total)
        interval = np.quantile(deltas,[.025,.975]).tolist()
    return dict(sessions=size,requests=n,success={left:a,right:b},percent={left:100*a/n,right:100*b/n},
                both=both,left_only=a-both,right_only=b-both,neither=n-a-b+both,
                right_minus_left_pp=100*(b-a)/n,bootstrap95_pp=interval)


def summarize(rows):
    if len({(r['session'],r['turn']) for r in rows})!=len(rows):
        raise ValueError('Duplicate transfer request')
    pairs=(('base_own','candidate_own'),('base_restored','candidate_restored'),
           ('base_own','base_restored'),('candidate_own','candidate_restored'))
    return {category:{left+'__'+right:compare(group,left,right) for left,right in pairs}
            for category in ('all',*TAGS)
            for group in [[r for r in rows if category=='all' or category in r['categories']]]}
