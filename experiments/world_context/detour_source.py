"""Pick one pure training source per dialogue. Move some drawing edits into the conversation."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import csv,gzip,json
from metrics import ROOT,read,sha

folder=ROOT/'detours'
base=ROOT/'boards-v1'
module=Path('../sop-llm-dataset/dataset/assistant/editor-board-histories-v1')
cases={'ambiguity','possessive','update','correction','speaker','revisit'}
gaps=(1,2,3,10)


def prepare():
    folder.mkdir(exist_ok=False)
    manifest=read(module/'edition.json')
    edits={}
    with gzip.open(module/'edits.csv.gz','rb') as f:raw=f.read()
    assert sha256(raw).hexdigest()==manifest['uncompressed_sha256']['edits.csv.gz']
    rows=(base/'edits.jsonl').read_bytes().splitlines()
    for r in csv.DictReader(raw.decode().splitlines()):
        idx=int(r['donor'])
        assert sha256(rows[idx]).hexdigest()==r['row_sha256']
        board=edits.setdefault(int(r['board']),[])
        assert int(r['ordinal'])==len(board)
        board.append(r)
    assert len(edits)==128
    options={n:sorted(k for k,b in edits.items() if int(b[-n]['wires'])>100) for n in gaps}
    seen=set()
    totals=Counter()
    with gzip.open(ROOT/'train.jsonl.gz','rb') as f,(folder/'sources.jsonl').open('x') as out:
        for line in f:
            if b'talk-reference-' not in line or b'tool.draw-' in line:continue
            g=json.loads(line)
            source,sid=g[0]['source'],g[0]['session']
            family=source.removeprefix('talk-reference-')
            if family not in cases or (source,sid) in seen:continue
            assert all(r['split']=='train' and r['source']==source and r['session']==sid and
                       r['example']!='context' for r in g)
            seen.add((source,sid))
            # Return to an explicit name, a participant, a person or a pending choice.
            # Do not insert a drawing immediately before an object pronoun.
            point=next(i for i,r in enumerate(g) if r['calls'].split()[1]==
                       ('tool.dialog-pick' if family=='ambiguity' else 'tool.dialog-resolve'))
            assert point>=1
            choice=int(sha256(json.dumps(['detours',source,sid]).encode()).hexdigest(),16)
            gap=gaps[choice%len(gaps)]
            boards=options[gap]
            k=boards[(choice//len(gaps))%len(boards)]
            rec=dict(key=sha256(line.rstrip(b'\n')).hexdigest(),family=family,board=k,point=point,gap=gap,group=g)
            out.write(json.dumps(rec,separators=(',',':'))+'\n')
            totals[family]+=1
    assert set(totals)==cases
    (folder/'boards.json').write_text(json.dumps(edits,separators=(',',':')))
    print(totals,sha(folder/'sources.jsonl'),flush=True)

if __name__=='__main__':prepare()
