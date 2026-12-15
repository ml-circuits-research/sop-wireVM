"""Frozen external panels and scoring. None of these fields enter the search ranker."""
import json
import os
from hashlib import sha256
from pathlib import Path

from benchmark import held
from spec import scenarios
from wirevm import VM, parse, serialize
from wirevm.tools import conversation

WORK = Path(os.getenv('WIREVM_DATA', '../external-data/wirevm'))
SPLITS = ('test', 'value', 'wording', 'long')
EXPECTED = {
    'e38/read.json': '0d9cca902d2788c5c2bb3252a6e219cf6e833e0659d88a963c0dea6ea618e8e9',
    'memory': 'b0bb54f76cfeb04dd17f6ee92109004b7b0db7463f1acaa4499bcc6b1ad6a73e',
    'e41/fixtures.json': '73069c17c3637c1ef6d7582ff06b811e82fd5ccfce462c419fa8e2dc0f33b3c6',
    'e48/test.json': '903fd12bfd06f63edea118260287fa36c101389e21d5e64db732a3871356c3f8',
    'social': '700017b61d66a8bdee4a4456a91e3fb7cb68180d4f663e835e6e1e4d68ac7a2e',
}


def pinned(name, rows=None):
    raw = (WORK / name).read_bytes() if rows is None else json.dumps(rows).encode()
    if sha256(raw).hexdigest() != EXPECTED[name]:
        raise ValueError('panel fingerprint mismatch for ' + name)
    return json.loads(raw)


def joined(sops):
    graph = {}
    for i, sop in enumerate(sops):
        VM(ctxt=graph, name=f's{i}').remember(sop)
    return serialize(list(graph.values()))


def load(reader):
    facts = pinned('e48/test.json')
    social = pinned('social', list(held()))
    memory = pinned('memory', [list(scenarios(split, 100)) for split in SPLITS])
    known = pinned('e38/read.json')
    snapshot = pinned('e41/fixtures.json')
    # The reader cache is only a speedup. Ask rVSS for every missing input.
    texts = sorted({text for _, _, context, q, _ in facts for text in context + [q]})
    reason = dict(zip(texts, reader.read(texts), strict=True))
    if not all(reason.values()):
        raise ValueError('unreadable input, keep all cases')
    # Warm all nominal realizations so the reader is called in batches.
    texts = set(known.values()) | set(snapshot['query'].values()) | set(reason.values())
    texts.update(sop for _, sop, _, _ in social)
    possible = {t for s in texts if s for w in parse(s) if w.type == 'syntax.nominal'
                for _, t in conversation.topic_variants(w)}
    possible.update(v + '.' for v in list(reason) if v.isalpha())
    possible.update(w.get('head') + '.' for s in texts if s for w in parse(s)
                    if w.get('head', '').istitle())
    possible.update(conversation.SURFACES.values())
    reader.read(sorted(possible))
    return facts, social, memory, known, snapshot, reason


def text(vm):
    if vm is None:
        return ''
    ready, = (w for w in vm.wmem.values() if w.type == 'dialog.ready')
    return vm.kb['certified'][ready.get('text')]['output']


def valid_reason(vm, expected):
    if vm is None:
        return False
    proof = vm.proof.get('reasoning', {})
    if expected is None:
        return bool(text(vm)) and proof.get('status') in ('unknown', 'conflict', 'multiple')
    return text(vm) == expected and bool(proof.get('proofs'))


def valid_recall(vm, expected, record, owner, field):
    if vm is None or text(vm) != expected:
        return False
    rows = [w for w in vm.wmem.values() if w.type == 'dialog.row']
    return (len(rows) == 1 and rows[0].get('origin') == record and rows[0].get('owner') == owner
            and rows[0].get('field') == field and rows[0].get('content') + '.' == expected)


def valid_social(vm, expected, group):
    if vm is None:
        return False
    if group == 'follow':
        return text(vm) == expected and vm.proof.get('source', (None, None))[1] == expected[:-1].split()[-1]
    return any(w.type == 'dialog.ready' and w.get('group') == group for w in vm.wmem.values())
