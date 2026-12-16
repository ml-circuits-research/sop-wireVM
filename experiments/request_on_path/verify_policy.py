"""Package the observation-only policy and replay from the start of every dialogue."""
import gzip
import json
from multiprocessing import get_context
import torch
from risk_replay import HERE, STORE, OUT, names, q, pack
from wirevm.tools.read_policy import ReadPolicy
from wirevm.tools.shared_names import SharedNames
from views import OUT as NAMES
from wirevm.tools.joint_transition import TransitionScorer

PACKAGE = HERE.parents[1]/'models/toolVSS/read-policy.npz'
LEXICON = PACKAGE.with_name('shared-names.csv.gz')


def package():
    weights = (STORE/'observed.npz').read_bytes()
    assert q.sha(weights)==q.load(HERE.parent/'observed_history/fit.json')['model']['sha256']
    PACKAGE.write_bytes(weights)
    raw = (NAMES/'names.csv').read_bytes()
    assert q.sha(raw)==q.load(HERE.parent/'shared_names/training.json')['sha256']
    LEXICON.write_bytes(gzip.compress(raw,mtime=0))
    assert gzip.decompress(LEXICON.read_bytes())==raw


def verify(uid):
    history = []
    series = q.ds[uid]
    checked = proposed = 0
    for i in range(0,len(series),2):
        question = series[i][0]
        history.append((question,q.syntax[question],None))
        decision = live.propose(history)
        if decision is None:
            output = None
        else:
            assert not decision.projection.contract.transactional
            output = (decision.projection.contract.name,decision.values)
            proposed+=1
        expected = frozen[uid][i//2][1][-1][0]
        assert json.loads(json.dumps(output))==expected
        checked+=1
        call = series[i+1][1]
        if output!=(call[:2] if call else None):
            break
        history.append(('',None,(*output,call[2]) if output else None))
    return checked,proposed


if __name__=='__main__':
    torch.set_num_threads(1)
    package()
    summary = dict(bytes=PACKAGE.stat().st_size,sha256=q.sha(PACKAGE.read_bytes()))
    summary['names'] = dict(bytes=LEXICON.stat().st_size,sha256=q.sha(LEXICON.read_bytes()))
    table = SharedNames.load(gzip.decompress(LEXICON.read_bytes()))
    for split in pack.SPLITS:
        names.setup(split)
        assert table.table==names.table.table
        live = ReadPolicy(q.policy,TransitionScorer.load(PACKAGE),table,names.syntax.__getitem__)
        raw = (OUT/(split+'-risk.json')).read_bytes()
        info = q.load(HERE/'risk-frozen.json')[split]
        assert q.sha(raw)==info['sha256'] and q.sha(json.dumps(list(q.ds)).encode())==info['order']
        frozen = dict(zip(q.ds,json.loads(raw),strict=True))
        with get_context('fork').Pool(14) as pool:
            values = list(pool.imap(verify,q.ds,chunksize=6))
        summary[split] = dict(dialogues=len(values),steps=sum(t[0] for t in values),proposed=sum(t[1] for t in values))
        print(split,summary[split],flush=True)
    (HERE/'policy.json').write_text(json.dumps(summary,indent=2)+'\n')
