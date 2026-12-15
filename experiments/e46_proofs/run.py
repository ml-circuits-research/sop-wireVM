"""Bounded offline discovery. Inputs are archived readings, never the E44 calls or verdict."""
from collections import Counter
import csv
import json
import os
from pathlib import Path
import subprocess
from time import perf_counter

from experiments.e45_meaning.panel import rows
from wirevm import Refused, serialize
from wirevm.corpus import multiline
from wirevm.converse import open_chat
from wirevm.tools.answer_match import compose, meaning, same_category_answer
from wirevm.tools.ontology import Inference
from wirevm.tools.proofs import start, discover, certify, replay

ROOT = Path(__file__).parent
WORK = Path(os.getenv('E46_WORK','../external-data/wirevm/e46'))
HEADER = ['group','branch','calls','support','edges','decoded','output']
MODES = ('blind','guided','misguided')


def inputs(row):
    return [multiline(row[k+'_sop']) for k in 'abcd'], multiline(row['query'])


def require(condition, message):
    if not condition:
        raise ValueError(message)


def trial(engine, facts, q, hint, metrics):
    initial = start(engine,facts,q)
    begin = perf_counter()
    m, stats, status = discover(initial,hint)
    metrics['seconds'] += perf_counter()-begin
    metrics.update(stats)
    metrics[status] += 1
    require(m is not None, status)
    verified, evidence = certify(engine,facts,q,m.trace)
    require(verified.circuit()==m.circuit() and verified.proof==m.proof, 'non-reproducible')
    metrics['replayed'] += 1
    return verified, evidence


def controls(engine, vm, facts, q, twin, hint, metrics):
    used = vm.support(vm.answer_wire)
    for kind in ('instanceOf','link'):
        wid, = [w.id for w in used if w.type=='logic.'+kind and w.id.startswith('p')]
        missing = [sop for i,sop in enumerate(facts) if f'p{i}'!=wid]
        m,_,status = discover(start(engine,missing,q),hint)
        require(m is None and status=='unproved','shortcut after removal')
        metrics['no_answer_without_'+kind] += 1
    try:
        replay(start(engine,*inputs(twin)),vm.trace)
    except Refused:
        metrics['old_trace_refused_on_swap'] += 1
    else:
        raise ValueError('stale trace')
    return [w.id for w in used if w.id in vm.proof and 'source' in vm.proof[w.id]]


def run():
    engine = Inference()
    bot = open_chat(strategy='toolVSS')
    base = list(rows())
    require(len(base)==1000 and len({r['group'] for r in base})==500,'incomplete E44')
    WORK.mkdir(parents=True,exist_ok=True)
    modes = {k: Counter() for k in MODES}
    checks = Counter()
    trace_rows, runs, examples = [], [], []
    texts, calls, shapes = set(), set(), Counter()
    begin = perf_counter()
    for i,row in enumerate(base):
        twin = base[i^1]
        require(row['group']==twin['group'] and row['branch']!=twin['branch']
                and row['query']==twin['query'], 'unpaired world')
        facts,q = inputs(row)
        vm,evidence = trial(engine,facts,q,None,modes['blind'])
        text = compose(vm,q)
        require(text, 'cannot compose')
        surface = bot.surfaces.get(text)
        require(surface and surface['output']==text, 'decodeNL round trip failed '+text)
        # First access to the reference, after discovery, replay, composition and decoding.
        ref, wrong = (multiline(r['output']) for r in (row,twin))
        correct, other = (meaning(s,engine.words) for s in (ref,wrong))
        require(isinstance(correct,str) and isinstance(other,str) and correct!=other,'bad paired reference')
        for key,hint in [('guided',correct),('misguided',other)]:
            alternative,_ = trial(engine,facts,q,hint,modes[key])
            require(alternative.answer==vm.answer, 'hint changed witness')
            checks[key+'_same_witness'] += 1
        require(same_category_answer(ref,surface['sop'],evidence,engine),'meaning not preserved')
        require(not same_category_answer(wrong,surface['sop'],evidence,engine),'wrong label accepted')
        checks['wrong_label_rejected'] += 1
        checks['semantic_roundtrip'] += 1
        used = controls(engine,vm,facts,q,twin,correct,checks)
        edges = [edge for item in vm.proof.values() for edge in item.get('edges',[])]
        trace = serialize(vm.trace)
        calls.add(trace)
        shapes[' '.join(w.type for w in vm.trace)] += 1
        texts.add(text)
        trace_rows.append([row['group'],row['branch'],trace.replace('\n',' '),' '.join(used),
                           ' '.join(edges),text,surface['sop'].replace('\n',' ')])
        runs.append(json.dumps(serialize(vm.circuit())))
        if i<2:
            examples.append(dict(facts=[row[k] for k in 'abcd'],question=row['prompt'],
                                 run=serialize(vm.circuit()),support=used,edges=edges,
                                 decoded=text,output=surface['sop'],reference=row['decoded']))
        if (i+1)%100==0:
            print(i+1,round(perf_counter()-begin,2),flush=True)
    seconds = perf_counter()-begin
    for key,counts in modes.items():
        counts['seconds'] = round(counts['seconds'],4)
    with (WORK/'runs.jsonl').open('w') as file:
        file.write('\n'.join(runs)+'\n')
    with (WORK/'runs.jsonl').open() as file:
        result = subprocess.run(['node','experiments/e38_dialogue/verify.mjs'],stdin=file,
                                text=True,capture_output=True)
    require(result.returncode==0,result.stderr[:500])
    accepted = json.loads(result.stdout)['accepted']
    require(accepted==len(trace_rows),'schema validation incomplete')
    with (WORK/'traces.csv').open('w',newline='') as file:
        csv.writer(file,lineterminator='\n').writerows([HEADER,*trace_rows])
    report = dict(source='toolVSS/bindings-v1',groups=500,cases=len(base),max_depth=5,
                  max_trials=128,discovery=modes,controls=checks,shapes=shapes,
                  distinct_traces=len(calls),distinct_sentences=len(texts),schema_accepted=accepted,
                  loop_seconds_without_schema=round(seconds,3))
    for name,data in [('results',report),('example',examples)]:
        (ROOT/(name+'.json')).write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    run()
