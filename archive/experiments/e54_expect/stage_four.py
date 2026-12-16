"""Replay fixed construction dialogues. Check actual emitted graphs, including rejected attempts."""
import csv
import hashlib
import json
import subprocess
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

from build_table import ROOT
from resources import forms, table
from wirevm import corpus, parse
from wirevm.sop import REF
from wirevm.tools import expect
from wirevm.toolvss import ToolChat

TARGET = ROOT/'stage4.json'


def canonical(wires):
    ids = {w.id: i for i, w in enumerate(wires)}
    assert len(ids) == len(wires)
    return [(w.type, [(k, typ, ids[v] if typ==REF else v) for k, typ, v in w.slots]) for w in wires]


def panel(row):
    i = int(row['module'])
    assert 0 <= i < 120
    key, uid, turns = min((hashlib.sha256(f'{i}/{u}'.encode()).hexdigest(), u, ts)
                          for u, _, ts in corpus.load(f'scale-soda-{i:04}'))
    assert key == row['hash'] and uid == row['uid']
    return i, uid, [(j,t) for j,t in enumerate(turns) if t['role'] == turns[0]['role']]


def validate(bot, records):
    source = sorted({row['text'] for row in records})
    original = bot.reader.read(source)
    decoder = bot.surfaces.renderer()
    texts = [decoder.decode(g)[0] for g in original]
    # Read the decoded text again with the actual strategy, bypassing local and kept readings.
    from wirevm.reading import Readings
    reader = Readings('rvss')
    reader.known.clear()
    reread = reader.read(texts, jobs=5)
    def schema(items):
        batch = ''.join(json.dumps(['output',text,graph])+'\n' for text, graph in items)
        result = subprocess.run(['node','experiments/e9_text/validate.mjs'],input=batch,text=True,capture_output=True)
        if result.returncode not in (0,1) or not result.stdout:
            raise RuntimeError(result.stderr)
        return json.loads(result.stdout)['output']
    pairs = list(zip(texts, original, strict=True))
    checks = schema(pairs)
    verdicts = {}
    for requested,g,rendered,r in zip(source,original,texts,reread,strict=True):
        valid = not checks['invalid'] or not schema([(rendered,g)])['invalid']
        same = bool(r and g and canonical(parse(g)) == canonical(parse(r)))
        verdicts[g] = (bool(rendered.strip() and same and valid), rendered)
    return verdicts, checks


def audit(vm, verdicts):
    intended, graphs = expect.spoken(vm)
    actual = [vm.wmem[k] for k in vm.proof['output']]
    joined = [w for g in graphs for w in parse(g)]
    # Individual parts may reuse IDs, so compare separately and reject references across parts.
    offset = 0
    flags, decoded = [], []
    for g in graphs:
        expected = parse(g)
        ok, text = verdicts[g]
        emitted = actual[offset:offset+len(expected)]
        flags.append(ok and canonical(emitted) == canonical(expected))
        decoded.append(text)
        offset += len(expected)
    assert offset == len(joined) == len(actual)
    return intended, ' '.join(decoded).strip(), flags


def main():
    if TARGET.exists():
        raise FileExistsError('stage 4 has a recorded result')
    assert json.loads((ROOT/'stage3-bootstrap.json').read_text())['passed']
    with (ROOT/'stage4-panel.csv').open() as f, ProcessPoolExecutor(9) as pool:
        sample = list(pool.map(panel, csv.DictReader(f)))
    assert [i for i, _, _ in sample] == list(range(120))
    bot = ToolChat('models/toolVSS-e60.zip')
    records = forms()
    expect.install(bot, table(), records)
    verdicts, schema = validate(bot, records)
    counts = Counter()
    rows = []
    for i, uid, prompts in sample:
        bot.reset()
        for j, prompt in prompts:
            counts['turns'] += 1
            for retry in (False, True):
                vm = expect.branch(bot, prompt['circuits'], force_clarify=retry)
                intended, text, flags = audit(vm, verdicts)
                success = bool(flags and all(flags) and text)
                counts.update(attempts=1, valid_attempts=success, sentences=len(flags), valid_sentences=sum(flags))
                calls = ' '.join(w.type for w in vm.trace)
                hs = [vm.wmem[k] for k in vm.proof.get('expectations',())]
                first = hs[0] if hs else {}
                rows.append([i,uid,j,prompt['text'],int(retry),calls,first.get('tier'),first.get('relation'),
                             first.get('support'),first.get('row'),intended,text,int(success)])
                if success:
                    expect.commit(bot, vm)
                    counts.update(delivered=1, questions='?' in text, clarify='tool.clarify' in calls,
                                  social='tool.social' in calls, reacted='tool.react-expected' in calls,
                                  elicited='tool.ask-about-expected' in calls,
                                  inferred=bool(vm.proof.get('inferred_from')), empty=0)
                    break
            else:
                counts['empty'] += 1
    assert len(rows) < 1000
    assert counts['turns'] == counts['delivered']+counts['empty']
    assert counts['attempts'] == len(rows)
    passed = (not counts['empty'] and counts['valid_attempts']*100 >= 95*counts['attempts']
              and counts['valid_sentences']*100 >= 95*counts['sentences'])
    summary = dict(passed=passed, dialogues=len(sample), counts=counts, schema_distinct_forms=schema,
                   distinct_readbacks=sum(ok for ok,t in verdicts.values()), elicitation=bot.kb['elicitation'])
    with (ROOT/'stage4.csv').open('w') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['module','uid','turn','prompt','retry','calls','tier','relation','support','source','requested','decoded','valid'])
        w.writerows(rows)
    if not passed:
        misses = Counter(r[-2] for r in rows if not r[-1])
        summary['frequent_failures'] = misses.most_common(20)
    with TARGET.open('x') as f:
        f.write(json.dumps(summary,indent=2)+'\n')
    print(summary,flush=True)


if __name__ == '__main__':
    main()
