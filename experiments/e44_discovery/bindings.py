"""Execute a deduction before looking at the target. Keep paired examples or neither."""
from collections import Counter
import csv
import hashlib
import os
import json
from pathlib import Path
import random
from time import perf_counter

from wirevm import VM, serialize
from wirevm.converse import open_chat
from wirevm.tools.dialogue import turn
from wirevm.tools.engine import register_engine
from wirevm.tools.ontology import Inference
from experiments.e43_inference.run import panel, reference, SOURCE
from descriptions import WORK, ROOT

# Ordinary animal terms, selected without specifying the answer class.
TERMS = """anaconda ant antelope armadillo bloodhound bumblebee cicada cockroach deer falcon
filly honeybee jackdaw moth ocelot owl parakeet pigeon porcupine rhino rooster seagull
spaniel swan tadpole terrier toad walrus""".split()
TARGETS = ['mammal','reptile','vertebrate']
PEOPLE = 'Alice Oscar Sam Lucy Emma Diana Eric John Ella Nina Marcus Lily Zoe Tony'.split()
PETS = 'Pip Max Rex Toby Milo Bella Coco Luna Nala Buddy Rocky Spot'.split()


def groups(source, count):
    labels, domains, above = reference(source)
    ids = {v:k for k,v in labels.items()}
    held = {x for x,y,n in panel(source)}
    assert not held.intersection(TERMS)
    truth = {t:{labels[i] for i in above(ids[t]) if i in labels} for t in TERMS}
    rng = random.Random(4344)
    used = set()
    while len(used)<count:
        kind = TARGETS[len(used)%len(TARGETS)]
        x = rng.choice([t for t in TERMS if kind in truth[t]])
        y = rng.choice([t for t in TERMS if kind not in truth[t]])
        verb = rng.choice(['owns','admires','helps'])
        a,b = rng.sample(PEOPLE,2)
        first,second = rng.sample(PETS,2)
        prompt = f'Who {verb} a {kind}?'
        def pair(pet, noun):
            article = 'an' if noun[0] in 'aeiou' else 'a'
            return f'{pet} is {article} {noun}.'
        order = rng.sample(range(4),4)
        twins = []
        for p,q,target in [(x,y,a),(y,x,b)]:
            items = [f'{a} {verb} {first}.', f'{b} {verb} {second}.',pair(first,p),pair(second,q)]
            twins.append(([items[i] for i in order]+[prompt],target))
        uid = hashlib.sha256(repr(twins[0][0]).encode()).hexdigest()[:20]
        if uid not in used:
            used.add(uid)
            yield uid, twins


def execute(circuits):
    """No target, expected category or entity supplied to the VM."""
    vm = VM()
    for i,sop in enumerate(circuits):
        if not sop:
            return 'unread',None
        vm.load(turn(sop,i,'user'))
    options = [args for name,args in vm.candidates(['tool.deduce'])
               if args['about'] in vm.wmem[f'u{len(circuits)-1}'].all('member')]
    if not options:
        return 'no_nominal',None
    args = options[-1]
    made = vm.step(vm.call('tool.deduce', **args))
    if len(made)!=1:
        return 'no_verdict',None
    key = made[0]
    result = vm.wmem[key]
    if result.get('status')!='supported':
        return result.get('status'),None
    if len(result.all('binding'))!=1:
        return 'non_unique',None
    vm.step(vm.call('tool.halt', answer=key))
    assert vm.halted and vm.answer_wire==key and vm.proof[key]['proofs']
    proof = json.dumps(vm.proof[key], sort_keys=True).encode()
    return 'candidate',(result.get('binding'), serialize(vm.trace), str(result), hashlib.sha256(proof).hexdigest())


def prepare():
    start = perf_counter()
    bot,reason = open_chat(strategy='toolVSS'),Inference()
    register_engine('tool.deduce', reason)
    source = Path(os.environ.get('WORDNET31_ZIP',SOURCE))
    work = list(groups(source,500))
    texts = sorted({t for _,twins in work for facts,_ in twins for t in facts})
    init = perf_counter()
    reads = dict(zip(texts, bot.reader.read(texts,jobs=6,chunk=64)))
    t0 = perf_counter()
    items = [(uid,index,execute([reads[t] for t in facts])) for uid,twins in work
             for index,(facts,_) in enumerate(twins)]
    t1 = perf_counter()
    statuses = Counter()
    rows, rejected = [], []
    for i,(uid,twins) in enumerate(work):
        batch = []
        for k,(facts,gold) in enumerate(twins):
            group, branch, (status, proposal) = items[2*i+k]
            assert (uid,k)==(group,branch)
            if proposal:
                name,calls,verdict,digest = proposal
                surface = bot.surfaces.get(name+'.')
                if name != gold:
                    status='wrong_binding'
                elif not surface or surface['output']!=gold+'.':
                    status='rendering'
                else:
                    batch.append([uid,k,*facts,*[reads[t] for t in facts],calls,verdict,digest,
                                  surface['output'],surface['sop']])
                    status='verified'
            statuses[status]+=1
            if status!='verified':
                rejected.append((uid,k,status,*facts))
        if len(batch)==2:
            rows.extend(batch)
    t2 = perf_counter()
    report = dict(groups=len(work),attempts=len(items),status=statuses,accepted=len(rows),
                  distinct_prompts=len({x[6] for x in rows}),distinct_terms=len(TERMS),
                  setup_s=round(init-start,4),read_s=round(t0-init,4),deduction_s=round(t1-t0,4),
                  check_s=round(t2-t1,4),engine_queries=reason.engine.calls,reader=bot.reader.cache_key)
    WORK.mkdir(parents=True,exist_ok=True)
    with (WORK/'binding-review.csv').open('w') as f:
        csv.writer(f).writerows([['group','branch','reason','a','b','c','d','prompt'],*rejected])
    return report, [[str(x).replace('\n',' ') for x in row] for row in rows]


HEADER = ['group','branch','a','b','c','d','prompt','a_sop','b_sop','c_sop','d_sop','query',
          'calls','verdict','proof_sha256','decoded','output']
if __name__=='__main__':
    report,rows=prepare()
    print(report)
    with (WORK/'bindings.csv').open('w') as f:
        csv.writer(f).writerows([HEADER,*rows])
    (ROOT/'bindings.json').write_text(json.dumps(report, indent=2)+'\n')
