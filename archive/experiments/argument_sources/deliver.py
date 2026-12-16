"""Replay the existing result path with and without predicted routing."""
import json
import os
from pathlib import Path
from provenance_live import ARCHIVE, OUT as OBS, ROOT, sha, make, key
from wirevm.tools.argument_sources import Dialogue

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ['AUDITDATA'])


def run(split):
    model = json.loads((ROOT/'provenance.json').read_text())
    assert sha(ARCHIVE.read_bytes())==json.loads((ROOT/'provenance-live.json').read_text())['sha256']
    prior = (OBS/(split+'.json')).read_bytes()
    assert sha(prior)==model['hashes'][split]
    expected = json.loads(prior)['decisions'][str(model['seeds'][0])]['isolated']
    raw = (OUT/(split+'-moves.json')).read_bytes()
    assert sha(raw)==json.loads((HERE/'frozen.json').read_text())[split]['sha256']
    moves = {tuple(r['key']):r['move'] for r in json.loads(raw)}
    session,maps,rows = make(split,quote=True,weights=ARCHIVE,isolate=True)
    assert [list(key(r)) for r in rows]==json.loads(prior)['keys']
    deliveries = []
    for r,original in zip(rows,expected,strict=True):
        k = key(r)
        move = moves[k]
        observed = Dialogue.deliver(move,session,maps,r['obs'])
        check = observed if move==0 else Dialogue.deliver(0,session,maps,r['obs'])
        assert list(session.proposed)==original
        assert len(session.calls)==4*len(original)*check['grounded']
        if check['grounded']:
            assert session.bot.evidence==(session.source,session.proposed)
        deliveries.append([*k,int(check['grounded']),int(bool(observed and observed['grounded']))])
    blob = json.dumps(deliveries,separators=(',',':')).encode()
    (OUT/(split+'-deliver.json')).write_bytes(blob)
    return dict(sha256=sha(blob),checked=len(rows),spoken=sum(r[3] for r in deliveries))


if __name__=='__main__':
    result = {}
    for s in ('dev','test'):
        result[s] = run(s)
        print(s,result[s],flush=True)
    (HERE/'deliveries.json').write_text(json.dumps(result,indent=2)+'\n')
