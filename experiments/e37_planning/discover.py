"""Can dialogue text identify a read-only query? Offline audit, no VM labels and no language model."""
from collections import Counter, defaultdict
import hashlib
from itertools import product
import json
from pathlib import Path
import re
import tarfile

from services import source, revision


def fold(d):
    return int(hashlib.sha256(d['dialogue_id'].encode()).hexdigest(), 16) % 2


def words(text):
    return tuple(re.findall(r"\w+", text.casefold()))


def files():
    with tarfile.open(source, 'r|gz') as archive:
        for member in archive:
            parts = member.name.split('/')
            if len(parts) == 3 and parts[1] == 'train' and parts[2].endswith('.json'):
                yield parts[2], json.load(archive.extractfile(member))


def catalog():
    data = [defaultdict(set), defaultdict(set)]
    schema = {}
    seen = set()
    for name, entries in files():
        if name == 'schema.json':
            for service in entries:
                for intent in service['intents']:
                    if not intent['is_transactional'] and intent['required_slots']:
                        schema[service['service_name'],intent['name']] = tuple(intent['required_slots'])
            continue
        for d in entries:
            assert d['dialogue_id'] not in seen
            seen.add(d['dialogue_id'])
            for t in d['turns']:
                for f in t['frames']:
                    for row in f.get('service_results', []):
                        data[fold(d)][f['service']].add(tuple(sorted(row.items())))
    assert len(seen) == 16142 and schema
    return schema, data


class Index:
    def __init__(self, schema, data):
        # Queries are defined by the public schema, never by a hidden service_call.
        self.schema = schema
        self.results = defaultdict(set)
        self.terms = defaultdict(set)
        self.support = defaultdict(set)
        self.lengths = set()
        for method, keys in schema.items():
            for item in data[method[0]]:
                row = {k:words(v) for k,v in item}
                if not all(row.get(k) for k in keys):
                    continue
                args = tuple(row[k] for k in keys)
                request = (method, args)
                for k in keys:
                    self.terms[row[k]].add((method,k))
                for k,v in row.items():
                    if v and k not in keys:
                        self.results[request].add((k,v))
                        self.support[v].add(request)
        self.lengths = {len(v) for v in self.terms.keys() | self.support.keys()}

    def literals(self, text):
        tokens = words(text)
        return {v for n in self.lengths for i in range(len(tokens)-n+1)
                if (v := tokens[i:i+n]) in self.terms or v in self.support}

    def execute(self, context):
        # A local equijoin on required arguments followed by projection.
        # The expected reply has not been passed to this method.
        args = defaultdict(lambda: defaultdict(set))
        for v in context:
            for method,k in self.terms.get(v, ()):
                args[method][k].add(v)
        for method, values in args.items():
            keys = self.schema[method]
            if len(values) != len(keys):
                continue
            for a in product(*(values[k] for k in keys)):
                request = (method,a)
                rows = self.results.get(request)
                if rows:
                    yield request, rows

    def explain(self, results, context, answer):
        fresh = answer - context
        hits = {}
        for r,rows in results:
            match = {(k,v) for k,v in rows if v in fresh}
            if match:
                hits[r] = match
        return hits

    def select(self, hits):
        if len(hits) == 1:
            yield 'unique_request', hits
            r, evidence = next(iter(hits.items()))
            distinct = {(k,v) for k,v in evidence if len(self.support[v]) == 1}
            if distinct:
                yield 'unique_with_exclusive_value', {r: distinct}
        if hits:
            yield 'any_match', hits


def grade(counts, hits, schema, gold):
    counts['accepted'] += 1
    if not gold:
        counts['no_recorded_call'] += 1
        return
    assert len(gold) == 1
    frame = gold[0]
    call = frame['service_call']
    method = (frame['service'],call['method'])
    if method not in schema:
        counts['outside_methods'] += 1
        return
    counts['eligible_call'] += 1
    if not any(m == method for m,a in hits):
        return
    counts['method'] += 1
    params = call['parameters']
    args = tuple(words(params.get(k,'')) for k in schema[method])
    request = (method,args)
    if request not in hits:
        return
    counts['method_and_required'] += 1
    evidence = hits[request]
    found = any((k,words(v)) in evidence for row in frame['service_results'] for k,v in row.items())
    if found:
        counts['required_and_returned_field'] += 1
        if set(params) == set(schema[method]):
            counts['all_arguments_and_returned_field'] += 1


def main():
    schema, data = catalog()
    indices = [Index(schema, part) for part in data]
    stats = Counter()
    scores = defaultdict(Counter)
    services = defaultdict(Counter)
    previous = Counter()
    receipts = defaultdict(list)
    exclusive = 'unique_with_exclusive_value'
    for name,entries in files():
        if name == 'schema.json':
            continue
        for d in entries:
            index = indices[1-fold(d)]
            context = set()
            inferred, observed = set(), defaultdict(set)
            verified_first, exact_first, first_rows = {}, set(), {}
            first_index = {}
            for position,turn in enumerate(d['turns']):
                literals = index.literals(turn['utterance'])
                if turn['speaker'] == 'SYSTEM':
                    stats['reply'] += 1
                    results = list(index.execute(context))
                    stats['candidate_requests'] += len(results)
                    stats['replies_with_candidates'] += bool(results)
                    hits = index.explain(results,context,literals)
                    selections = list(index.select(hits))
                    # Audit after discovery. Never pass reference frames into the search.
                    gold = [f for f in turn['frames'] if 'service_call' in f]
                    stats['call'] += bool(gold)
                    if gold and (gold[0]['service'],gold[0]['service_call']['method']) in schema:
                        stats['eligible_call'] += 1
                    for key, selected in selections:
                        grade(scores[key],selected,schema,gold)
                        if key == exclusive:
                            request, evidence = next(iter(selected.items()))
                            method, _ = request
                            grade(services['/'.join(method)],selected,schema,gold)
                            # Counterfactual training policy based only on earlier inferred queries.
                            reuse = request in inferred
                            grade(scores['repeat' if reuse else 'first'],selected,schema,gold)
                            inferred.add(request)
                            # The following check is offline only. Prior API results are
                            # never included in the context used for discovery.
                            has_value = bool(observed.get(request,set()) & evidence)
                            if has_value:
                                previous['all_prior_hits'] += 1
                                previous['repeat_prior_hits' if reuse else 'first_prior_hits'] += 1
                            if not gold:
                                previous['no_call'] += 1
                                previous['same_query'] += request in observed
                                previous['same_query_and_field'] += has_value
                                if reuse:
                                    previous['repeat_no_call_and_prior_hit'] += has_value
                                    if verified_first.get(request,set()) & evidence:
                                        previous['repeat_supported_by_first'] += 1
                                        previous['repeat_supported_by_exact_first'] += request in exact_first
                                        if request in exact_first:
                                            same = sum(bool(row & evidence) for row in first_rows[request])
                                            previous['same_record'] += same > 0
                                            unique = same == 1 and len(first_rows[request]) == 1
                                            previous['unique_first_record'] += unique
                                            if unique:
                                                receipts[method[0]].append([d['dialogue_id'],position,
                                                    'reuse',first_index[request],method[0],method[1],
                                                    ' '.join(sorted(k for k,v in first_rows[request][0] & evidence))])
                            elif not reuse and len(gold) == 1:
                                # Require both projections (first and later) to occur in
                                # the result of the original inferred call at that turn.
                                verified = Counter()
                                grade(verified,selected,schema,gold)
                                if verified['required_and_returned_field']:
                                    verified_first[request] = {(k,words(v)) for row in gold[0]['service_results']
                                                               for k,v in row.items()}
                                if verified['all_arguments_and_returned_field']:
                                    exact_first.add(request)
                                    first_index[request] = position
                                    receipts[method[0]].append([d['dialogue_id'],position,'lookup',position,
                                        method[0],method[1],' '.join(sorted(k for k,v in verified_first[request] & evidence))])
                                    rows = [{(k,words(v)) for k,v in row.items()}
                                            for row in gold[0]['service_results']]
                                    first_rows[request] = [row for row in rows if row & evidence]
                    for frame in gold:
                        call = frame['service_call']
                        method = (frame['service'],call['method'])
                        if method in schema:
                            a = tuple(words(call['parameters'].get(k,'')) for k in schema[method])
                            observed[method,a].update((k,words(v)) for row in frame['service_results']
                                                      for k,v in row.items())
                context.update(literals)
    assert (previous['unique_first_record'] <= previous['same_record']
            <= previous['repeat_supported_by_exact_first'] <= previous['repeat_supported_by_first']
            <= previous['repeat_no_call_and_prior_hit'] <= scores['repeat']['no_recorded_call'])
    assert stats['reply'] == 164982 and stats['call'] == 50623
    from export import publish
    assert sum(map(len,receipts.values())) == scores['first']['all_arguments_and_returned_field'] + previous['unique_first_record']
    exported = {key:publish('sgd-evidence-'+key.lower().replace('_','-')+'-v1',
                  ['dialogue','turn','operation','source_turn','service','method','matched_fields'], rows)
                for key,rows in sorted(receipts.items())}
    report = dict(revision=revision, receipts=exported, split='train', stats=stats, scores=scores, earlier_results=previous, by_exclusive_method=services,
                  catalog_sizes=[len(index.results) for index in indices])
    assert scores['first'] + scores['repeat'] == scores[exclusive]
    assert previous['no_call'] == scores[exclusive]['no_recorded_call']
    print(previous,scores['first'],scores['repeat'],flush=True)
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main()
