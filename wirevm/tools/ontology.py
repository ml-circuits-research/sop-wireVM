"""Read-only SOP inference on a bounded set of already selected syntax circuits.

This component does not select itself, edit session state, or generate a response.
One scoped entity per proper name and one unqualified clause per premise.
"""
from collections import defaultdict
import csv
import io
import os
from zipfile import ZipFile

from ..importers.wordnet import PACK, ROOT, LINKS
from ..sop import STR, REF, Wire, parse
from ..vm import VM
from .engine import SopworldEngine

HERE = ROOT / 'worlds/dialogue'


class OutsideFragment(ValueError):
    pass


class Ambiguous(ValueError):
    pass


def fact(wid, tag, **values):
    return Wire(wid, 'logic.' + tag, [(key, STR, val) for key, val in values.items()])


class NounGraph:
    """Preserve synset offsets at BOTH ends of each edge, even when labels coincide."""
    def __init__(self, path=PACK):
        self.labels = {}
        self.senses = defaultdict(set)
        self.links = defaultdict(dict)
        with ZipFile(path) as z:
            for part in sorted(z.namelist()):
                if not part.startswith('nouns/'):
                    continue
                for row in csv.DictReader(io.StringIO(z.read(part).decode())):
                    key = 'wn31.n.' + row['offset']
                    names = row['labels'].split('|')
                    self.labels[key] = names[0]
                    for label in names:
                        self.senses[label.casefold()].add(key)
                    for rel in LINKS.values():
                        if row[rel]:
                            self.links[key][rel] = tuple('wn31.n.'+v for v in row[rel].split())

    def unique(self, label):
        ids = self.senses.get(label.casefold(), ())
        if len(ids) > 1:
            raise Ambiguous(label)
        return next(iter(ids), None)

    def taxonomy(self, seeds):
        """One shortest proof per ancestor. Do not chase unrelated subgraphs in the SOP engine."""
        for seed in sorted(seeds):
            queue, paths = [seed], {seed: []}
            for child in queue:
                for parent in self.links.get(child, {}).get('isA', ()):
                    if parent in paths:
                        continue
                    if len(paths) >= 256:
                        raise OutsideFragment('taxonomy budget')
                    path = paths[child]+[child+'.to.'+parent]
                    paths[parent] = path
                    queue.append(parent)
                    edge = fact(seed+'.class.'+parent, 'isA', child=seed, parent=parent)
                    yield edge, {'via':'given' if len(path)==1 else 'transitive','from':path}


def require(condition, why):
    if not condition:
        raise OutsideFragment(why)


class Inference:
    def __init__(self, nouns=None):
        self.nouns = nouns or NounGraph()
        self.engine = SopworldEngine(os.environ.get('SOPWORLD_ROOT', ROOT.parent/'soplang-words-lib'),
                                     HERE/'inference.sop')
        self.words, self.verbs = {}, {}
        with (HERE/'inference.csv').open() as f:
            for row in csv.DictReader(f):
                forms = row['forms'].split()
                if row['role'] == 'verb':
                    self.verbs.update(dict.fromkeys(forms, forms[0]))
                else:
                    self.words[row['role']] = set(forms)

    def lift(self, sop, wid, query):
        """Reject any unconsumed phrase or slot. Never promote a subordinate clause alone."""
        require(sop, 'missing reading')
        original = parse(sop) if isinstance(sop, str) else sop
        require(len({w.id for w in original}) == len(original), 'duplicate wire')
        machine = VM(name=wid)
        machine.remember(original)
        wires = list(machine.ctxt.values())
        graph = {w.id:w for w in wires}
        clauses = [w for w in wires if w.type == 'syntax.clause']
        require(len(wires) == len(graph) == 3 and len(clauses) == 1, 'requires a single binary clause')
        c = clauses[0]
        require(c.get('form') == ('interrogative' if query else 'declarative'), 'clause form')
        require(len(c.slots) == len({k for k, _, _ in c.slots}) and
                all(k in {'form','verb','subject','complement','negation','auxiliary'} for k,_,_ in c.slots),
                'qualified or compound clause')
        refs = dict(c.refs())
        require(set(refs) == {'subject','complement'} and set(refs.values()) == set(graph)-{c.id},
                'argument references')

        def nominal(key):
            w = graph[refs[key]]
            require(w.type == 'syntax.nominal' and len(w.all('head')) == 1 and
                    all(k in ('head','dependent') and t == STR for k,t,_ in w.slots), 'argument shape')
            deps = w.all('dependent')
            return w.get('head'), [v.casefold() for v in deps]

        def entity(label):
            require(label.istitle() and label.casefold() not in self.words['pronouns'], 'explicit name')
            return label

        def kind(head, modifiers):
            label = ' '.join([*modifiers,head]).casefold()
            key = self.nouns.unique(label)
            require(key and not self.nouns.links.get(key, {}).get('instanceOf'), 'unresolved class '+label)
            return key

        x, xd = nominal('subject')
        y, yd = nominal('complement')
        verb = c.get('verb','').casefold()
        aux = c.get('auxiliary','').casefold()
        neg = c.get('negation')
        require(neg is None or (not query and neg in self.words['negative']), 'negation scope')
        args = self.words
        def make(tag, **slots):
            return fact(wid, tag, **slots), [w.id for w in original]

        if verb in args['copula']:
            require(not aux and yd and yd[0] in args['article'], 'copular complement')
            target = kind(y, yd[1:])
            if not xd:
                return make('excluded' if neg else 'instanceOf', entity=entity(x), kind=target)
            require(not neg, 'quantified negation')
            if xd[0] in args['all'] or (query and xd[0] in args['article']):
                return make('isA', child=kind(x, xd[1:]), parent=target)
            if not query and xd[0] in args['disjoint']:
                return make('disjoint', left=kind(x, xd[1:]), right=target)
            raise OutsideFragment('unsupported quantifier')

        require(not neg and verb in self.verbs, 'unsupported predicate')
        pred = self.verbs[verb]
        if query and x.casefold() in args['who'] and not xd and not aux and yd and yd[0] in args['article']:
            return make('who', predicate=pred, kind=kind(y, yd[1:]))
        require(not yd and (aux in args['auxiliary'] if query else not aux), 'relation arguments')
        if not query and xd and xd[0] in args['all']:
            return make('every', kind=kind(x, xd[1:]), predicate=pred, object=y)
        require(not xd, 'subject')
        return make('link', subject=entity(x), predicate=pred, object=y)

    def ask(self, premises, question, *, use_edges=True, named=()):
        """named allows the caller to bind a known world entity explicitly, never by default."""
        try:
            require(len(premises) <= 24, 'premise budget')
            inputs, origin, paths = [], {}, {}
            for i, sop in enumerate(premises):
                f, ids = self.lift(sop, f'p{i}', False)
                inputs.append(f)
                origin[f.id] = ids
            q, origin['q'] = self.lift(question, 'q', True)
            if q.type == 'logic.who':
                inputs.append(q)
            if use_edges:
                for name in named:
                    key = self.nouns.unique(name)
                    kinds = self.nouns.links.get(key, {}).get('instanceOf', ())
                    require(kinds, 'unresolved world entity')
                    for parent in kinds:
                        inputs.append(fact(key+'.instance.'+parent, 'instanceOf', entity=name, kind=parent))
                seeds = {v for row in inputs+[q] for _,v in row.strings() if v in self.nouns.labels}
                for edge, proof in self.nouns.taxonomy(seeds):
                    inputs.append(edge)
                    paths[edge.id] = proof
                    require(len(inputs)<=512, 'working set budget')
        except Ambiguous as e:
            return dict(status='ambiguous', term=str(e))
        except OutsideFragment as e:
            return dict(status='unsupported', reason=str(e))

        tables = defaultdict(dict)
        def insert(w, proof):
            tables[w.type][tuple(sorted(w.strings()))] = (w, proof)

        for w in inputs:
            insert(w, paths.get(w.id, {'via':'given', 'from':[w.id]}))
        derivations = self.engine.derive(inputs)
        derived = {w.id: (w, proof) for w,proof in derivations}
        for w, proof in derivations:
            insert(w, proof)

        def lookup(tag, **fields):
            return tables['logic.'+tag].get(tuple(sorted(fields.items())))

        values = dict(q.strings())
        yes, no, answers = [], [], set()
        if q.type == 'logic.who':
            for w, proof in tables['logic.witness'].values():
                yes.append((w, proof))
                answers.add(w.get('subject'))
                no.append(lookup('excluded', entity=w.get('object'), kind=q.get('kind')))
        else:
            yes.append(lookup(q.type.split('.')[1], **values))
            if q.type == 'logic.instanceOf':
                no.append(lookup('excluded', **values))
        yes, no = list(filter(None, yes)), list(filter(None, no))
        # Reject an otherwise positive answer when its justification uses
        # a membership that the same world also refutes.
        def disputed(w, proof):
            if w.type == 'logic.instanceOf':
                opposite = lookup('excluded', **dict(w.strings()))
                if opposite and opposite not in no:
                    no.append(opposite)
            for parent in proof['from']:
                key = parse(parent['sop'])[0].id if isinstance(parent, dict) else parent
                if key in by_id and key not in checked:
                    checked.add(key)
                    disputed(*by_id[key])

        by_id = {**{w.id:(w, {'from':[]}) for w in inputs}, **derived}
        checked = set()
        for positive in yes:
            disputed(*positive)
        status = ('conflict' if yes and no else 'supported' if yes else 'refuted' if no else 'unknown')
        def expand(node):
            if isinstance(node, str):
                if node in paths:
                    return dict(sop=str(by_id[node][0]), **paths[node])
                if node in derived:
                    w, proof = derived[node]
                    return expand(dict(sop=str(w), **proof))
                return node
            return {**node, 'from':[expand(p) for p in node['from']]}

        return dict(status=status, bindings=sorted(answers) if status == 'supported' else [],
                    query=str(q), sources=origin, premises=[str(w) for w in inputs if w.id in origin],
                    proofs=[expand(dict(sop=str(w), **proof)) for w,proof in yes+no])

    def derive(self, wires):
        """Adapter for the VM's existing tool.deduce contract.

        The caller supplies a scoped set of trusted user turns. Their last
        member turn is a question. No generated reply is promoted to a premise.
        """
        graph = {w.id:w for w in wires}
        turns = sorted((w for w in wires if w.type=='dialog.turn'),
                       key=lambda w:int(w.get('index')))
        require(turns and all(t.get('speaker')=='user' for t in turns), 'user premises only')
        require(len({int(t.get('index')) for t in turns})==len(turns), 'duplicate turn')
        circuits = [[graph[k] for k in t.all('member')] for t in turns]
        ids = [w.id for group in circuits for w in group]
        require(len(set(ids)) == len(ids), 'shared turn member')
        result = self.ask(circuits[:-1], circuits[-1])
        question = turns[-1]
        output = fact('verdict','verdict',status=result['status'])
        output.slots.append(('question',REF,question.id))
        for w in circuits[-1]:
            if w.type=='syntax.nominal' and w.get('head'):
                output.slots.append(('topic', STR, w.get('head')))
        for name in result.get('bindings', []):
            output.slots.append(('binding', STR, name))
        return [(output, result)]

    def descriptions(self, circuit):
        """Offline proposals for a single explicit 'about X' prompt. No reply argument."""
        wires = parse(circuit)
        graph = {w.id:w for w in wires}
        clauses = [w for w in wires if w.type=='syntax.clause']
        if len(clauses)!=1 or any(w.type=='syntax.coordination' for w in wires):
            return 'unsupported', {}
        c = clauses[0]
        if (c.get('form') not in ('interrogative','imperative') or c.all('negation')
                or c.get('verb','').casefold() not in self.words['request']):
            return 'unsupported', {}
        topics = [graph[w.get('to')] for w in wires if w.type=='syntax.relation'
                  and w.get('marker','').casefold() in self.words['topic']
                  and w.get('from') in [c.id,*c.all('complement')] and w.get('to') in graph]
        if len(topics)!=1 or topics[0].type!='syntax.nominal':
            return 'unsupported', {}
        deps = topics[0].all('dependent')
        if deps and deps[0].casefold() in (self.words['definite'] | self.words['article']):
            deps = deps[1:]
        label = ' '.join([*deps, topics[0].get('head','')])
        try:
            child = self.nouns.unique(label)
        except Ambiguous:
            return 'ambiguous', {}
        if not child or self.nouns.links.get(child, {}).get('instanceOf'):
            return 'unresolved', {}
        candidates = {(child,edge.get('parent')): dict(topic=topics[0].id, **proof)
                      for edge,proof in self.nouns.taxonomy([child])}
        return 'proposed', candidates

    def match_description(self, candidates, reply):
        """Require an entire simple classification in the reference and one compatible sense pair."""
        wires = parse(reply)
        clauses = [w for w in wires if w.type=='syntax.clause']
        if len(wires)!=3 or len(clauses)!=1:
            return None
        c = clauses[0]
        if (len(c.slots)!=4 or c.get('form')!='declarative'
                or c.get('verb','').casefold() not in self.words['copula']):
            return None
        graph = {w.id:w for w in wires}
        ids = []
        for role in ('subject','complement'):
            w = graph.get(c.get(role))
            if not w or w.type!='syntax.nominal' or any(k not in ('dependent','head') for k,_,_ in w.slots):
                return None
            deps = w.all('dependent')
            if deps and deps[0].casefold() in self.words['article'] | self.words['definite']:
                deps = deps[1:]
            label = ' '.join([*deps, w.get('head','')]).casefold()
            ids.append(self.nouns.senses.get(label, ()))
        matches = [pair for pair in candidates if pair[0] in ids[0] and pair[1] in ids[1]]
        return matches[0] if len(matches)==1 else None

    def verify_path(self, pair, proof):
        """Check every immediate source edge and replay the chain with SOP rules."""
        child, parent = pair
        edges = []
        current = child
        for key in proof['from']:
            a,b = key.split('.to.')
            if a != current or b not in self.nouns.links.get(a, {}).get('isA', ()):
                return False
            edges.append(fact(key, 'isA', child=a, parent=b))
            current = b
        if current != parent or not edges:
            return False
        if len(edges) == 1:
            return True
        return any(w.type=='logic.isA' and (w.get('child'),w.get('parent'))==pair
                   for w,_ in self.engine.derive(edges))
