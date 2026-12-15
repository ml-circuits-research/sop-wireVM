"""Validate the actual persisted candidate calls. Targets never enter the execution VM."""
import csv
import json
import hashlib
import subprocess
from collections import defaultdict, Counter
from pathlib import Path
from time import perf_counter

from wirevm import VM, parse, serialize
from wirevm.converse import open_chat
from wirevm.corpus import multiline
from wirevm.tools.dialogue import turn
from wirevm.tools.ontology import Inference
from wirevm.tools.engine import register_engine
from bindings import HEADER
from descriptions import WORK, ROOT


def replay(rows):
    bot, reason = open_chat(strategy='toolVSS'), Inference()
    register_engine('tool.deduce', reason)
    pairs, stats = defaultdict(list), Counter()
    started = perf_counter()
    traces = []
    for row in rows:
        vm = VM()
        readings = [multiline(row[key]) for key in ('a_sop','b_sop','c_sop','d_sop','query')]
        for i, sop in enumerate(readings):
            vm.load(turn(sop, i, 'user'))
        for op in parse(multiline(row['calls'])):
            vm.step(op)
        assert vm.halted and str(vm.wmem[vm.answer_wire]) == row['verdict']
        result = vm.proof[vm.answer_wire]
        assert hashlib.sha256(json.dumps(result, sort_keys=True).encode()).hexdigest()==row['proof_sha256']
        assert result['status']=='supported' and len(result['bindings'])==1
        name = result['bindings'][0]
        surface = bot.surfaces.get(name+'.')
        assert surface and surface['output']==row['decoded'] and surface['sop']==multiline(row['output'])
        assert bot.reader.read([surface['output']])[0]==surface['sop']
        traces.append(json.dumps(serialize(vm.circuit()))+'\n')
        stats['replayed']+=1
        control = reason.ask(readings[:-1],readings[-1],use_edges=False)
        stats['without_edges_'+control['status']]+=1
        pairs[row['group']].append(row)
    for twins in pairs.values():
        assert len(twins)==2
        a,b = twins
        assert a['prompt']==b['prompt'] and a['decoded']!=b['decoded']
        assert sum(a[k]!=b[k] for k in 'abcd')==2
        stats['changed_pairs']+=1
    elapsed = perf_counter()-started
    checked = subprocess.run(['node','experiments/e38_dialogue/verify.mjs'],
                             input=''.join(traces), capture_output=True,text=True,check=True)
    stats['schema_checked'] = json.loads(checked.stdout)['accepted']
    assert stats['schema_checked']==stats['replayed']
    return dict(counts=stats,seconds_before_native_check=round(elapsed,4))


if __name__=='__main__':
    with (WORK/'bindings.csv').open() as f:
        records=csv.DictReader(f)
        assert records.fieldnames==HEADER
        report=replay(records)
    print(report)
    (ROOT/'replay.json').write_text(json.dumps(report,indent=2)+'\n')
