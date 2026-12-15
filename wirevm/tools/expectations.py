"""Sourced expectations. A frequent consequence is never written to user memory."""
from collections import Counter, defaultdict
from .event_key import keys, roles

LEVELS = ('exact', 'class', 'verb', 'affect')


def literal(text):
    return ' '.join(text.casefold().split())


def reply_literal(text):
    return literal(text).rstrip('.!?').rstrip()


def project(wires):
    """Return keys, structural route and selected clause ID, without modifying the graph."""
    if not wires:
        return {}, 'unread', None
    verbs = [w for w in wires if w.type == 'syntax.clause' and w.get('verb')]
    if not verbs:
        return {}, 'social', None
    if len(verbs) == 1:
        return keys(wires), 'single', verbs[0].id
    graph = {w.id: w for w in wires}
    links = [w for w in wires if w.type == 'syntax.relation']
    # A subordinate group can be the target of a single relation to a coordination.
    dependent = set()
    pending = [w.get('to') for w in links]
    while pending:
        wid = pending.pop()
        if wid in dependent or wid not in graph:
            continue
        dependent.add(wid)
        if graph[wid].type == 'syntax.coordination':
            pending.extend(graph[wid].all('conjunct'))
    roots = [w for w in verbs if w.get('form') in roles['finite'] and w.id not in dependent]
    if not roots:
        return {}, 'unresolved', None
    root = roots[0]
    local = {root.id}
    pending = [v for _, v in root.refs()]
    while pending:
        wid = pending.pop()
        if wid in local or wid not in graph:
            continue
        node = graph[wid]
        if node.type not in ('syntax.nominal', 'syntax.coordination'):
            continue
        local.add(wid)
        pending.extend(node.all('conjunct'))
    for link in links:
        target = graph.get(link.get('to'))
        if link.get('from') in local and target and target.type == 'syntax.nominal':
            local.update((target.id, link.id))
    return keys([w for w in wires if w.id in local]), 'main' if len(roots) == 1 else 'tie', root.id


def indices(levels):
    return tuple((tier, repr(levels[tier])) for tier in LEVELS if tier in levels)


def reply_evidence(texts, graphs, lexicon):
    """Only literal evidence independent of the current conversation's origin label."""
    if not graphs or not all(graphs):
        return None, 'unread'
    hits = set()
    for text in texts:
        senses = lexicon.get(reply_literal(text), ())
        if len(senses) > 1:
            return None, 'ambiguous'
        hits.update(senses)
    if len(hits) == 1:
        return next(iter(hits)), 'assigned'
    return None, 'conflict' if hits else 'no_match'


def ordered(counter, limit):
    return tuple(sorted(counter, key=lambda t: (-counter[t], t))[:limit])


def rank_table(records):
    relations, tails = defaultdict(Counter), defaultdict(Counter)
    for row in records:
        key = row['tier'], row['event']
        support = int(row['support'])
        if support < 2:
            raise ValueError('insufficient conversation support')
        relations[key][row['relation']] += support
        tails[key][row['tail']] += support
    return {k: (ordered(relations[k], 1)[0], ordered(tails[k], 5)) for k in relations}


def predict(table, levels):
    for k in indices(levels):
        if k in table:
            return k[0], *table[k]
    return 'none', '', ()
