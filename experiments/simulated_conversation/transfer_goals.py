"""Private evaluation outcomes. No utterances, plans, role IDs or examples for the policy."""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import random

from wirevm.sop import parse
from wirevm.tools.role_types import from_wordnet

if __package__:
    from .board_goals import training_values
    from .goals import pools, rows
else:
    from board_goals import training_values
    from goals import pools, rows


FAMILIES = ('transfer-reference', 'transfer-correction', 'transfer-return', 'transfer-composite')
KEYS = ('names', 'cities', 'roles', 'objects', 'labels')


def digest(data):
    return sha256(json.dumps(data, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def excluded(source):
    """Exclude the union across roles, also when the same string serves another purpose."""
    board_labels, *_ = training_values()
    values = set(board_labels)
    for key in ('names', 'cities', 'labels', 'colours', 'shapes'):
        values.update(source[key])
    for group in source['nouns'].values():
        values.update(group)
    for fact in source['capitals']:
        values.update((fact['term'], fact['value']))
    for row in rows('experiments/editor/dialogue/values.csv'):
        values.update(row['values'].split())
    for row in rows('experiments/editor/client-pools.csv'):
        values.add(row['value'])
    return {v.casefold() for v in values}


@lru_cache(maxsize=1)
def inventory():
    source = pools()
    forbidden = excluded(source)
    used = set(forbidden)
    types = from_wordnet()
    provenance = {k:{} for k in KEYS}
    relatives, occupations = [], []

    def add(key, text, wire, subset=None):
        if not text or not text.isascii() or not text.isalpha() or text.casefold() in used:
            return
        used.add(text.casefold())
        provenance[key][text] = wire.id
        if subset is not None:
            subset.append(text)

    def shards(world, pattern):
        for path in sorted(Path('worlds', 'k.'+world, 'shards').glob(pattern+'.sop')):
            yield from parse(path.read_text(encoding='utf-8'))

    # Use whole WordNet lines only for the imported person senses. Here is_a
    # restricts the kinds of relations to ones someone can plausibly have.
    for path in sorted(Path('worlds/k.words/shards').glob('*.sop')):
        lines = (line for line in path.read_text().splitlines() if 'supersense=noun.person' in line)
        for wire in parse('\n'.join(lines)):
            word = wire.get('word')
            if (wire.type!='k.words.sense' or wire.get('n')!='1' or not word
                    or word!=word.lower() or types.get(word)!='person'):
                continue
            parent = wire.get('is_a')
            if parent in ('kinsman','kinswoman','stepparent','grandchild'):
                add('roles',word,wire,relatives)
            if parent in ('adviser','professional','educator','doctor','lawyer'):
                add('roles',word,wire,occupations)
    for family in ('home','household'):
        for wire in shards('objects',family):
            if wire.type=='k.objects.object' and types.get(wire.get('name'),'object')=='object':
                add('objects',wire.get('name'),wire)
    for wire in shards('animals','birds'):
        if wire.type=='k.animals.animal' and types.get(wire.get('name'))=='animal':
            add('labels',wire.get('name').title(),wire)
    for wire in shards('geo','psys2-cities-*'):
        if wire.type=='k.geo.city' and wire.get('name').istitle():
            add('cities',wire.get('name'),wire)
    for wire in shards('people','given-names-*'):
        if wire.type=='k.people.given_name' and wire.get('band')=='very common' and wire.get('name').istitle():
            add('names',wire.get('name'),wire)
    subjects = {k:sorted(v) for k,v in provenance.items()}
    subjects.update(relatives=sorted(relatives),occupations=sorted(occupations),
                    colours=sorted(set(source['colours'])-{'grey'}))
    if not all(subjects.values()):
        raise ValueError('Empty transfer inventory')
    return subjects, provenance, forbidden


def entity(role,category,initial,recall,correction=None):
    return dict(role=role,category=category,initial=initial,correction=correction or {},recall=recall)


def generate(seed, count):
    if count<1:
        raise ValueError('Expected positive count')
    source, _, _ = inventory()
    for index in range(count):
        if index%len(FAMILIES)==0:
            families = list(FAMILIES)
            random.Random(f'transfer/{seed}/cycle/{index}').shuffle(families)
        family = families[index%len(families)]
        rng = random.Random(f'transfer/{seed}/{index}/{family}')
        g = dict(family=family,entities=[],nodes=[],arrows=[],questions=[])
        relative, professional = (rng.choice(source[k]) for k in ('relatives','occupations'))
        name = rng.choice(source['names'])
        x,y = rng.sample(source['cities'],2)
        one,two = rng.sample(source['objects'],2)
        first,second,third = rng.sample(source['colours'],3)
        a,b,c = rng.sample(source['labels'],3)
        if family=='transfer-reference':
            # Both people have a city. Remembering only the last value will not suffice.
            g['entities'] = [entity(relative,'person',dict(city=x),['city']),
                             entity(professional,'person',dict(name=name,city=y),['name','city'])]
            rng.shuffle(g['entities'])
            g['style'] = 'Refer back naturally with pronouns or short follow-ups when the intended person is clear.'
        elif family=='transfer-correction':
            g['entities'] = [entity(one,'object',dict(colour=first),['colour'],dict(colour=third)),
                             entity(two,'object',dict(colour=second),['colour'])]
            if rng.choice((True,False)):
                g['entities'][1]['correction'] = dict(colour=first)
            g['style'] = 'Bring up both things before correcting an earlier detail. Check each of them afterwards.'
        elif family=='transfer-return':
            g['entities'] = [entity(professional,'person',dict(name=name,city=x),['name','city'])]
            g['nodes'] = [dict(label=a),dict(label=b)]
            g['board'] = dict(original=c,renameTo=a)
            g['arrows'] = [rng.choice([[a,b],[b,a]])]
            if rng.choice((True,False)):
                g['nodes'][1]['colour'] = first
            g['style'] = 'Interrupt work on the diagram with personal details, return to the unfinished drawing, then revisit what you told the assistant.'
        else:
            g['nodes'] = [dict(label=a,colour=first),dict(label=b,colour=second),dict(label=c)]
            g['arrows'] = rng.choice([[[a,b],[b,c]],[[a,b],[a,c]],[[a,c],[b,c]]])
            if rng.choice((True,False)):
                g['board'] = dict(below=c,anchor=a)
            g['style'] = 'Combine related changes in a single request at least once. Leave some edits for a follow-up.'
        yield g


def configuration(goal):
    """Fingerprint role structure and board topology without any individual names or values."""
    nodes = {n['label']:i for i,n in enumerate(goal['nodes'])}
    return dict(entities=[(e['category'],sorted(e['initial']),sorted(e['correction']),sorted(e['recall']))
                          for e in goal['entities']],
                nodes=[sorted(n) for n in goal['nodes']],
                arrows=[[nodes[a],nodes[b]] for a,b in goal['arrows']],
                board={k:nodes.get(v,'earlier') for k,v in goal.get('board',{}).items()})


def manifest(seed, count):
    goals = list(generate(seed,count))
    _, provenance, forbidden = inventory()
    held = {key:set() for key in KEYS}
    for goal in goals:
        held['labels'].update(node['label'] for node in goal['nodes'])
        if 'original' in goal.get('board',{}):
            held['labels'].add(goal['board']['original'])
        for e in goal['entities']:
            held['roles' if e['category']=='person' else 'objects'].add(e['role'])
            for key in ('name','city'):
                if key in e['initial']:
                    held['names' if key=='name' else 'cities'].add(e['initial'][key])
    held_out = {k:sorted(v) for k,v in held.items()}
    overlap = sorted({n.casefold() for rows in held_out.values() for n in rows} & forbidden)
    if overlap:
        raise ValueError(f'Simulator identity overlap: {overlap}')
    sessions = [dict(index=i,family=g['family'],goal_sha256=digest(g),configuration_sha256=digest(configuration(g)))
                for i,g in enumerate(goals)]
    return dict(format='simulated-transfer-v1',seed=str(seed),count=count,goals_sha256=digest(goals),
                configuration_sha256=digest([configuration(g) for g in goals]),
                families=Counter(g['family'] for g in goals),held_out=held_out,overlap=overlap,
                sources={k:{v:provenance[k][v] for v in vs} for k,vs in held_out.items()},
                forbidden_count=len(forbidden),forbidden_sha256=digest(sorted(forbidden)),
                sessions=sessions)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('seed')
    p.add_argument('count',type=int)
    p.add_argument('--manifest',action='store_true')
    a = p.parse_args()
    print(json.dumps(manifest(a.seed,a.count) if a.manifest else list(generate(a.seed,a.count)),ensure_ascii=False))
