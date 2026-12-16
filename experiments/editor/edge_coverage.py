"""Audit the choice of an existing arrow at the moment the user asked to label or style it."""
from collections import Counter
from shared import HERE, episodes, parse

counts = Counter()
for episode in episodes(('train',)):
    for row in episode:
        if 'property=$p.label' not in row['calls'] and 'property=$p.style' not in row['calls']:
            continue
        edges = {w.id for w in parse(row['state']) if w.type=='draw.edge'}
        for w in parse(row['calls']):
            k = w.get('property')
            if w.type=='tool.draw-set' and k in ('p.label','p.style') and w.get('target') in edges:
                counts[k,'all'] += 1
                if len(edges)>1:
                    counts[k,'multiple'] += 1
                if int(row['turn']):
                    counts[k,'with_history'] += 1
with (HERE/'edge-coverage.csv').open('w') as f:
    f.write('property,calls_on_existing_arrows,multiple_arrows_available,prior_turns_present\n')
    for key in ('p.label','p.style'):
        print(key,counts[key,'all'],counts[key,'multiple'],counts[key,'with_history'],file=f,sep=',')
