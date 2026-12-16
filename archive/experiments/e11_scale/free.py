"""Short development dialogue panel. Only user inputs are taken from earlier reader traces."""
from pathlib import Path
import argparse
import json
import time
from wirevm.converse import Chat

root=Path(__file__).parent


def probes():
    panels={'dialogue':[1,2,3,4,5,6,7,24,25,28,29,38,39],'site':[22,23,24],'transfer':[3,4,19,20]}
    for key,indices in panels.items():
        traces=json.loads((root.parent/'e10_chat'/'meaning'/(key+'.json')).read_text())['replies']
        for i in indices:
            yield key,traces[i-1]


def replay(path):
    bot=Chat(path)
    records=[]
    for key,r in probes():
        if r['turn']=='1':
            bot.reset()
        out=bot.respond(dict(role='user',circuits=r['input']))
        records.append(dict(suite=key,session=r['session'],turn=r['turn'],user=r['user'],criterion=r['criterion'],
                            reply=out['text'],input=r['input'],output=out['circuits'],realized=out['sentences'],
                            status=out['status'],wires=out['wires'],drift=out['drift']))
    return dict(wave=bot.epoch,replies=records)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--models',type=Path,required=True)
    ap.add_argument('--waves',type=int,default=12)
    args=ap.parse_args()
    for i in range(1,args.waves+1):
        path=args.models/f'chat-vsa-{i}.zip'
        report=root/f'wave-{i}'/'short.json'
        if report.exists(): continue
        deadline=time.monotonic()+1800
        while not (report.parent/'package.json').exists() or not (report.parent/'package.json').stat().st_size:
            if time.monotonic()>deadline: raise RuntimeError('missing distribution '+str(i))
            time.sleep(5)
        start=time.monotonic()
        summary=replay(path)
        assert summary['wave']==i
        report.write_text(json.dumps(summary,indent=2)+'\n')
        print(i,round(time.monotonic()-start,2),flush=True)
