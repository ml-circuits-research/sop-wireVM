"""Run E25 generation with the unchanged SOP decoder, the same reader inputs and window."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import torch
from prior import a, base, work, root
from lexical import load
from panel import sessions
from wirevm import decode_nl
from wirevm.compose import Compose
from wirevm.converse import Chat
import generate
import quality


class TrialChat(Chat):
    def __init__(self, tag, recent=None):
        assert recent is None
        self.codec,self.net = load(tag)
        self.realize = decode_nl.load(base/'models/e29/wire12/8/decodeNL.zip')
        self.decoder = Compose(self.codec.enc,self.net,self.codec.vocab,max_wires=48)
        self.lexical = [s for s in self.codec.symbols if s[0]==a.STR]
        self.trace_scores = None
        self.reset()


def part(args):
    tag,items = args
    # The worker is private to this panel. Use the original generate.predict loop.
    generate.Chat = TrialChat
    generate.resolve = lambda t:t
    return generate.predict((tag,None,items))


def run(stage, mode, count):
    assert a.DEVICE=='cpu'
    torch.set_num_threads(1)
    pool = sessions()
    items = [s for s in pool if (s[0]=='social')==(mode=='social')]
    for name in ('fixed','learned'):
        tag = f'{name}-{stage:02d}'
        path = work/(tag+'-'+mode+'.json')
        if not path.exists():
            answers = [None]*len(items)
            with ProcessPoolExecutor(count) as p:
                for i,batch in enumerate(p.map(part, [(tag,items[i::count]) for i in range(count)])):
                    answers[i::count]=batch
            assert all((d,u)==(e,v) and len(x)==len(y) for (d,u,x),(e,v,y) in zip(items,answers,strict=True))
            path.with_suffix('.tmp').write_text(json.dumps(answers))
            path.with_suffix('.tmp').replace(path)
        print(tag,mode,len(items),flush=True)
        if mode=='social':
            continue
        outputs = {}
        for subset in ('social','other'):
            for d,u,ts in json.loads((work/(tag+'-'+subset+'.json')).read_text()):
                outputs[d,u]=ts
        ordered = [[d,u,outputs[d,u]] for d,u,_ in pool]
        assert sum(len(ts) for _,_,ts in ordered)==2148
        (work/(tag+'-free.json')).write_text(json.dumps(ordered))
        quality.work=work
        _,df,n=quality.prepare()
        grades=quality.grade(tag,pool,df,n)
        (root/(tag+'-quality.json')).write_text(json.dumps(grades,indent=2)+'\n')
        print(tag,grades['soda']['metrics'],flush=True)


if __name__=='__main__':
    run(int(sys.argv[1]),sys.argv[2],int(sys.argv[3]))
