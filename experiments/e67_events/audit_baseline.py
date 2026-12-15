"""Expose all direct event and missing-referent questions on the existing fixed SODA replay."""
from collections import Counter
import csv,io,json
from triples import ROOT
from compare import soda,score,panel
from assemble_reactions import build
from wirevm.toolvss import ToolChat


def collect():
    bot=ToolChat(io.BytesIO(build('e63')))
    result={}
    out=[]
    for tag,fn in [('soda',soda),('script',panel)]:
        inputs=list(fn())
        counts,rows=score(bot,inputs)
        questions=Counter(act for _,_,reply,act in rows if '?' in reply)
        result[tag]=dict(turns=counts['turns'],questions=counts['question'],by_action=questions)
        for (uid,j,x,_),(k,n,t,a) in zip(inputs,rows,strict=True):
            assert (uid,j)==(k,n)
            if a.startswith('event-') or a=='reveal':
                out.append([tag,uid,j,a,x if isinstance(x,str) else x['text'],t])
    (ROOT/'baseline.json').write_text(json.dumps(result,indent=2)+'\n')
    with (ROOT/'baseline.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['set','session','turn','action','prompt','reply'])
        w.writerows(out)


if __name__=='__main__':
    collect()
