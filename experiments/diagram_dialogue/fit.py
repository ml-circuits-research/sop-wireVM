"""Fit once at each committed budget. The smaller set is the exact prefix of the larger set."""
from time import monotonic
import pickle
from wirevm.tools.drawing import menu,ROOT
from wirevm.tools.drawing_policy import context
from wirevm.tools.terminal_choice import fit
from scenarios import frozen,WORK

MODEL=ROOT/'models/toolVSS/drawing.zip'
PILOT=WORK/'small.zip'


def paths(n):
    tasks,_=frozen('train')
    with (WORK/'paths.bin').open('rb') as fh:
        for task in tasks[:n]:
            uid,path,fail=pickle.load(fh)
            assert uid==task.uid
            yield task,path,fail


def samples(n):
    for task,path,fail in paths(n):
        for frame,winning in path:
            choices=menu(frame)
            keys={i for i,c in enumerate(choices) if c.key in winning}
            assert len(keys)==len(winning)
            yield context(frame,choices),keys


if __name__=='__main__':
    for n,path in [(20,PILOT),(4096,MODEL)]:
        start=monotonic()
        model=fit(samples(n))
        model.save(path,{k:(ROOT/k).read_bytes() for k in ['worlds/drawing/catalog.csv','schemas/tools/drawing.sop']})
        print(n,path.stat().st_size,round(monotonic()-start,1),'s')
