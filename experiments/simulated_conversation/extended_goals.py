"""Longer private training outcomes. The simulated human decides wording and turn boundaries."""
import argparse
import json
from pathlib import Path
import random

if __package__:
    from .goals import pools, rows
else:
    from goals import pools, rows


FAMILIES = ('extended-dialogue', 'extended-mixed', 'extended-diagram')
HERE = Path(__file__).resolve().parent


def inventory():
    # All identities and knowledge proofs come from the same train partition
    # as the shorter scenarios. Keep even coincidental held-out answers out.
    source = pools()
    design = {r['pool']: r['values'].split() for r in rows(HERE / 'extended-pools.csv')}
    held = {v.casefold() for r in rows('tools/capabilities/identity.csv') if r['split'] != 'train'
            for k in ('names', 'places') for v in r[k].split()}
    source['capitals'] = [q for q in source['capitals']
                          if all(q[k].isascii() and q[k].casefold() not in held for k in ('term', 'value'))]
    source['styles'] = (HERE / 'styles.txt').read_text().splitlines()
    values = {r['field']: r['values'].split() for r in rows('experiments/editor/dialogue/values.csv')}
    # Additional professions are from the imported k.people role wires.
    values.update(name=source['names'], city=source['cities'], place=source['cities'],
                  work=sorted(set(values['work']) | set(source['nouns']['jobs'])),
                  colour=[v for v in source['colours'] if v not in design['exclude-colour']])
    source['values'] = values
    # Use everyday relationships which do not constrain a person's given name.
    # A profession can be someone's own work even if "my <job>" is implausible.
    source['people'] = [v for v in source['nouns']['person'] if v not in design['exclude-person']]
    source['contacts'] = [v for v in source['nouns']['social'] + source['nouns']['jobs']
                          if v in design['contact']]
    source['events'] = [v for v in source['nouns']['event'] if v not in design['exclude-event']]
    source['shapes'] = [v for v in source['shapes'] if v not in design['exclude-shape']]
    # Keep related editor labels together in a process diagram. The only
    # allowed spellings are from the training client pool, in process order.
    source['topics'] = [v for k,v in design.items() if k.startswith('topic-')]
    if any(not set(t).issubset(source['labels']) for t in source['topics']):
        raise ValueError('Diagram topics must use training labels')
    return source


def dialogue(rng, source, mixed):
    """Two or three distinct referents. Keep their names stable across corrections."""
    nouns, values = source['nouns'], source['values']
    a, b, c = rng.sample(values['name'], 3)
    role = rng.choice(source['people'])
    other_role = rng.choice([v for v in source['contacts'] if v != role])
    field = rng.choice(('likes', 'city', 'feeling'))
    first, second, revised = rng.sample(values[field], 3)

    def entity(role, category, initial, correction=None):
        # Ask for every final fact on a subsequent turn, including the correction.
        return dict(role=role, category=category, initial=initial, correction=correction or {},
                    recall=rng.sample(list(initial), len(initial)))

    primary = entity(role, 'person', {'name': a, field: first}, {field: revised})
    # Avoid coincident role labels (e.g. dad/father) and professional
    # contradictions. One person can also be the companion on an event.
    contact = entity(other_role, 'person', {'name': b, field: second})
    when, later = rng.sample(values['time'], 2)
    occasion = entity(rng.choice(source['events']), 'event', dict(time=when, companion=a), dict(time=later))
    if mixed:
        if rng.choice((True, False)):
            other = entity(occasion['role'], 'event', dict(companion=a))
        else:
            other = entity(other_role, 'person', {field: second})
        return [primary, other]

    third = rng.choice(('occasion', 'animal', 'object', 'self'))
    if third == 'occasion':
        extra = occasion
    elif third == 'animal':
        extra = entity(rng.choice(nouns['animal']), 'animal',
                       dict(name=c, colour=rng.choice(values['colour'])))
    elif third == 'object':
        colour, new = rng.sample(values['colour'], 2)
        extra = entity(rng.choice(nouns['object']), 'object',
                       dict(colour=colour, place=rng.choice(values['place'])), dict(colour=new))
    else:
        extra = entity(None, 'person', dict(work=rng.choice(values['work']),
                                           activity=rng.choice(values['activity'])))
    return [primary, contact, extra]


def drawing(rng, source, mixed, unavailable):
    """A connected process with a later rename or a temporary node, never a fixed plan."""
    n = 2 if mixed else 4
    labels = [v for v in rng.choice(source['topics']) if v.casefold() not in unavailable]
    chosen = sorted(rng.sample(range(len(labels)), n))
    names = [labels[i] for i in chosen]
    spare = rng.choice([v for v in labels if v not in names])
    nodes = [dict(label=v) for v in names]
    # Every new endpoint connects to an earlier stage, permitting forks or a chain.
    arrows = [[rng.choice(names[:i]), names[i]] for i in range(1, n)]
    colours = rng.sample(source['values']['colour'], 1 if mixed else rng.randint(2, 3))
    shapes = rng.sample(source['shapes'], 1 if mixed else rng.randint(1, 2))
    for field, values in (('colour', colours), ('shape', shapes)):
        for node, value in zip(rng.sample(nodes, len(values)), values):
            node[field] = value

    if rng.choice((False, True)):
        board = dict(original=spare, renameTo=rng.choice(names))
    else:
        board = dict(temporary=spare)
    if rng.choice((False, True)):
        board['anchor'], board['below'] = rng.sample(names, 2)
    else:
        board['layout'] = 'column' if mixed else rng.choice(('column', 'grid', 'tree', 'ring', 'flow'))
    if not mixed or rng.choice((False, True)):
        # Layout selects the first node and relative placement selects the
        # moved node. Make the final selection a separate edit.
        board['finalSelection'] = rng.choice([x for x in names if x != board.get('below', names[0])])
    return dict(nodes=nodes, arrows=arrows, board=board)


def generate(seed, count):
    if count < 1:
        raise ValueError('Expected positive count')
    source = inventory()
    for index in range(count):
        offset = index % len(FAMILIES)
        if not offset:
            cycle = list(FAMILIES)
            random.Random(f'extended/{seed}/cycle/{index}').shuffle(cycle)
        family = cycle[offset]
        rng = random.Random(f'extended/{seed}/{index}/{family}')
        goal = dict(family=family, entities=[], questions=[], nodes=[], arrows=[],
                    style=rng.choice(source['styles']))
        mixed = family == 'extended-mixed'
        if family != 'extended-diagram':
            goal['entities'] = dialogue(rng, source, mixed)
        if family != 'extended-dialogue':
            unavailable = {e['role'].casefold() for e in goal['entities'] if e['role']}
            goal.update(drawing(rng, source, mixed, unavailable))
        if family == 'extended-dialogue' and rng.choice((False, True)):
            goal['questions'] = [dict(rng.choice(source['capitals']))]
        yield goal


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('seed')
    parser.add_argument('count', type=int)
    args = parser.parse_args()
    print(json.dumps(list(generate(args.seed, args.count)), ensure_ascii=False))
