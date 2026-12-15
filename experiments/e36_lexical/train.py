"""Matched wireVSS continuation from the shipped E29 wire12-8 archive."""
from collections import Counter
import hashlib
import json
import random
import sys
import time
import torch
from torch.utils.data import IterableDataset, DataLoader, get_worker_info

from lexical import BASE, Codec, Lexical
from prior import original, work, base, root, a
from wirevm import archive, corpus
from wirevm.stream import convert, batches
sys.path.insert(0, str(root.parent/'e29_facts'))
from memory import objective

SEED = 3601
ARMS = ('fixed', 'learned')
SIZE = 16


class Stream(IterableDataset):
    def __init__(self, modules, codec):
        self.modules, self.vocab = modules, codec.vocab
        self.schema = codec.schema_source

    def __iter__(self):
        worker = get_worker_info().id
        name = self.modules[worker]
        codec = Codec(self.schema, self.vocab, build_book=False)
        rng = random.Random(SEED+int(name[-4:]))
        counts = Counter()
        buffer = []
        for _, split, ts in corpus.load(name):
            if split != 'train' or not all(all(t['circuits']) for t in ts):
                continue
            turns = convert(ts)
            if not any(t['role']=='assistant' for t in turns):
                continue
            counts.update(items=1, wires=sum(s.count('\n')+1 for t in turns for s in t['circuits']))
            buffer.extend(codec.chunks(turns))
            if len(buffer)>=192:
                yield from batches(buffer, rng, SIZE)
                buffer.clear()
        if buffer:
            yield from batches(buffer, rng, SIZE)
        yield name, dict(counts)


def inputs(batch, arm):
    if arm == 'fixed':
        return (batch[0][...,:BASE].contiguous(), *batch[1:])
    return batch


def init():
    torch.manual_seed(SEED)
    codec, fixed = original()
    from wirevm import reading
    schema = reading.declared_schema()
    lex = Codec(schema, codec.vocab, build_book=False)
    lex.schema_source = schema
    assert codec.symbols == lex.symbols and list(codec.vocab)==sorted(codec.vocab)
    learned = Lexical(len(codec.vocab)).to(a.DEVICE)
    diff = learned.load_state_dict(fixed.state_dict(), strict=False)
    assert set(diff.missing_keys)=={'shared','residual'} and not diff.unexpected_keys
    fixed.drop.p = .05
    nets = dict(fixed=fixed.train(),learned=learned.train())
    opts = {}
    for name, net in nets.items():
        params = [p for k,p in net.named_parameters() if k not in ('shared','residual')]
        groups = [dict(params=params, lr=.00012)]
        if name=='learned':
            groups.extend([dict(params=[net.shared], lr=.00012),dict(params=[net.residual], lr=.002)])
        opts[name] = torch.optim.AdamW(groups, betas=(.9,.98), weight_decay=.04, fused=True)
    return codec,lex,nets,opts


def update(nets, opts, codec, batch, step):
    result = {}
    for arm,net in nets.items():
        opt = opts[arm]
        torch.cuda.manual_seed(SEED+step)
        opt.zero_grad(set_to_none=True)
        with torch.autocast('cuda',dtype=torch.bfloat16):
            book = codec.book if arm=='fixed' else net.book(codec.book)
            loss = objective(net,inputs(batch,arm),book,limit=2048)
        loss.backward()
        if step==1 and arm=='learned':
            assert net.residual.grad.norm()>0
            assert abs(float(loss.detach())-result['fixed'])<1e-5
        torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
        opt.step()
        result[arm] = loss.item()
        del loss,book
    return result


def save(nets, codec, stage, step):
    for arm,net in nets.items():
        path = work/f'{arm}-{stage:02d}'
        path.mkdir(exist_ok=True)
        archive.pack(path/'assistant.zip',net,int8=True,
                     architecture='wire-lexical-v1' if arm=='learned' else 'assistant-v1',
                     width=384,layers=12,steps=step,epoch=1,pure=True,meaning=False,
                     vocab=codec.vocab,schema=codec.schema_source)


def main():
    assert a.DEVICE == 'cuda'
    torch.set_num_threads(1)
    torch.cuda.set_per_process_memory_fraction(.095)
    codec, lex, nets, opts = init()
    counts = {k:sum(p.numel() for p in n.parameters()) for k,n in nets.items()}
    previous = json.loads((base/'e28/paired/progress.json').read_text())
    expected = {k:v for r in previous for k,v in r['sources'].items() if k.startswith('scale-soda-')}
    assert len(expected)==145 and sum(v['items'] for v in expected.values())==1041763
    order = sorted(expected)
    random.Random(SEED).shuffle(order)
    plan = [order[i:i+3] for i in range(0,len(order),3)]
    digest = hashlib.sha256((base/'models/e29/wire12/8/chat.zip').read_bytes()).hexdigest()
    settings = dict(seed=SEED,size=SIZE,plan=plan,digest=digest,parameters=counts)
    print('parameters',counts,'stages',len(plan),flush=True)
    state = work/'resume.pt'
    report = []
    if state.exists():
        ck = torch.load(state,map_location='cpu',weights_only=True)
        assert ck['settings']==settings
        report = ck['report']
        for arm in ARMS:
            nets[arm].load_state_dict(ck['nets'][arm])
            opts[arm].load_state_dict(ck['opts'][arm])
        del ck
    step = sum(row['steps'] for row in report)
    for stage,names in enumerate(plan,1):
        if stage<=len(report):
            continue
        t = time.monotonic()
        counts, totals, sources = Counter(), Counter(), {}
        labels = hashlib.sha256()
        data = DataLoader(Stream(names,lex),batch_size=None,num_workers=len(names),
                          multiprocessing_context='spawn',prefetch_factor=1)
        for batch in data:
            if isinstance(batch[0],str):
                name, info = batch
                assert info==expected[name], (name,info,expected[name])
                sources[name] = info
                continue
            step+=1
            actions = batch[3]
            labels.update(actions.numpy().tobytes())
            labels.update(batch[4].numpy().tobytes())
            counts.update(steps=1,windows=len(batch[0]),actions=int((actions>=0).sum()),
                          unknown=int((actions==codec.ids[a.UNKNOWN]).sum()),
                          targets=int(((actions[:,0]!=codec.ids[a.TURN]) & (actions[:,0]!=codec.ids[a.SENT])).sum()))
            result = update(nets,opts,codec,tuple(x.cuda() for x in batch),step)
            totals.update(result)
            if counts['steps'] in (1,20) or step%200==0:
                print(stage,step,counts['steps'],round(time.monotonic()-t,2),result,
                      'peak MB',round(torch.cuda.max_memory_allocated()/1e6),flush=True)
        assert set(sources)==set(names)
        row = dict(stage=stage,sources=sources,**counts,labels=labels.hexdigest(),
                   seconds=round(time.monotonic()-t,2),loss={k:v/counts['steps'] for k,v in totals.items()})
        report.append(row)
        torch.save(dict(report=report,settings=settings,nets={k:n.state_dict() for k,n in nets.items()},
                        opts={k:o.state_dict() for k,o in opts.items()}),state.with_suffix('.tmp'))
        state.with_suffix('.tmp').replace(state)
        (work/'progress.tmp').write_text(json.dumps(dict(settings=settings,stages=report),indent=2)+'\n')
        (work/'progress.tmp').replace(work/'progress.json')
        print(row,flush=True)
        if stage in (12,24,len(plan)):
            save(nets,lex,stage,step)
    for stage in (12,24,len(plan)):
        if stage==len(plan) and not all((work/f'{arm}-{stage:02d}/assistant.zip').exists() for arm in ARMS):
            save(nets,lex,stage,step)


if __name__=='__main__':
    main()
