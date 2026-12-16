"""Cold start with zero system language. Advance only on the agent's own matching operations."""
from multiprocessing import get_context
from pathlib import Path
import os,json
import torch
from transition_scores import q,HERE as PARENT,rows_from,HEAD,publish
from wirevm.tools.joint_transition import transitions,TransitionScorer

HERE = Path(__file__).resolve().parent
STORE = Path(os.environ['KDATA'])
WEIGHTS = HERE.parents[1]/'models/toolVSS/transition-scores.npz'
COLUMNS = ('dialogue','user_steps','matched','stop','transaction')


def selector():
    assert q.sha(WEIGHTS.read_bytes())==q.load(PARENT/'fit.json')['scores']['sha256']
    return TransitionScorer.load(WEIGHTS)


def run(n):
    turns = q.ds[n]
    prefix = []
    correct = 0
    for t in range(0,len(turns),2):
        user = turns[t][0]
        prefix.append((user,q.syntax[user],None))
        assert all(not text and sop is None for text,sop,obs in prefix[1::2])
        options = transitions(q.policy,prefix)
        action = options.action(model.pick(options))
        obs = turns[t+1][1]
        if action!=(obs[:2] if obs else None):
            problem = 1 if not action else 2 if not obs else 3 if action[0]!=obs[0] else 4
            return n,t//2+1,correct,problem,int(bool(action) and q.methods[action[0]].transactional)
        correct += int(action is not None)
        prefix.append(('',None,(*action,obs[2]) if action else None))
    return n,len(turns)//2,correct,0,0


if __name__=='__main__':
    torch.set_num_threads(1)
    model = selector()
    for split in ('dev','test'):
        q.setup(split)
        with get_context('fork').Pool(14) as pool:
            results = pool.map(run,q.ds,chunksize=6)
        (STORE/(split+'-hidden.json')).write_text(json.dumps(results))
        print(split,len(results),sum(x[3]==0 for x in results),flush=True)
