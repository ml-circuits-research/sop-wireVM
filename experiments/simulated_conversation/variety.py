"""Draw outcomes, subjects and styles independently. Never supply a target utterance or call."""
import random
from pathlib import Path

from goals import rows, pools

HERE = Path(__file__).parent

def varied(seed, count):
    design = rows(HERE/"variety.csv")
    styles = (HERE/"styles.txt").read_text().splitlines()
    source = pools()
    values = {r['field']:r['values'].split() for r in rows("experiments/editor/dialogue/values.csv")}
    values.update(name=source['names'], city=source['cities'], place=source['cities'],
                  colour=source['colours'], companion=source['names'])
    for i in range(count):
        r = design[i%len(design)]
        rng = random.Random(f"varied/{seed}/{i}")
        g = dict(family=r['family'], nodes=[], arrows=[], entities=[], questions=[],
                 style=rng.choice(styles))
        if r['kind']:
            kind = r['kind']
            role = None if kind=='self' else rng.choice(source['nouns'][kind])
            fields = list(filter(None, (r['first'], r['second'])))
            initial = {f:rng.choice(values[f]) for f in fields}
            update = r['correct']
            correction = {update:rng.choice([v for v in values[update] if v!=initial[update]])} if update else {}
            g['entities'].append(dict(role=role,category='person' if role is None else kind,
                                      initial=initial,correction=correction,recall=fields))
        if int(r['library']):
            g['questions'] = rng.sample(source['capitals'],int(r['library']))
        board = r['board']
        if board:
            a,b,c = rng.sample(source['labels'],3)
            g['nodes'] = [dict(label=a),dict(label=b)]
            if board=='layout':
                g['nodes'].append(dict(label=c))
                g['board'] = dict(layout=rng.choice(['grid','column','ring','tree','flow']))
            elif board=='links':
                g['arrows'] = [rng.choice([[a,b],[b,a]])]
                g['nodes'][1]['shape'] = rng.choice(source['shapes'])
            elif board=='rename':
                g['board'] = dict(original=c, renameTo=a)
                g['arrows'] = [[a,b]]
            elif board=='select':
                g['nodes'][1]['colour'] = rng.choice([x for x in source['colours'] if x!='grey'])
                g['board'] = dict(finalSelection=a)
            elif board=='delete':
                g['board'] = dict(temporary=c)
            elif board=='place':
                g['board'] = dict(below=b, anchor=a)
            else:
                raise ValueError(board)
        yield g
