#!/usr/bin/env python3
"""E2: can TWire traces be recovered from GSM8K problems and their solutions?

Reads GSM8K (question, worked solution with <<a*b=c>> calculator notes, final answer) and measures, with no
model and no parser:

  M1  grounding   which operands of the reference computation are numbers written in the question, results of
                  earlier steps, or constants the text does not show as digits (number words, world knowledge)
  M2  answer only how many functionally distinct arithmetic traces reach the final answer from the question's
                  numbers, and whether the smallest one is the reference
  M3  waypoints   the same, step by step, when the intermediate values of the worked solution are used as
                  targets
  M4  expressions how often the worked solution's own expressions (operator and operand values) name exactly
                  one wire for every operand

"Functionally distinct" is decided by a fingerprint: the expression evaluated in the field Z_p on random
stand-ins for the question's numbers (exprsearch.c). Two traces that only happen to agree on this instance
get different fingerprints.

Usage:  python3 analyze.py <gsm8k train.jsonl> <exprsearch binary> [--out results.json] [--limit N] [--kb k-numbers.sop]

With --kb, M1 also reports how many problems are grounded when the constants come from a KB of k.number wires
(made by wirevm/importers/skw.py from sop-knowledge-worlds) instead of, or as well as, the hand-written lexicon.
"""
import ast
import collections
import json
import os
import random
import re
import statistics
import subprocess
import sys

P = (1 << 61) - 1
NUM = re.compile(r'(?<![\w.])\$?(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+\.\d+|\.\d+|\d+)')
NOTE = re.compile(r'<<([^<>=]*)=([^<>]*)>>')

# Number words: part of the language, a lexicon gives them (group A).
NUMBER_WORDS = {
    'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
    'eleven': 11, 'twelve': 12, 'thirteen': 13, 'fourteen': 14, 'fifteen': 15, 'sixteen': 16, 'seventeen': 17,
    'eighteen': 18, 'nineteen': 19, 'twenty': 20, 'thirty': 30, 'forty': 40, 'fifty': 50, 'sixty': 60,
    'seventy': 70, 'eighty': 80, 'ninety': 90, 'hundred': 100, 'thousand': 1000, 'million': 1000000,
    'a': 1, 'an': 1, 'each': 1, 'every': 1, 'once': 1, 'single': 1,
    'half': 2, 'halves': 2, 'twice': 2, 'double': 2, 'doubles': 2, 'doubled': 2, 'both': 2, 'pair': 2,
    'pairs': 2, 'couple': 2, 'second': 2, 'thrice': 3, 'triple': 3, 'triples': 3, 'tripled': 3, 'third': 3,
    'thirds': 3, 'quarter': 4, 'quarters': 4, 'fourth': 4, 'fourths': 4, 'fifth': 5, 'fifths': 5, 'tenth': 10,
    'dozen': 12, 'dozens': 12,
}
# Unit and calendar knowledge: a knowledge base gives it (group B). Word -> the constants it can stand for.
WORLD = {
    'percent': [100], '%': [100], 'week': [7], 'weeks': [7], 'weekly': [7], 'weekdays': [5], 'weekday': [5],
    'weekend': [2], 'weekends': [2], 'day': [24, 7], 'days': [24, 7], 'daily': [7, 30, 365], 'hour': [60],
    'hours': [60], 'minute': [60], 'minutes': [60], 'year': [12, 52, 365], 'years': [12, 52, 365],
    'yearly': [12, 52, 365], 'annual': [12, 52], 'month': [30, 4, 12], 'months': [30, 4, 12],
    'monthly': [12, 4, 30], 'dollar': [100], 'dollars': [100], 'cent': [100], 'cents': [100], 'foot': [12],
    'feet': [12, 3], 'yard': [3], 'yards': [3], 'pound': [16], 'pounds': [16], 'ounce': [16], 'ounces': [16],
    'kilometer': [1000], 'kilometers': [1000], 'kilogram': [1000], 'kilograms': [1000], 'meter': [100, 1000],
    'meters': [100, 1000], 'liter': [1000], 'liters': [1000], 'gallon': [4], 'gallons': [4],
    'quart': [4, 2], 'quarts': [4, 2], 'decade': [10], 'century': [100],
}


def numbers_of(text):
    out = []
    for m in NUM.finditer(text):
        out.append(float(m.group(1).replace(',', '')))
    return out


def words_of(text):
    return re.findall(r"[a-z]+|%", text.lower())


def load_kb(path):
    """word (lower case) -> values, from k.number wires."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
    from wirevm.sop import parse as sop_parse
    out = {}
    for w in sop_parse(open(path, encoding='utf-8').read()):
        if w.type == 'k.number':
            out.setdefault(w.get('word').lower(), set()).add(float(w.get('value')))
    return out


def kb_values(question, kb):
    """Values of the KB words that occur in the question: single words in any inflection (the KB lookup's
    normal form), phrases as written."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
    from wirevm.kb import normal
    text = question.lower()
    tokens = set(re.findall(r"[a-z]+(?:-[a-z]+)?", text))
    forms = tokens | {normal(t) for t in tokens}
    found = set()
    for word, values in kb.items():
        if (' ' in word and re.search(r'\b' + re.escape(word) + r'\b', text)) or word in forms:
            found |= values
    return found

class Bad(Exception):
    pass


def parse_expr(src):
    """An arithmetic expression as a nested tuple: ('num', value) or (op, left, right)."""
    src = src.strip().replace(',', '').replace('x', '*').replace('X', '*').replace('$', '')
    src = re.sub(r'(\d(?:\.\d+)?)%', r'(\1/100)', src)
    if not src:
        raise Bad('empty')
    try:
        tree = ast.parse(src, mode='eval').body
    except SyntaxError:
        raise Bad('syntax')

    def walk(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return ('num', float(n.value))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return ('-', ('num', 0.0), walk(n.operand))
        if isinstance(n, ast.BinOp):
            op = {ast.Add: '+', ast.Sub: '-', ast.Mult: '*', ast.Div: '/'}.get(type(n.op))
            if op is None:
                raise Bad('operator')
            return (op, walk(n.left), walk(n.right))
        raise Bad('node')
    return walk(tree)


def evaluate(t):
    if t[0] == 'num':
        return t[1]
    a, b = evaluate(t[1]), evaluate(t[2])
    if t[0] == '+':
        return a + b
    if t[0] == '-':
        return a - b
    if t[0] == '*':
        return a * b
    if b == 0:
        raise Bad('zero')
    return a / b


def ops_in(t):
    return 0 if t[0] == 'num' else 1 + ops_in(t[1]) + ops_in(t[2])


def literals(t):
    return [t[1]] if t[0] == 'num' else literals(t[1]) + literals(t[2])


def same(a, b):
    return abs(a - b) <= 1e-6 * max(1.0, abs(a), abs(b))


def member(v, pool):
    return any(same(v, x) for x in pool)


def const_fp(v):
    """A constant as an element of Z_p (a decimal becomes numerator / 10^k)."""
    for k in range(0, 7):
        scaled = v * 10 ** k
        if abs(scaled - round(scaled)) < 1e-9:
            num = int(round(scaled)) % P
            return num * pow(10 ** k % P, P - 2, P) % P
    return None


def fp_of(t, leaf_fp):
    """Fingerprint of an expression; leaf_fp maps a literal to its fingerprint (None = cannot)."""
    if t[0] == 'num':
        return leaf_fp(t[1])
    a, b = fp_of(t[1], leaf_fp), fp_of(t[2], leaf_fp)
    if a is None or b is None:
        return None
    if t[0] == '+':
        return (a + b) % P
    if t[0] == '-':
        return (a - b) % P
    if t[0] == '*':
        return a * b % P
    if b == 0:
        return None
    return a * pow(b, P - 2, P) % P


def tree_size(t, result_size):
    """Operations in the expression once earlier results are expanded down to the question's numbers."""
    if t[0] == 'num':
        return result_size(t[1])
    return 1 + tree_size(t[1], result_size) + tree_size(t[2], result_size)


def load(path, limit):
    rows = []
    with open(path, encoding='utf-8') as fh:
        for i, line in enumerate(fh):
            if limit and i >= limit:
                break
            row = json.loads(line)
            body, _, final = row['answer'].rpartition('####')
            try:
                final = float(final.strip().replace(',', ''))
            except ValueError:
                continue
            rows.append({'id': f'p{i}', 'question': row['question'], 'solution': body, 'answer': final})
    return rows


def analyse(row, rng, kb=None):
    """Reference computation of one problem: steps, grounding of every literal, fingerprints."""
    qnums, occurrences = [], numbers_of(row['question'])
    for v in occurrences:
        if not member(v, qnums):
            qnums.append(v)
    words = set(words_of(row['question']))
    lexicon = {float(NUMBER_WORDS[w]) for w in words if w in NUMBER_WORDS}
    world = {float(c) for w in words if w in WORLD for c in WORLD[w]}
    leaf = {v: rng.randrange(2, P) for v in qnums}           # the question's numbers are variables
    steps, results = [], []                                   # results: (value, fp, tree size)
    info = {'row': row, 'qnums': qnums, 'leaf': leaf, 'steps': steps, 'parsed': True, 'kinds': collections.Counter(),
            'implicit': [], 'lexicon': lexicon, 'world': world,
            'kb': kb_values(row['question'], kb) if kb is not None else set()}
    for src, val in NOTE.findall(row['solution']):
        try:
            tree = parse_expr(src)
            value = evaluate(tree)
            stated = float(val.strip().replace(',', '').replace('$', '').rstrip('%'))
        except (Bad, ValueError):
            info['parsed'] = False
            return info
        kinds, wires = [], []
        for lit in literals(tree):
            # wires that hold this value: places in the question, and earlier results
            wires.append(sum(same(lit, v) for v in occurrences) + sum(same(lit, r[0]) for r in results))
            if member(lit, [r[0] for r in results]):
                kinds.append('result')
            elif member(lit, qnums):
                kinds.append('question')
            else:
                kinds.append('implicit')
                info['implicit'].append(lit)
        info['kinds'].update(kinds)

        def leaf_fp(lit):
            for v, f, _ in reversed(results):                 # the most recent earlier result first
                if same(v, lit):
                    return f
            for v in qnums:
                if same(v, lit):
                    return leaf[v]
            return const_fp(lit)

        def result_size(lit):
            for v, _, size in reversed(results):
                if same(v, lit):
                    return size
            return 0

        fp = fp_of(tree, leaf_fp)
        size = tree_size(tree, result_size)
        steps.append({'tree': tree, 'ops': ops_in(tree), 'value': value, 'stated': stated, 'fp': fp,
                      'pool': [(v, f) for v, f, _ in results], 'kinds': kinds, 'size': size, 'wires': wires})
        results.append((value, fp, size))
    info['consistent'] = bool(steps) and all(same(s['value'], s['stated']) for s in steps)
    info['reaches'] = bool(steps) and same(steps[-1]['value'], row['answer'])
    return info


def run_search(binary, jobs):
    """jobs: (id, S, target, gold fp, [(value, fp)]) -> {id: (hits per size, gold size, status)}"""
    text = ''.join(f"{i} {s} {t!r} {g or 0} {len(lv)} " + ' '.join(f'{v!r} {f}' for v, f in lv) + '\n'
                   for i, s, t, g, lv in jobs)
    out = subprocess.run([binary], input=text, capture_output=True, text=True, check=True).stdout
    res = {}
    for line in out.splitlines():
        p = line.split()
        size = int(p[2])
        res[p[0]] = ([int(x) for x in p[3:3 + size]], int(p[3 + size]), p[4 + size])
    return res


def pct(a, b):
    return round(100.0 * a / b, 1) if b else 0.0


def main():
    args = sys.argv[1:]
    out_path, limit = None, 0
    if '--out' in args:
        k = args.index('--out'); out_path = args[k + 1]; del args[k:k + 2]
    if '--limit' in args:
        k = args.index('--limit'); limit = int(args[k + 1]); del args[k:k + 2]
    kb = None
    if '--kb' in args:
        k = args.index('--kb'); kb = load_kb(args[k + 1]); del args[k:k + 2]
    data_path, binary = args
    rng = random.Random(20261212)
    rows = load(data_path, limit)
    infos = [analyse(r, rng, kb) for r in rows]
    R = {'problems': len(rows)}

    # ---- M1 grounding ---------------------------------------------------------------------------------
    ok = [x for x in infos if x['parsed'] and x['steps']]
    good = [x for x in ok if x['consistent'] and x['reaches']]
    R['m1'] = m1 = {}
    m1['parsed_arithmetic'] = pct(len(ok), len(rows))
    m1['consistent_and_reaches_answer'] = pct(len(good), len(rows))
    ops = collections.Counter()
    for x in good:
        for s in x['steps']:
            def count(t):
                if t[0] != 'num':
                    ops[t[0]] += 1; count(t[1]); count(t[2])
            count(s['tree'])
    total_ops = sum(ops.values())
    m1['operations'] = {k: pct(v, total_ops) for k, v in ops.most_common()}
    per = [sum(s['ops'] for s in x['steps']) for x in good]
    hist = collections.Counter(min(n, 9) for n in per)
    m1['operations_per_problem'] = {'mean': round(statistics.mean(per), 2), 'median': statistics.median(per),
                                    'share': {str(k) + ('+' if k == 9 else ''): pct(hist[k], len(good)) for k in sorted(hist)}}
    kinds = collections.Counter()
    for x in good:
        kinds.update(x['kinds'])
    m1['operands'] = {k: pct(v, sum(kinds.values())) for k, v in kinds.most_common()}
    grounded = [x for x in good if not x['implicit']]
    with_lex = [x for x in good if all(member(v, x['lexicon']) for v in x['implicit'])]
    with_world = [x for x in good if all(member(v, x['lexicon'] | x['world']) for v in x['implicit'])]
    m1['problems_grounded'] = {
        'digits_in_question_only': pct(len(grounded), len(good)),
        'plus_number_words': pct(len(with_lex), len(good)),
        'plus_unit_and_calendar_constants': pct(len(with_world), len(good)),
    }
    if kb is not None:
        with_kb = [x for x in good if all(member(v, x['kb']) for v in x['implicit'])]
        with_both = [x for x in good if all(member(v, x['kb'] | x['lexicon'] | x['world']) for v in x['implicit'])]
        missing = collections.Counter()
        for x in good:
            for v in set(x['implicit']):
                if not member(v, x['kb']):
                    missing[int(v) if float(v).is_integer() else v] += 1
        m1['problems_grounded_kb'] = {
            'kb_wires_words': len(kb),
            'digits_plus_kb': pct(len(with_kb), len(good)),
            'digits_plus_kb_plus_hand_lexicon': pct(len(with_both), len(good)),
            'constants_most_often_not_in_kb': [[k, pct(v, len(good))] for k, v in missing.most_common(10)],
        }
    imp = collections.Counter()
    for x in good:
        for v in set(x['implicit']):
            imp[int(v) if float(v).is_integer() else v] += 1
    m1['top_implicit_constants'] = [[k, pct(v, len(good))] for k, v in imp.most_common(12)]
    m1['distinct_numbers_in_question'] = {'mean': round(statistics.mean(len(x['qnums']) for x in good), 2),
                                          'p90': sorted(len(x['qnums']) for x in good)[int(0.9 * len(good))]}

    # ---- M2 answer only -------------------------------------------------------------------------------
    jobs, meta = [], {}
    for x in grounded:
        last = x['steps'][-1]
        size = last['size']
        if not 1 <= size <= 4 or len(x['qnums']) > 9 or last['fp'] is None:
            continue
        jobs.append((x['row']['id'], size, x['row']['answer'], last['fp'], [(v, x['leaf'][v]) for v in x['qnums']]))
        meta[x['row']['id']] = size
    res = run_search(binary, jobs)
    R['m2'] = m2 = {'problems': len(jobs), 'share_of_all': pct(len(jobs), len(rows)), 'by_size': {}}
    allrows = []
    for size in (1, 2, 3, 4):
        ids = [i for i in res if meta[i] == size and res[i][2] == 'ok']
        if not ids:
            continue
        found = [i for i in ids if res[i][1] > 0]
        totals = [sum(res[i][0]) for i in ids]
        shortcut = [i for i in ids if sum(res[i][0][:size - 1]) > 0]
        unique = [i for i in ids if sum(res[i][0]) == 1 and res[i][1] > 0]
        # the smallest trace, ties broken at random: the chance that it is the reference
        chance = []
        for i in ids:
            h, g, _ = res[i]
            first = next((k for k, n in enumerate(h) if n), None)
            chance.append(0.0 if first is None else (1.0 / h[first] if g == first + 1 else 0.0))
        m2['by_size'][str(size)] = {
            'problems': len(ids), 'reference_found': pct(len(found), len(ids)),
            'median_distinct_traces': statistics.median(totals), 'mean_distinct_traces': round(statistics.mean(totals), 1),
            'reference_is_the_only_trace': pct(len(unique), len(ids)),
            'a_smaller_wrong_trace_exists': pct(len(shortcut), len(ids)),
            'smallest_trace_is_reference': round(100 * statistics.mean(chance), 1),
        }
        allrows += [(size, sum(res[i][0]), c, i in unique, i in shortcut) for i, c in zip(ids, chance)]
    m2['all'] = {
        'problems': len(allrows),
        'median_distinct_traces': statistics.median(r[1] for r in allrows),
        'reference_is_the_only_trace': pct(sum(r[3] for r in allrows), len(allrows)),
        'a_smaller_wrong_trace_exists': pct(sum(r[4] for r in allrows), len(allrows)),
        'smallest_trace_is_reference': round(100 * statistics.mean(r[2] for r in allrows), 1),
    }

    # ---- M3 waypoints ---------------------------------------------------------------------------------
    # Every calculator note is a target. Leaves: the question's numbers, the earlier results, and (second
    # run) the constants the reference uses that the question does not show.
    for name, oracle in (('question_numbers_and_results', False), ('plus_needed_constants', True)):
        jobs, owner = [], {}
        for x in good:
            for k, s in enumerate(x['steps']):
                if s['ops'] == 0 or s['ops'] > 3 or s['fp'] is None:
                    continue
                leaves = [(v, x['leaf'][v]) for v in x['qnums']] + [(v, f) for v, f in s['pool'] if f is not None]
                if oracle:
                    for lit, kind in zip(literals(s['tree']), s['kinds']):
                        if kind == 'implicit' and const_fp(lit) is not None:
                            leaves.append((lit, const_fp(lit)))
                elif 'implicit' in s['kinds']:
                    continue
                if len(leaves) > 14:
                    continue
                jid = f"{x['row']['id']}.{k}"
                jobs.append((jid, s['ops'], s['value'], s['fp'], leaves))
                owner[jid] = x['row']['id']
        res = run_search(binary, jobs)
        steps_total = len(res)
        found = [j for j in res if res[j][1] > 0]
        unique = [j for j in res if sum(res[j][0]) == 1 and res[j][1] > 0]
        first_ok = []
        for j in res:
            h, g, _ = res[j]
            first = next((k for k, n in enumerate(h) if n), None)
            first_ok.append(0.0 if first is None else (1.0 / h[first] if g == first + 1 else 0.0))
        by_problem = collections.defaultdict(list)
        for j, c in zip(res, first_ok):
            by_problem[owner[j]].append(c)
        covered = {x['row']['id'] for x in good
                   if all(f"{x['row']['id']}.{k}" in res for k, s in enumerate(x['steps']) if s['ops'] > 0)}
        whole = [1.0 if all(c == 1.0 for c in by_problem[i]) else 0.0 for i in covered if i in by_problem]
        prob = []
        for i in covered:
            if i in by_problem:
                p = 1.0
                for c in by_problem[i]:
                    p *= c
                prob.append(p)
        R.setdefault('m3', {})[name] = {
            'steps': steps_total, 'reference_found': pct(len(found), steps_total),
            'median_distinct_traces_per_step': statistics.median(sum(res[j][0]) for j in res),
            'reference_is_the_only_trace': pct(len(unique), steps_total),
            'smallest_trace_is_reference': round(100 * statistics.mean(first_ok), 1),
            'problems_fully_covered': len(prob), 'share_of_all': pct(len(prob), len(rows)),
            'whole_trace_recovered_for_certain': round(100 * statistics.mean(whole), 1) if whole else 0.0,
            'whole_trace_recovered_expected': round(100 * statistics.mean(prob), 1) if prob else 0.0,
        }

    # ---- M4 expressions -------------------------------------------------------------------------------
    steps = [s for x in good for s in x['steps'] if s['ops'] > 0]
    one = [s for s in steps if all(w == 1 for w in s['wires'])]
    one_or_const = [s for s in steps if all(w == 1 or k == 'implicit' for w, k in zip(s['wires'], s['kinds']))]
    whole = [x for x in good if all(all(w == 1 for w in s['wires']) for s in x['steps'])]
    whole_const = [x for x in good if all(all(w == 1 or k == 'implicit' for w, k in zip(s['wires'], s['kinds']))
                                          for s in x['steps'])]
    choices = []
    for x in good:
        n = 1
        for s in x['steps']:
            for w, k in zip(s['wires'], s['kinds']):
                if k != 'implicit':
                    n *= max(w, 1)
        choices.append(n)
    R['m4'] = {
        'steps': len(steps),
        'steps_every_operand_names_one_wire': pct(len(one), len(steps)),
        'steps_one_wire_or_a_constant': pct(len(one_or_const), len(steps)),
        'problems': len(good),
        'problems_whole_trace_determined': pct(len(whole), len(good)),
        'problems_determined_up_to_constants': pct(len(whole_const), len(good)),
        'problems_at_most_4_candidate_traces': pct(sum(n <= 4 for n in choices), len(good)),
        'median_candidate_traces': statistics.median(choices),
    }

    text = json.dumps(R, indent=2)
    print(text)
    if out_path:
        with open(out_path, 'w', encoding='utf-8') as fh:
            fh.write(text + '\n')


if __name__ == '__main__':
    main()
