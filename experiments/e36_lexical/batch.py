"""Coalesce concurrent requests from the unchanged Chat.predict and Chat.respond methods."""
from collections import defaultdict
import copy
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
from free import TrialChat, generate
from prior import work, a
from panel import sessions
from wirevm.sop import STR
sys.path.insert(0,str(work/'eval-packages'))
from greenlet import getcurrent, greenlet


def request(kind, *args):
    return getcurrent().parent.switch((kind,args))


class Batched:
    def __init__(self, bot):
        self.bot = bot
        self.net = bot.net
        self.matrix = bot.decoder.matrix.float()
        bot.decoder.matrix = self.matrix
        self.source = bot.net.source
        self.copy = bot.net.copy
        self.book = bot.codec.book

    def encode(self,x):
        return request('encode',x[0])

    def state(self,x):
        return self.net.state(x)

    def fields(self,x,h):
        return request('fields',x,h)

    def scores(self,y,book):
        assert book is self.book
        return request('scores',y)

    def solve(self, kind, requests):
        if kind=='encode':
            lengths=[len(x) for x, in requests]
            batch=torch.nn.utils.rnn.pad_sequence([x for x, in requests],batch_first=True)
            h=self.net.encode(batch)
            return [h[i:i+1,:n] for i,n in enumerate(lengths)]
        if kind=='fields':
            y,h=self.net.fields(torch.cat([x for x,_ in requests]),torch.cat([h for _,h in requests],1))
            return list(zip(y.split(1),h.split(1,dim=1),strict=True))
        if kind=='scores':
            values=self.net.scores(torch.stack([y for y, in requests]),self.book).cpu()
            return list(values.unbind())
        if kind=='strings':
            lengths=[len(queries) for queries, in requests]
            q=torch.as_tensor(np.stack([q for queries, in requests for q in queries]),device=a.DEVICE)
            scores,ids=(q@self.matrix.T).max(1)
            raw=list(zip(scores.tolist(),ids.tolist(),strict=True))
            parts=[]
            start=0
            for n in lengths:
                parts.append(raw[start:start+n])
                start+=n
            return parts
        raise ValueError(kind)

    def spawn(self, item):
        bot=copy.copy(self.bot)
        bot.net=self
        bot.decoder=copy.copy(bot.decoder)
        def strings(queries,count=1):
            assert count==1
            raw=request('strings',queries)
            result=[]
            for q,(score,j) in zip(queries,raw,strict=True):
                row=[(score,STR,bot.decoder.values[j])]
                row.extend((float(q@v),STR,k) for k,v in bot.decoder.extra.items())
                result.append(sorted(row,reverse=True))
            return result
        bot.decoder.strings=strings
        bot.reset()
        return greenlet(lambda: generate.predict((bot,None,[item]))[0])

    @torch.inference_mode()
    def run(self,items,parallel=48):
        generate.Chat=lambda bot,recent=None:bot
        generate.resolve=lambda tag:tag
        result=[None]*len(items)
        jobs=iter(enumerate(items))
        pending=defaultdict(list)
        def advance(job=None,value=None):
            while True:
                if job is None:
                    arg=next(jobs,None)
                    if arg is None:
                        return
                    idx,item=arg
                    fiber=self.spawn(item)
                    response=fiber.switch()
                else:
                    idx,fiber=job
                    response=fiber.switch(value)
                if not fiber.dead:
                    op,args=response
                    pending[op].append(((idx,fiber),args))
                    return
                result[idx]=response
                job=None
        for _ in range(parallel):
            advance()
        while pending:
            kind=max(pending,key=lambda k:len(pending[k]))
            group=pending.pop(kind)
            answers=self.solve(kind,[inp for _,inp in group])
            for (job,_),answer in zip(group,answers,strict=True):
                advance(job,answer)
        assert all(result)
        return result


def main(tag,mode):
    torch.set_num_threads(1)
    if a.DEVICE=='cuda':
        torch.cuda.set_per_process_memory_fraction(.045)
    start=time.monotonic()
    model=Batched(TrialChat(tag))
    print('initialized',tag,round(time.monotonic()-start,2),flush=True)
    items=[s for s in sessions() if (s[0]=='social')==(mode=='social')]
    out=model.run(items)
    path=work/f'{tag}-{mode}.json'
    dest=work/f'{tag}-{mode}-batch.json'
    dest.with_suffix('.tmp').write_text(json.dumps(out))
    dest.with_suffix('.tmp').replace(dest)
    print('generated',tag,mode,len(items),round(time.monotonic()-start,2),flush=True)
    if path.exists():
        old=json.loads(path.read_text())
        counts=defaultdict(int)
        for (d,u,ts),(d2,u2,other) in zip(out,old,strict=True):
            assert (d,u)==(d2,u2)
            for r,s in zip(ts,other,strict=True):
                counts['turns']+=1
                for key in ('text','circuits','status','trimmed','drift'):
                    counts[key]+=int(r[key]==s[key])
        print('equal',dict(counts),flush=True)


if __name__=='__main__':
    main(*sys.argv[1:])
