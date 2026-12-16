"""Post-score diagnostics. Do not change the offers, the policy, or the score."""
from collections import Counter
from urllib.parse import parse_qsl
import json
import numpy as np

from freeze import load
from client import LEVELS
from world import HERE, FIELDS
from trial import STYLES
from variation import places
from wirevm.tools.discourse import surface
from wirevm.tools.shared_names import SharedNames

if __name__=='__main__':
    specs = json.loads((HERE/'frozen.json').read_text())
    report = json.loads((HERE/'results.json').read_text())
    goals = {r['goal']:r for r in load('goals',specs['manifests']['goals'])}
    turns = load('turns',report['manifests']['turns'])
    openings = load('openings',report['manifests']['openings'])
    scores = load('scores',report['manifests']['scores'])
    with np.load('models/toolVSS/conditional-reads.npz',allow_pickle=False) as z:
        learned = SharedNames.load(z['names'].tobytes()).table
    aliases = places()
    counts = {}
    for style in STYLES:
        available = {r['goal'] for r in openings if r['level']=='complete' and
                     r['style']==style and int(r['ready'])}
        subset = [r for r in scores if r['level']=='complete' and r['style']==style and
                  r['policy']=='toolVSS' and r['goal'] in available]
        counts[style] = {'first_given_valid_option':dict(Counter(
            'asked' if int(r['questions']) else r['outcome'] for r in subset))}
        for level in LEVELS:
            bypolicy = {}
            for policy in ('toolVSS','required','confirm','Qwen4'):
                group = [r for r in turns if r['style']==style and r['level']==level and
                         r['outcome'] and r['policy']==policy]
                assert len(group)==96
                reasons = Counter()
                for row in group:
                    goal = goals[row['goal']]
                    if row['outcome']!='wrong':
                        reasons[row['outcome']] += 1
                        continue
                    args = dict(parse_qsl(row['arguments'],keep_blank_values=True))
                    diff = {k for k in FIELDS if args.get(k,'')!=goal[k]}
                    default = dict(seating_class='Economy',number_of_tickets='1',airlines='dontcare')
                    proper = row['method']==goal['method'] and all(
                        k in FIELDS or v==default.get(k) for k,v in args.items())
                    if (proper and diff and diff<=set(FIELDS[:2]) and
                            all(aliases.get(args.get(k,'').casefold())==goal[k] for k in diff)):
                        seen = all(learned.get(surface(args[k]))==goal[k] for k in diff)
                        reasons['only_place_alias_train' if seen else 'only_place_alias_other'] += 1
                    else:
                        reasons['other_wrong'] += 1
                bypolicy[policy] = dict(reasons)
            counts[style][level] = bypolicy
    print(json.dumps(counts['varied'],indent=2))
    (HERE/'diagnostic.json').write_text(json.dumps(counts,indent=2)+'\n')
