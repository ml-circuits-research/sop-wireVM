"""A reproducible read-only table. Earlier calls and future replies never teach phrase links."""
from collections import Counter
import csv
import io
import json
import os
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from binder import side
from prefixes import source,read,sha
from wirevm.tools.entry_lexicon import ObservedNames,LANGUAGE,independent
from wirevm.tools.discourse import contracts

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ['GDATA'])
MODEL = HERE.parents[1]/'models/toolVSS/entry-names.zip'
PLAN = sha((HERE/'protocol.md').read_bytes())


def load(path):
    return json.loads(path.read_bytes())


def learn():
    schema,series = source('train')
    syntax,info = read(series)
    assert info==load(HERE.parent/'first_operation/train.json')['readings'], info
    observed = ObservedNames()
    groups = []
    methods = {c.name:c for c in contracts(schema)}
    for name,turns in series:
        i = next(j for j,z in enumerate(turns) if z[1])
        method,args,_ = turns[i][1]
        groups.append(observed.observe(side(name),[(t,syntax[t]) for t,_ in turns[:i:2]],methods[method],args))
    links = observed.retained()
    rows = [r+[stable] for r,stable in zip(links,independent(links,groups,observed),strict=True)]
    with ZipFile(MODEL,'w') as pkg:
        for i in range(0,len(rows),999):
            buf = io.StringIO(newline='')
            w = csv.writer(buf,lineterminator='\n')
            w.writerow(('role','phrase','value','support_left','support_right','total_left','total_right','stable'))
            w.writerows(rows[i:i+999])
            assert buf.getvalue().count('\n')<=1000
            pkg.writestr(ZipInfo(f'words-{i//999:03}.csv'),buf.getvalue(),compress_type=ZIP_DEFLATED)
    record = dict(protocol=PLAN,reader=info,dialogues=len(series),origin=observed.reference().isoformat(),
                  stable=sum(r[-1] for r in rows),reference_votes=observed.origin,associations=len(rows),roles=Counter(r[0] for r in rows),
                  language=sha(LANGUAGE.read_bytes()),sha256=sha(MODEL.read_bytes()),bytes=MODEL.stat().st_size)
    (HERE/'table.json').write_text(json.dumps(record,indent=2,sort_keys=True)+'\n')
    print(record['associations'],record['origin'],record['bytes'],record['roles'])


if __name__=='__main__':
    learn()
