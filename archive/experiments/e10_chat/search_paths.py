"""Experimental searchVSS. Try three representations of this turn with the same autoregressive model."""
import argparse
import json
from pathlib import Path
from statistics import fmean

from probe import run
from wirevm.converse import Chat


class Search(Chat):
    def respond(self, user):
        prior = self.points[:], self.sources[:]
        branches = []
        default = self.codec.blend
        try:
            for ratio in (default,0.,1.):
                self.points,self.sources = prior[0][:],prior[1][:]
                self.trace_scores=[]
                self.codec.blend=ratio
                out=super().respond(user)
                score=fmean(self.trace_scores) if self.trace_scores else -1.e6
                branches.append((out,score,self.points,self.sources,ratio))
            winner=max(branches,key=lambda path:(path[0]['status']=='complete',path[1]))
            self.points,self.sources=winner[2:4]
            self.trace.append(dict(winner=winner[4],paths=[dict(text=o['text'],score=s,blend=r)
                                                          for o,s,_,_,r in branches]))
            return winner[0]
        finally:
            self.codec.blend=default
            self.trace_scores=None


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--models',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args()
    bot=Search(args.models)
    args.out.mkdir(exist_ok=True,parents=True)
    for suite in ('follow','sessions','site','transfer'):
        bot.trace=[]
        result=run(bot,Path(__file__).with_name(suite+'.csv'))
        result.update(branches=bot.trace,bundle=args.models.name)
        name='dialogue' if suite=='sessions' else suite
        (args.out/(name+'.json')).write_text(json.dumps(result,indent=2)+'\n')
