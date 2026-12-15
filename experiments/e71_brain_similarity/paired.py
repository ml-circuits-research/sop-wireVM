"""Shared trace format, frozen gate and cluster resampling for E71."""
import json
import hashlib

from inputs import ROOT
from intervals import compare
from experiments.e37_planning.export import publish

ARMS = 'ABCDE'
CAL = json.loads((ROOT/'calibration.json').read_text())
assert hashlib.sha256((ROOT/'protocol.md').read_bytes()).hexdigest()==CAL['protocol_sha256']
THRESHOLD = CAL['cutoff']


def measure(rows, seed):
    """Each row contains cluster ID, then the five binary outcomes in arm order."""
    data = list(rows)
    assert all(len(r)==6 for r in data)
    return {arm:compare(((r[0],r[1],r[i]) for r in data),seed) for i,arm in enumerate(ARMS,1) if i>1}


def store(name, summary, header, records, **metadata):
    domain = 'toolVSS/brain-'+name+'-v1'
    digest = publish(domain,header,records)
    result = dict(domain=domain,manifest_sha256=digest,rows=len(records),metrics=summary,**metadata)
    (ROOT/(name+'.json')).write_text(json.dumps(result,indent=2)+'\n')
    for metric,stats in summary.items():
        print(metric,stats['B']['examples'],stats['B']['original']['count'],
              *(stats[k]['vector']['count'] for k in ARMS[1:]),flush=True)
