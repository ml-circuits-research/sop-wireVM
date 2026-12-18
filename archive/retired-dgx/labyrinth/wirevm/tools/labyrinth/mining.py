"""Offline operator induction and learning observable transition kernels on A–B–A'."""
from collections import Counter, defaultdict
from functools import lru_cache
from math import log
import hashlib
import json
import numpy as np
from .state import WORD, action, effect, features, digest, fingerprint, norm

WIDTH = 512
HOLE = '{value}'
# Capability boundary for an English conversational pilot. There is no list of
# complete responses. Learning a common pattern is not authority to assert a fact.
PHATIC = frozenset("""oh ah wow hmm hm huh well okay ok sure really hi hello hey there thanks thank
you so much very sorry i see understand great good nice cool awesome interesting amazing wonderful
all right alright fine bye goodbye welcome you're that's sounds like a idea plan no problem
worries glad to hear that too it happy for of course yeah yes yep please""".split())
QUESTION = PHATIC | frozenset("""what which who where when how why whom whose do does did are is was were
has have had will would could can should kind type sort long many about cost the your it its it's they them
their we our me my want mean going looking look need more from into tell like think get just on in up
to be been doing happening happened go take if any some at with or this those know mind explain
there's what's how's where's and help say feel feeling these about did you have by""".split())
PUNCT = frozenset(".,!? '’-")


def licensed(parts, has_slot):
    if not 1 <= len(parts) <= 2 or sum(x.count(HOLE) for x in parts) != int(has_slot):
        return False
    for i, part in enumerate(parts):
        x = part.replace(HOLE, ' ')
        if not x or not all(c.isalpha() or c in PUNCT for c in x):
            return False
        words = WORD.findall(norm(x))
        if not 1 <= len(words) <= 14:
            return False
        ask = part.endswith('?') and i == len(parts)-1
        if not set(words) <= (QUESTION if ask else PHATIC):
            return False
        if HOLE in part and not ask:
            return False
    return True


def induce(history, b):
    """One optional variable. Candidate must be recoverable by a relative SOP address."""
    if not b.readable or not 1 <= len(b.sentences) <= 2:
        return
    parts = b.sentences
    if licensed(parts, False):
        yield (action(b), parts, None)
    if not parts[-1].endswith('?'):
        return
    matches = defaultdict(list)
    for m in WORD.finditer(parts[-1]):
        matches[norm(m.group())].append(m)
    seen = set()
    for lag, source in enumerate(reversed(history[-6:])):
        if source.role != history[-1].role or not source.readable:
            continue
        kinds = Counter()
        for s in source.slots:
            # Treat ambiguity about the wire's semantic owner conservatively.
            key = (s.kind, s.path)
            rank = kinds[key]
            kinds[key] += 1
            v = norm(s.value)
            if v in seen or len(matches[v]) != 1 or v in QUESTION or not s.value.islower():
                continue
            m = matches[v][0]
            if m.group() != s.value:
                continue
            pattern = parts[:-1] + (parts[-1][:m.start()]+HOLE+parts[-1][m.end():],)
            if licensed(pattern, True):
                seen.add(v)
                yield (action(b), pattern, (lag, s.kind, s.path, rank))


def bind(history, spec):
    if not spec:
        return None
    lag, kind, path, rank = spec
    idx = len(history)-1-lag
    if idx < 0 or rank < 0 or lag < 0 or lag >= 6:
        raise ValueError('missing history')
    t = history[idx]
    if t.role != history[-1].role or not t.readable:
        raise ValueError('wrong speaker or unread source')
    xs = [s for s in t.slots if s.kind == kind and s.path == path]
    if rank >= len(xs) or not xs[rank].value.islower() or norm(xs[rank].value) in QUESTION:
        raise ValueError('no admissible binding')
    s = xs[rank]
    return dict(turn=idx, role=t.role, sentence=s.sentence, wire=s.wire, kind=kind,
                path=path, value=s.value)


@lru_cache(maxsize=18000)
def atom(text):
    code = hashlib.shake_256(text.encode()).digest(WIDTH//8)
    return (np.unpackbits(np.frombuffer(code, dtype=np.uint8)).astype('f')*2-1)


def unit(v):
    return v/max(1.,float(np.linalg.norm(v)))


def sketch(h):
    """Bipolar role binding, additive superposition. Exact addresses stay separate."""
    z = np.zeros(WIDTH, dtype='f')
    for lag, t in enumerate(reversed(h[-3:])):
        role = 'self' if t.role == h[-1].role else 'other'
        prefix = str(lag)+'/'+role+'/'
        w = 1/(1+lag)
        z += w*atom(prefix+'move')*atom(action(t))
        if t.verb:
            z += w*atom(prefix+'pred')*atom(t.verb)
        for s in t.slots[:10]:
            z += w*atom(prefix+s.path)*atom(norm(s.value))
        for v in sorted(set(t.words))[:24]:
            z += w*.55*atom(prefix+'word')*atom(v)
    return unit(z)


def decode_key(x):
    return json.dumps(x, ensure_ascii=False, separators=(',',':'))


def prefixes(text):
    """Learned surface families are independent of the closed move taxonomy."""
    words = WORD.findall(norm(text))
    if text.endswith('?'):
        for i in (2,3,4):
            if len(words) >= i:
                yield ' '.join(words[:i])


class TransitionMiner:
    def __init__(self):
        self.counts = Counter()
        self.acts, self.effs = Counter(), Counter()
        self.responses, self.uids, self.fps = set(), set(), set()
        self.ac, self.ec, self.ba, self.goals = (defaultdict(Counter) for _ in range(4))
        self.lexical = defaultdict(Counter)
        self.words = Counter()
        self.family_n = Counter()
        self.family_hits = defaultdict(Counter)
        self.rules = {}

    def add(self, uid, turns):
        fp = fingerprint(turns)
        if uid in self.uids or fp in self.fps:
            self.counts['duplicate_dialogues'] += 1
            return
        self.uids.add(uid)
        self.fps.add(fp)
        self.counts['dialogues'] += 1
        for i in range(1, len(turns)):
            a, b = turns[i-1:i+1]
            if a.role == b.role:
                continue
            self.responses.add(digest(b.text))
            if not a.readable or not b.readable:
                self.counts['unread_pairs'] += 1
                continue
            self.counts['pairs'] += 1
            h = turns[:i]
            keys = features(h)
            act = action(b)
            self.acts[act] += 1
            for key in keys:
                self.ac[key][act] += 1
            outcome = None
            if i+1 < len(turns) and turns[i+1].role == a.role and turns[i+1].readable:
                c = turns[i+1]
                outcome = effect(a,b,c)
                self.effs[outcome] += 1
                self.ba[act][outcome] += 1
                self.counts['triples'] += 1
                # Open lexical probes are discovered separately from the closed outcome labels.
                obs = {norm(s.value) for s in c.slots} - {norm(s.value) for t in (a,b) for s in t.slots}
                self.lexical[act].update(sorted(obs))
                self.words.update(sorted(obs))
                if b.sentences:
                    for family in prefixes(b.sentences[-1]):
                        self.family_n[family] += 1
                        self.family_hits[family].update(sorted(obs))
                for k in keys:
                    self.goals[k][outcome] += 1
                    self.ec[act+'|'+k][outcome] += 1
            z = None
            for candidate in induce(h,b):
                move, parts, spec = candidate
                evidence = bind(h,spec)
                val = evidence['value'] if evidence else ''
                if tuple(p.replace(HOLE, val) for p in parts) != b.sentences:
                    raise AssertionError('training replay failed')
                self.counts['induction_replays'] += 1
                if z is None:
                    z = sketch(h)
                r = self.rules.get(candidate)
                if r is None:
                    r = self.rules[candidate] = dict(count=0, contexts=Counter(), outcomes=Counter(),
                            supports=set(), values=set(), sources=[], vector=np.zeros(WIDTH,'f'))
                r['count'] += 1
                r['vector'] += z
                r['contexts'].update(keys)
                if outcome:
                    r['outcomes'][outcome] += 1
                if uid not in r['supports'] and len(r['sources']) < 3:
                    r['sources'].append([uid,i])
                r['supports'].add(uid)
                r['values'].add(norm(val))

    def finish(self, min_support=3):
        if min_support < 2 or not self.effs:
            raise ValueError('need A–B–A triples and support >= 2')
        def keep(table, n):
            return {k:v for k,v in table.items() if sum(v.values()) >= n}
        operators = []
        for (move, parts, spec), r in sorted(self.rules.items(), key=lambda e:decode_key(e[0])):
            if len(r['supports']) < min_support or (spec and len(r['values']) < 2):
                continue
            operators.append(dict(action=move, parts=list(parts), slot=list(spec) if spec else None,
                support=len(r['supports']), values=len(r['values']) if spec else 0,
                contexts={k:v for k,v in r['contexts'].items() if v>=2},
                count=r['count'], sources=r['sources'], outcomes=r['outcomes'],
                vector=np.rint(unit(r['vector'])*1024).astype(int).tolist()))
        if not operators:
            raise ValueError('no operator met the support threshold')
        probes = {}
        for a, cnt in self.lexical.items():
            n = sum(self.ba[a].values())
            probes[a] = sorted([dict(literal=k, hits=f, n=n, total=self.words[k],
                               lift=round((f/n)/(self.words[k]/sum(self.effs.values())),3))
                        for k,f in cnt.items() if f >= 5],
                        key=lambda p:(-p['hits']*log(p['lift']),p['literal']))[:12]
        families = {}
        for family, n in self.family_n.items():
            if n < 20:
                continue
            # Retain only repeatable enrichments over the observation prior.
            evidence = [dict(literal=word,hits=f,n=n,total=self.words[word],
                         lift=round(f*sum(self.effs.values())/(self.words[word]*n),3))
                        for word,f in self.family_hits[family].items()
                        if f>=5 and f*sum(self.effs.values())>=3*self.words[word]*n]
            if evidence:
                families[family] = sorted(evidence,key=lambda p:(-p['hits']*log(p['lift']),p['literal']))[:12]
        self.counts.update(discovered_families=len(families),operators=len(operators), bound_operators=sum(bool(r['slot']) for r in operators),
                           proposed_operators=len(self.rules), unique_responses=len(self.responses))
        return dict(strategy='labyrinthVSS',format=1, width=WIDTH, counts=dict(self.counts),
                    min_support=min_support, actions=self.acts, effects=self.effs,
                    conditional=keep(self.ac,6), observed=keep(self.ec,10),
                    marginal=keep(self.goals,6), by_action=dict(self.ba), probes=probes,
                    families=families, operators=operators, ids=sorted(self.uids), groups=sorted(self.fps), seen=sorted(self.responses))
