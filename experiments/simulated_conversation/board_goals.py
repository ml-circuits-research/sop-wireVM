"""Private drawing outcomes. No utterance, syntax, action or pointer leaves the sampler."""
import csv
import gzip
import json
from hashlib import sha256
from io import StringIO
from pathlib import Path
import random

from wirevm.sop import parse

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2]/'sop-llm-dataset/dataset/assistant/editor-circuits-v1'
FAMILIES = ('arrow-reversal', 'arrow-source', 'arrow-destination', 'arrow-label',
            'arrow-appearance', 'group', 'ungroup', 'chart-correction', 'chart-removal',
            'undo', 'redo', 'duplicate', 'relative-position', 'swap', 'dimensions')


def training_values():
    """Use train-only shards. The chart examples live in the middle of generated."""
    index = DATA/'manifest.csv'
    if sha256(index.read_bytes()).hexdigest()!=json.loads((DATA/'edition.json').read_text())['manifest']:
        raise ValueError('Invalid circuit manifest')
    with index.open() as file:
        train = {(r['source'],r['part']):r for r in csv.DictReader(file) if r['split']=='train'}
    labels, colours, styles, amounts, sizes = set(), set(), set(), set(), set()
    for source, part in [('studio-connections','00000.csv.gz'), ('generated','00180.csv.gz'),
                         ('studio-resizing','00000.csv.gz')]:
        manifest = train[source,part]
        raw = gzip.decompress((DATA/source/'train'/part).read_bytes())
        if sha256(raw).hexdigest()!=manifest['sha256']:
            raise ValueError(f'Invalid training shard {source}/{part}')
        for row in csv.DictReader(StringIO(raw.decode())):
            if row['source']!=source or row['split']!='train':
                raise ValueError('Unexpected source or split')
            if source!='studio-resizing':
                for wire in parse(row['initial_world']):
                    if wire.type=='draw.node' and wire.get('label').isalpha():
                        labels.add(wire.get('label'))
                    if wire.type=='draw.view' and wire.get('colour')!='grey':
                        colours.add(wire.get('colour'))
            for w in parse(row['calls']):
                def literal(key):
                    return w.get(key).removeprefix('literal.')
                if w.type=='tool.draw-set' and w.get('property')=='p.style':
                    styles.add(literal('value'))
                if w.type=='tool.draw-bar':
                    amounts.add(int(literal('amount')))
                if w.type=='tool.draw-dimensions':
                    sizes.add((int(literal('width')),int(literal('height'))))
    return tuple(sorted(pool) for pool in (labels,colours,styles,amounts,sizes))


def generate(seed, count):
    labels, colours, lines, amounts, sizes = training_values()
    styles = (HERE/'styles.txt').read_text().splitlines()
    for i in range(count):
        if i%len(FAMILIES)==0:
            families = list(FAMILIES)
            random.Random(f'board/{seed}/cycle/{i}').shuffle(families)
        family = families[i%len(families)]
        rng = random.Random(f'board/{seed}/{i}/{family}')
        a,b,c = rng.sample(labels,3)
        first, second = rng.sample(colours,2)
        x,y,z = rng.sample(amounts,3)
        nodes, arrows = [dict(label=a),dict(label=b)], []
        if family.startswith('arrow-'):
            arrows = [[a,b]]
            if family=='arrow-label':
                change = dict(finalArrow=dict(label=c))
            elif family=='arrow-appearance':
                change = dict(finalArrow=dict(style=rng.choice(lines),colour=first))
            else:
                change = dict(sameArrowInitiallyFromTo=[a,b])
                if family!='arrow-reversal':
                    nodes.append(dict(label=c))
                arrows = [{'arrow-reversal':[b,a], 'arrow-source':[c,b],
                           'arrow-destination':[a,c]}[family]]
        elif family in ('group','ungroup'):
            group = dict(label=c,members=[a,b])
            change = dict(finalGroup=group) if family=='group' else dict(earlierGroupNowSeparate=group)
        elif family=='chart-correction':
            nodes = []
            change = dict(chart=dict(initial=[[a,x],[b,y]],final=[[a,z],[b,y]]))
        elif family=='chart-removal':
            nodes = [dict(label=c)]
            change = dict(chart=dict(initial=[[a,x],[b,y]],final=[],keepNode=c))
        elif family in ('undo','redo'):
            nodes = [dict(label=a,colour=first if family=='undo' else second)]
            change = {family+'ColourChange':dict(node=a,initial=first,changedTo=second)}
        elif family=='duplicate':
            nodes = [dict(label=a,colour=first),dict(label=a+' copy',colour=first)]
            change = dict(duplicate=dict(original=a,copy=a+' copy'))
        elif family=='relative-position':
            change = dict(move=dict(node=b,anchor=a,to=rng.choice(['above','below'])))
        elif family=='swap':
            change = dict(exchangePositionsOfLeftAndRight=[a,b])
        elif family=='dimensions':
            nodes = [dict(label=a)]
            width,height = rng.choice(sizes)
            change = dict(pixelSize=dict(node=a,width=width,height=height))
        else:
            raise ValueError(family)
        yield dict(family='board-'+family,style=rng.choice(styles),entities=[],questions=[],
                   nodes=nodes,arrows=arrows,changes=change)
