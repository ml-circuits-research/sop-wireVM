"""Text-to-text datasets: pairs of circuits read by soplang-nlu, for a model that writes syntax wires as well as
tool calls (DS33).

Every text, input or output, is read by soplang-nlu; nothing here writes a syntax wire. Three tasks, all built
from plain text with no labelling by hand:

  realize    the circuit of a sentence -> its text. Free: every reading is one example. Teaches the way back from
             wires to words.
  document   the circuits of the sentences of a text, in order, learned as a language model learns a text:
             every token from the ones before it. Free on any corpus (here GSM8K questions; on the DGX Spark,
             TinyStories and other corpora). Training rows only.
  continue   the circuits of the sentences so far -> the circuit of the next sentence: the same skill, measured.
             Test rows only.
  dialogue   a conversation: every turn is its role (a doc.turn wire), then the circuits of its sentences.
             Training rows of conversation corpora (SODA, chat data).
  reply      the turns so far -> the next turn. Test rows only.
  explain    a GSM8K question -> its worked solution, sentence by sentence: the tool calls of each sentence
             (from the calculator notes <<48/2=24>> the solution already has), then the sentence's circuit, and
             tool.halt with the answer. Text out and tool calls in one sequence.

The same discipline as datasets/mix-v1 (wirevm/datasets.py): built once, split by a hash of the source text
(never by chance at training time), a manifest with counts, sources, licences, the reader and a SHA-256 of the
file; load() refuses a file that does not match. The rows go to runs/textdata/ (they are large); the manifest is
kept in datasets/.

  python3 -m wirevm.textdata build --name text-v1 --gsm8k ../grade-school-math/grade_school_math/data
  python3 -m wirevm.textdata build --name stories-v1 --corpus stories.jsonl --field text --licence CDLA-Sharing-1.0
"""
import argparse
import ast
import gzip
import hashlib
import json
import os
import re

from . import reading
from .sop import REF, STR, Wire, format_wire

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'runs', 'textdata')
MANIFESTS = os.path.join(ROOT, 'datasets')
SENTENCE_END = re.compile(r'(?<=[.!?])\s+(?=[A-Z0-9"$])')
NOTE = re.compile(r'<<([^<>=]*)=([^<>]*)>>')
OPS = {ast.Add: 'tool.add', ast.Sub: 'tool.sub', ast.Mult: 'tool.mul', ast.Div: 'tool.div'}


def sentences(text):
    """A text cut into sentences at a stop followed by a capital or a digit (a cut of the text, not an analysis)."""
    return [s for s in SENTENCE_END.split(text.strip()) if s]


def split_of(key, test=10):
    """train or test, fixed by the text: the same text is in the same part on every machine."""
    return 'test' if int(hashlib.sha256(key.encode()).hexdigest(), 16) % 100 < test else 'train'


def _number(text):
    text = text.replace(',', '')
    value = float(text)
    return str(int(value)) if value == int(value) else repr(value)


class Calls:
    """Tool calls from calculator notes. A note 48/2=24 becomes @c1 tool.div a="48" b="2"; a number that an
    earlier call produced is a reference to that call, so the chain of results is explicit. Only + - * / of
    numbers are taken; any other note drops the problem (counted)."""

    def __init__(self):
        self.wires, self.made = [], {}

    def note(self, expr):
        try:
            return self._call(ast.parse(expr.replace(',', ''), mode='eval').body)[0]
        except (SyntaxError, ValueError, KeyError, ZeroDivisionError):
            return None

    def _value(self, node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            number = _number(str(node.value))
            return ((REF, self.made[number]) if number in self.made else (STR, number)), node.value
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant):
            return (STR, _number(str(-node.operand.value))), -node.operand.value
        call, value = self._call(node)
        return (REF, call), value

    def _call(self, node):
        if not isinstance(node, ast.BinOp) or type(node.op) not in OPS:
            raise KeyError(type(node).__name__)
        (a, x), (b, y) = self._value(node.left), self._value(node.right)
        value = x / y if isinstance(node.op, ast.Div) else {ast.Add: x + y, ast.Sub: x - y, ast.Mult: x * y}[type(node.op)]
        wire = Wire(f'c{len(self.wires) + 1}', OPS[type(node.op)], [('a', a[0], a[1]), ('b', b[0], b[1])])
        self.wires.append(wire)
        self.made[_number(str(value))] = wire.id
        return wire.id, value


def explain_rows(problems):
    """GSM8K problems -> rows of the explain task, and the texts that must be read."""
    rows, skipped = [], {'a note that is not + - * / of numbers': 0, 'no final answer': 0}
    for prob in problems:
        lines = [l.strip() for l in prob['answer'].split('\n') if l.strip()]
        if not lines or not lines[-1].startswith('####'):
            skipped['no final answer'] += 1
            continue
        calls, steps, ok = Calls(), [], True
        for line in lines[:-1]:
            made = []
            for expr, _result in NOTE.findall(line):
                call = calls.note(expr)
                if call is None:
                    ok = False
                    break
                made.append(call)
            if not ok:
                break
            steps.append({'calls': made, 'text': re.sub(r'\s+', ' ', NOTE.sub('', line)).strip()})
        if not ok:
            skipped['a note that is not + - * / of numbers'] += 1
            continue
        rows.append({'question': prob['question'], 'steps': steps, 'answer': _number(lines[-1][4:].strip()),
                     'calls': [format_wire(w) for w in calls.wires]})
    return rows, skipped


def _read_all(texts, jobs=1):
    found = reading.read(texts, jobs=jobs)
    return dict(zip(texts, found))


def _sentence_rows(key, ss, circuits, source, add, window=8):
    """document rows (train) or continue rows (test) of one text cut into sentences."""
    split = split_of(key)
    if not all(circuits) or len(circuits) < 2:
        return
    if split == 'train':
        add({'task': 'document', 'split': split, 'source': source, 'circuits': circuits, 'text': ' '.join(ss)})
    else:
        for k in range(1, len(circuits)):
            add({'task': 'continue', 'split': split, 'source': source, 'context': circuits[max(0, k - window):k],
                 'output': circuits[k], 'text': ss[k]})


def build_gsm8k(folder, name, limit=None, jobs=1):
    problems = []
    for part in ('train', 'test'):
        with open(os.path.join(folder, f'{part}.jsonl')) as fh:
            problems += [json.loads(l) for l in fh]
    problems = problems[:limit] if limit else problems
    explain, skipped = explain_rows(problems)
    texts = sorted({s for p in problems for s in sentences(p['question'])} | {p['question'] for p in problems}
                   | {st['text'] for r in explain for st in r['steps']})
    read = _read_all(texts, jobs)
    out, counts, unread = [], {}, 0

    def add(row):
        out.append(row)
        key = (row['task'], row['split'])
        counts[key] = counts.get(key, 0) + 1

    by_question = {r['question']: r for r in explain}
    for p in problems:
        split = split_of(p['question'])
        said = sentences(p['question']) + [st['text'] for st in by_question.get(p['question'], {'steps': []})['steps']]
        for s in dict.fromkeys(said):                 # realisation is learned sentence by sentence
            if read.get(s):
                add({'task': 'realize', 'split': split, 'source': 'gsm8k', 'input': read[s], 'text': s})
        circuits = [read.get(s) for s in sentences(p['question'])]
        _sentence_rows(p['question'], sentences(p['question']), circuits, 'gsm8k', add)
        unread += not all(circuits)
    for r in explain:
        circuits = [read.get(st['text']) for st in r['steps']]
        if not read.get(r['question']) or not all(circuits):
            unread += 1
            continue
        add({'task': 'explain', 'split': split_of(r['question']), 'source': 'gsm8k', 'input': read[r['question']],
             'steps': [{'calls': st['calls'], 'output': c, 'text': st['text']} for st, c in zip(r['steps'], circuits)],
             'calls': r['calls'], 'answer': r['answer']})
    meta = {'sources': {'gsm8k': {'licence': 'MIT', 'url': 'https://github.com/openai/grade-school-math',
                                  'problems': len(problems)}},
            'skipped': {**skipped, 'a text with no valid circuit': unread}}
    return write(name, out, counts, meta)


def build_corpus(path, field, name, licence, limit=None, jobs=1):
    """Any corpus of texts (one JSON object per line) -> realize, document and continue rows."""
    with open(path) as fh:
        texts = [json.loads(l)[field] for l in fh]
    texts = texts[:limit] if limit else texts
    cut = {t: sentences(re.sub(r'\s+', ' ', t)) for t in texts}
    read = _read_all(sorted({s for ss in cut.values() for s in ss}), jobs)
    out, counts, unread = [], {}, 0

    def add(row):
        out.append(row)
        counts[(row['task'], row['split'])] = counts.get((row['task'], row['split']), 0) + 1

    for t, ss in cut.items():
        circuits = [read.get(s) for s in ss]
        for s, c in zip(ss, circuits):
            if c:
                add({'task': 'realize', 'split': split_of(t), 'source': name, 'input': c, 'text': s})
        _sentence_rows(t, ss, circuits, name, add)
        unread += not all(circuits)
    return write(name, out, counts, {'sources': {name: {'licence': licence, 'file': os.path.basename(path), 'texts': len(texts)}},
                                     'skipped': {'a text with a sentence with no valid circuit': unread}})


def build_dialogues(path, name, licence, limit=None, jobs=1, window=6):
    """A corpus of conversations, one JSON object per line: {"turns": [{"role": ..., "text": ...}, ...]}
    (spark/prepare-corpus.py writes this from SODA or chat datasets). Train rows are whole conversations
    (task dialogue: every turn is its role, then the circuits of its sentences); test rows ask for the next
    turn from the turns before it (task reply). Realize rows come from every sentence read."""
    with open(path) as fh:
        convs = [json.loads(l)['turns'] for l in fh]
    convs = convs[:limit] if limit else convs
    cut = [[(t['role'], sentences(re.sub(r'\s+', ' ', t['text']))) for t in turns if t['text'].strip()] for turns in convs]
    read = _read_all(sorted({s for turns in cut for _, ss in turns for s in ss}), jobs)
    out, counts, unread = [], {}, 0

    def add(row):
        out.append(row)
        counts[(row['task'], row['split'])] = counts.get((row['task'], row['split']), 0) + 1

    for turns in cut:
        key = json.dumps(turns)
        split = split_of(key)
        circ = [{'role': role, 'circuits': [read.get(s) for s in ss], 'text': ' '.join(ss)} for role, ss in turns]
        for role, ss in turns:
            for s in ss:
                if read.get(s):
                    add({'task': 'realize', 'split': split, 'source': name, 'input': read[s], 'text': s})
        if not all(all(t['circuits']) for t in circ) or len(circ) < 2:
            unread += 1
            continue
        if split == 'train':
            add({'task': 'dialogue', 'split': split, 'source': name, 'turns': circ})
        else:
            for k in range(1, len(circ)):
                add({'task': 'reply', 'split': split, 'source': name, 'context': circ[max(0, k - window):k], 'turn': circ[k]})
    return write(name, out, counts, {'sources': {name: {'licence': licence, 'file': os.path.basename(path), 'conversations': len(convs)}},
                                     'skipped': {'a conversation with a sentence with no valid circuit': unread}})


def write(name, rows, counts, meta):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + '.jsonl.gz')
    with gzip.GzipFile(path, 'wb', mtime=0) as fh:
        for row in rows:
            fh.write((json.dumps(row, sort_keys=True) + '\n').encode())
    digest = hashlib.sha256(open(path, 'rb').read()).hexdigest()
    manifest = {'name': name, 'file': os.path.relpath(path, ROOT), 'sha256': digest, 'rows': len(rows),
                'reader': reading.reader_name(),
                'counts': {f'{task}/{split}': n for (task, split), n in sorted(counts.items())}, **meta}
    os.makedirs(MANIFESTS, exist_ok=True)
    with open(os.path.join(MANIFESTS, name + '.json'), 'w') as fh:
        json.dump(manifest, fh, indent=1)
    return manifest


def load(name, task=None, split=None):
    """The rows of a built dataset, checked against its manifest."""
    with open(os.path.join(MANIFESTS, name + '.json')) as fh:
        manifest = json.load(fh)
    path = os.path.join(ROOT, manifest['file'])
    if hashlib.sha256(open(path, 'rb').read()).hexdigest() != manifest['sha256']:
        raise ValueError(f'{path} does not match its manifest; build it again')
    with gzip.open(path, 'rt') as fh:
        rows = [json.loads(l) for l in fh]
    return [r for r in rows if (task is None or r['task'] == task) and (split is None or r['split'] == split)]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('command', choices=['build'])
    ap.add_argument('--name', required=True)
    ap.add_argument('--gsm8k', help='the folder with train.jsonl and test.jsonl of GSM8K')
    ap.add_argument('--corpus', help='a JSON-lines file of texts')
    ap.add_argument('--dialogues', help='a JSON-lines file of conversations: {"turns": [{"role", "text"}]}')
    ap.add_argument('--field', default='text')
    ap.add_argument('--licence', default='unknown')
    ap.add_argument('--limit', type=int)
    ap.add_argument('--jobs', type=int, default=1, help='soplang-nlu reader processes at once')
    a = ap.parse_args()
    if a.gsm8k:
        m = build_gsm8k(a.gsm8k, a.name, a.limit, a.jobs)
    elif a.dialogues:
        m = build_dialogues(a.dialogues, a.name, a.licence, a.limit, a.jobs)
    elif a.corpus:
        m = build_corpus(a.corpus, a.field, a.name, a.licence, a.limit, a.jobs)
    else:
        raise SystemExit('give --gsm8k, --corpus or --dialogues')
    print(json.dumps({k: m[k] for k in ('rows', 'counts', 'skipped')}, indent=1))


if __name__ == '__main__':
    main()
