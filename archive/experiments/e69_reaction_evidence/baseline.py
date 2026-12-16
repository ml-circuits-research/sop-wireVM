"""Trace physical availability, raw preference and eventual choice on E66, without changing it."""
from collections import Counter
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import csv,hashlib,io,json,gzip,os
import numpy as np
from wirevm import parse
from wirevm.tools import toolvss,routing,chat,conversation,focus
from wirevm.toolvss import ToolChat
from experiments.e66_reactions.assemble_reactions import build as base
from compare import soda
from examples import joined
from data import WORK as OLD,ROOT as PRIOR

ROOT=Path(__file__).resolve().parent
WORK=Path(os.getenv('E69_WORK','../external-data/wirevm/e69'))


def held():
    data=gzip.decompress((OLD/'held.jsonl.gz').read_bytes())
    assert hashlib.sha256(data).hexdigest()==json.loads((PRIOR/'held.json').read_text())['sha256']
    return list(map(json.loads,data.splitlines()))


def start():
    global bot,classes
    bot=ToolChat(io.BytesIO(base('e63')))
    classes=dict(bot.policy['tone_families'])


def inspect(circuits):
    vm=toolvss.begin(bot.kb,joined(circuits),bot.index,bot.history,bot.entries,bot.previous,machine=chat.ChatVM)
    pol=bot.policy
    ids,key=routing.evidence(vm)
    at=pol['vocab'].searchsorted(ids).clip(max=len(pol['vocab'])-1)
    at=at[pol['vocab'][at]==ids]
    raw=pol['bias']+pol['weights'][at].sum(axis=0,dtype=np.float32)*pol['scales']
    preferred=str(pol['names'][raw.argmax()])
    parts=conversation.clauses(vm.wmem,next(iter(vm.wmem.values())))
    options=chat.available(bot.kb,sum(parts,[]),focus.boundaries(parts,bot.kb.get('rules',())),vm.event(parts[-1]))
    reply=bot.respond(dict(circuits=circuits))
    act=bot.explanation['act']
    sign=bot.explanation.get('appraisal',{}).get('sign','')
    return preferred,preferred in options,classes.get(preferred,''),sign,act,reply['text'],key


def isolated(case):
    bot.reset()
    i,uid,j,label,circuits=case
    pref,available,tone,signal,act,text,key=inspect(circuits)
    target=classes.get(label,'')
    return Counter(total=1,actual=act==label,raw=label==pref,polar=bool(target),
                   correct_polar=bool(target) and act==label,raw_polar=bool(target) and label==pref,
                   raw_available_no_sign=bool(target) and pref==label and available and not signal,
                   raw_available_opposite=bool(target) and pref==label and available and bool(signal) and signal!=target)


def run():
    start()
    counts=Counter()
    with (ROOT/'baseline.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['uid','turn','user','raw','available','predicted_tone','licensed_tone','chosen','reply'])
        for uid,n,x,_ in soda():
            if n==1:
                bot.reset()
            pref,available,tone,signal,act,text,key=inspect(x['circuits'])
            counts.update(total=1,understand=act=='understand',
                          neutral_instead=act=='understand' and bool(tone) and available and not signal,
                          no_sign=bool(tone) and available and not signal,
                          no_sign_no_state=bool(tone) and available and not signal and key<0)
            if act=='understand' and tone and available and not signal:
                w.writerow([uid,n,x['text'],pref,int(available),tone,signal,act,text])
    print(counts,flush=True)
    with ProcessPoolExecutor(9,initializer=start) as pool:
        c=Counter()
        for x in pool.map(isolated,held(),chunksize=100):
            c.update(x)
    assert c['actual']==3000 and c['correct_polar']==555
    print(c)
    (ROOT/'baseline.json').write_text(json.dumps(dict(soda=counts,held=c),indent=2)+'\n')


if __name__=='__main__':
    run()
