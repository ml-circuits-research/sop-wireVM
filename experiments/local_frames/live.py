"""Re-evaluate a single step at a time from raw readings, without cached nodes."""
from multiprocessing import get_context
import json
import torch
import collect as c
from freeze import policies,SPLITS
from arena import Arena


def rollout(uid):
    arena = Arena(c.p.ds[uid],c.p.syntax,c.population=='soda')
    records = []
    for model in models:
        messages,asked,spent = [arena.messages[0]],[],[]
        moves = []
        while True:
            view = c.views[0].observe(messages,asked)
            if model is None:
                index = view.prior
            else:
                scores,_ = model.decide(view)
                index = int(scores.argmax())
            moves.append(index)
            a = view.choices[index]
            step = arena.respond(a,spent)
            if step is None:
                records.append([moves,spent,int(arena.correct(a))])
                break
            assert step not in spent
            asked.append(a)
            spent.append(step)
            messages.append(arena.messages[step])
    return records


if __name__=='__main__':
    torch.set_num_threads(1)
    models = [None,*policies()]
    report = {}
    for split in SPLITS:
        c.init(split)
        with get_context('fork').Pool(14) as pool:
            rows = pool.map(rollout,c.p.ds,chunksize=6)
        blob = json.dumps(rows,separators=(',',':')).encode()
        (c.STORAGE/(split+'-live.json')).write_bytes(blob)
        report[split] = dict(count=len(rows),sha256=c.q.sha(blob))
        print(split,report[split],flush=True)
    (c.HERE/'replay.json').write_text(json.dumps(report,indent=2)+'\n')
