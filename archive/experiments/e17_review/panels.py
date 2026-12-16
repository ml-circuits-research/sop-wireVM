"""Materialize alternate readings of exactly the existing conversation scripts."""
import csv,json
from pathlib import Path
from wirevm import reading
root=Path(__file__).resolve().parent
panels={'short':'e13_dialogue','long':'e14_pairs','fresh':'e16_transfer'}

def inputs(panel):
    folder=root.parent/panels[panel]
    with (folder/'cases.csv').open() as f:cases=list(csv.DictReader(f))
    raw=json.loads((folder/'rvss-inputs.json').read_text())
    assert all(all(row[k]==v for k,v in c.items()) for row,c in zip(raw,cases,strict=True))
    return raw

def build():
    assert reading.reader_name()=='spacy-direct'
    for panel in panels:
        data=inputs(panel)
        sop=reading.read([r['user'] for r in data])
        print(panel,len(sop),sum(not s for s in sop),flush=True)
        assert all(sop)
        folder=root/panel
        folder.mkdir(exist_ok=True)
        rows=[{**r,'input':[s]} for r,s in zip(data,sop,strict=True)]
        (folder/'spacy-direct-inputs.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')

if __name__=='__main__':build()
