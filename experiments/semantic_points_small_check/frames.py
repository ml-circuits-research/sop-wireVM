"""Semantic-points, small check: symbolic frames from syntax circuits.

A frame term is (weight, role, kind, value):
  kind 'w'  value = (lemma, pos)      a content word, to be given a sense vector
  kind 'p'  value = 'first'|'second'  a participant of the conversation (who speaks / who is addressed)
  kind 'a'  value = label             a fixed atom (form, auxiliary, third-person pronoun, ...)
Roles are semantic slots of the frame, not positions: PRED, SUBJ, COMP, ARG (both sides of a be-clause),
ADJ (attached by a relation), MODC, MODN, POSS, DISC, AUX, FORM, FRAG.  Nothing here knows a sentence's word order.
"""
import simplemma

FIRST = {'i', 'me', 'my', 'mine', 'myself', 'we', 'us', 'our', 'ours', 'ourselves'}
SECOND = {'you', 'your', 'yours', 'yourself', 'yourselves'}
POSSESSIVE = {'my': 'first', 'our': 'first', 'your': 'second'}
THIRD = {'he', 'she', 'it', 'they', 'him', 'her', 'them', 'his', 'its', 'their', 'this', 'that', 'these', 'those',
         'what', 'who', 'which', 'where', 'when', 'why', 'how', 'there', 'here', 'something', 'anything', 'nothing',
         'everything', 'someone', 'anyone', 'everyone', 'one'}
ARTICLES = {'a', 'an', 'the'}
CONTRACTION = {"'s": 'be', "'m": 'be', "'re": 'be', "'ve": 'have', "'ll": 'will', "'d": 'would', "n't": 'not',
               'ca': 'can', 'wo': 'will', 'sha': 'shall', "'": 'be'}
_cache = {}


def lemma(word):
    w = word.lower().strip()
    if w in CONTRACTION:
        return CONTRACTION[w]
    if w not in _cache:
        _cache[w] = simplemma.lemmatize(w, lang='en').lower()
    return _cache[w]


def frames(wires, weight=1.0):
    """Terms of one sentence circuit (a list of (id, type, slots))."""
    by = {wid: (typ, slots) for wid, typ, slots in wires}
    get = lambda slots, key: [v for k, kind, v in slots if k == key]
    out = []
    rel_from = {}
    for wid, typ, slots in wires:
        if typ == 'syntax.relation':
            for src in get(slots, 'from'):
                rel_from.setdefault(src, []).extend(get(slots, 'to'))

    def nominal(ref, depth=0):
        """Filler terms (weight, kind, value, inner_role) of a nominal, a coordination or a clause reference."""
        if ref not in by or depth > 2:
            return []
        typ, slots = by[ref]
        if typ == 'syntax.coordination':
            return [t for c in get(slots, 'conjunct') for t in nominal(c, depth + 1)]
        if typ != 'syntax.nominal':
            return []
        terms = []
        for head in get(slots, 'head'):
            h = head.lower()
            if h in FIRST:
                terms.append((1.0, 'p', 'first', None))
            elif h in SECOND:
                terms.append((1.0, 'p', 'second', None))
            elif h in THIRD:
                terms.append((1.0, 'a', 'pron:' + h, None))
            else:
                terms.append((1.0, 'w', (lemma(head), 'n'), None))
        for dep in get(slots, 'dependent'):
            d = dep.lower()
            if d in ARTICLES:
                continue
            if d in POSSESSIVE:
                terms.append((0.5, 'p', POSSESSIVE[d], 'POSS'))
            elif d in THIRD:
                continue
            else:
                terms.append((0.5, 'w', (lemma(dep), 'a'), 'MODN'))
        for other in rel_from.get(ref, []):
            for w, kind, value, inner in nominal(other, depth + 1):
                if inner is None:
                    terms.append((0.4 * w, kind, value, 'ADJ'))
        return terms

    for wid, typ, slots in wires:
        if typ != 'syntax.clause':
            continue
        form = (get(slots, 'form') or ['declarative'])[0]
        cw = weight * (0.7 if form == 'nonfinite' else 1.0)
        verbs = [lemma(v) for v in get(slots, 'verb')]
        negated = bool(get(slots, 'negation'))
        be = bool(verbs) and verbs[-1] == 'be'
        for v in verbs[-1:]:
            out.append((cw, 'NPRED' if negated else 'PRED', 'w', (v, 'v')))
        if form != 'nonfinite':
            out.append((0.5 * cw, 'FORM', 'a', 'form:' + form))
        for d in get(slots, 'discourse'):
            out.append((0.5 * cw, 'DISC', 'w', (lemma(d), 'x')))
        for a in get(slots, 'auxiliary'):
            out.append((0.3 * cw, 'AUX', 'a', 'aux:' + lemma(a)))
        for m in get(slots, 'modifier'):
            out.append(((0.5 if verbs else 1.0) * cw, 'MODC' if verbs else 'FRAG', 'w', (lemma(m), 'a')))
        for key, role in (('subject', 'SUBJ'), ('complement', 'COMP')):
            for ref in get(slots, key):
                for w, kind, value, inner in nominal(ref):
                    r = ('ARG' if be else role) if inner is None else (('ARG' if be else role) + '.' + inner)
                    out.append((cw * w, r, kind, value))
        for other in rel_from.get(wid, []):
            for w, kind, value, inner in nominal(other):
                if inner is None:
                    out.append((0.7 * cw * w, 'ADJ', kind, value))
    return out


def content_words(terms):
    """The same content words with no roles: the bag control."""
    return [(w, 'BAG', kind, value) for w, role, kind, value in terms if kind in ('w', 'p') and role not in ('AUX', 'FORM')]
