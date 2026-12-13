"""The benchmark of taught TWires: verified examples kept in the repository (benchmarks/teach/).

One JSON-lines file per TWire and a manifest. An example holds the problem (text, circuit, answer), its trace
(calls, and the calls as SOP wires), one twin, its template and split, and provenance: the spec and the
plugin it came from with their SHA-256, and the generation seed. add() refuses an example whose trace does not
replay on a fresh machine to its answer and to its twin's answer; verify() replays every example again, so a
later change to a TWire that breaks an old example is caught by the tests.

Only held-out problems are added (never training problems), a few per split, so the files stay small enough
to commit and read. Bulk generated data stays in the work directory, which git ignores.
"""
import hashlib
import importlib
import json
import os

from .data import replays

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'benchmarks', 'teach')
LIMIT = 60                      # examples per TWire: a benchmark to read, not a training set


class Refused(Exception):
    pass


def sha256(path):
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def file_of(twire, root=ROOT):
    return os.path.join(root, twire.replace('.', '-') + '.jsonl')


def load_json(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def read(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding='utf-8') as fh:
        return [json.loads(line) for line in fh if line.strip()]


def pick(data, per_split):
    """Up to per_split kept problems of each held-out split, half that use the TWire, half contrast."""
    out = []
    for split in ('test_numbers', 'test_words', 'test_wording'):
        kept = [p for p in data.get(split, []) if 'trace' in p]
        use = [p for p in kept if p['use']][:(per_split + 1) // 2]
        contrast = [p for p in kept if not p['use']][:per_split - len(use)]
        out += use + contrast
    return out


def example(spec, p, seed):
    plugin = importlib.import_module(spec.plugin).__file__
    t = p['twins'][0]
    return {'id': p['id'], 'twire': spec.twire, 'template': p['template'], 'use': p['use'], 'split': p['split'],
            'text': p['text'], 'sop': p['sop'], 'answer': p['answer'], 'trace': p['trace'], 'trace_sop': p['trace_sop'],
            'twin': {'text': t['text'], 'sop': t['sop'], 'answer': t['answer']},
            'provenance': {'spec': os.path.relpath(spec.path, os.path.join(ROOT, '..', '..')),
                           'spec_sha256': sha256(spec.path), 'plugin': spec.plugin, 'plugin_sha256': sha256(plugin),
                           'generation_seed': seed, 'made_by': 'python3 -m wirevm.teach'}}


def check_example(e):
    """None when the example replays to its answer and its twin's answer, else the reason."""
    if not replays(e['sop'], e['trace'], e['answer'])[0]:
        return f"{e['id']}: the trace does not replay to {e['answer']}"
    if not replays(e['twin']['sop'], e['trace'], e['twin']['answer'])[0]:
        return f"{e['id']}: the trace does not replay to the twin's answer {e['twin']['answer']}"
    return None


def add(spec, data, seed, per_split=8, root=ROOT):
    """Append verified held-out examples of one TWire. Returns {added, skipped_as_present, file}."""
    os.makedirs(root, exist_ok=True)
    path = file_of(spec.twire, root)
    have = read(path)
    texts = {e['text'] for e in have}
    new = [example(spec, p, seed) for p in pick(data, per_split) if p['text'] not in texts]
    for e in new:
        why = check_example(e)
        if why:
            raise Refused(why)
    if len(have) + len(new) > LIMIT:
        raise Refused(f'{spec.twire}: {len(have)} + {len(new)} examples would pass the limit of {LIMIT} per TWire')
    with open(path, 'a', encoding='utf-8') as fh:
        for e in new:
            fh.write(json.dumps(e, ensure_ascii=False) + '\n')
    manifest_path = os.path.join(root, 'manifest.json')
    manifest = load_json(manifest_path) if os.path.exists(manifest_path) else {}
    every = have + new
    manifest[spec.twire] = {'file': os.path.basename(path), 'examples': len(every),
                            'use': sum(e['use'] for e in every), 'contrast': sum(not e['use'] for e in every),
                            'splits': sorted({e['split'] for e in every}),
                            'spec': every[0]['provenance']['spec'] if every else None,
                            'spec_sha256': sorted({e['provenance']['spec_sha256'] for e in every}),
                            'plugin': spec.plugin}
    with open(manifest_path, 'w', encoding='utf-8') as fh:
        json.dump(dict(sorted(manifest.items())), fh, indent=2)
        fh.write('\n')
    return {'added': len(new), 'already_present': len(pick(data, per_split)) - len(new),
            'file': os.path.relpath(os.path.normpath(path), os.path.normpath(os.path.join(ROOT, '..', '..'))),
            'examples_now': len(every)}


def verify(root=ROOT):
    """Replay every example of the benchmark. Returns (examples, [failures])."""
    manifest_path = os.path.join(root, 'manifest.json')
    if not os.path.exists(manifest_path):
        return 0, []
    manifest = load_json(manifest_path)
    n, failures = 0, []
    for twire, entry in manifest.items():
        importlib.import_module(entry['plugin'])
        examples = read(os.path.join(root, entry['file']))
        if len(examples) != entry['examples']:
            failures.append(f"{twire}: the manifest says {entry['examples']} examples, the file has {len(examples)}")
        for e in examples:
            n += 1
            why = check_example(e)
            if why:
                failures.append(why)
    return n, failures
