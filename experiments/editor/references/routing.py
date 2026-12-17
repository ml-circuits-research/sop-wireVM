"""Compare drawing intent separately from argument binding and execution on matched requests."""
import json
import os
from pathlib import Path
import re
from hashlib import sha256

ROOT=Path(os.environ['DR'])
DEST=Path(__file__).parent/'comparison'/'routing.json'


def key(row):
    return tuple(row[k] for k in ('source','session','turn','text'))


def results(edition,model):
    path=ROOT/edition/(model+'-test.json')
    payload=path.read_bytes()
    rows=[r for r in json.loads(payload) if not r['source'].startswith('talk-')]
    assert len(rows)==13213
    for r in rows:
        wanted=re.findall(r'@\w+ (tool\.[\w-]+)',r['target'])
        assert wanted and (r['proposed_tools'][:1]==wanted[:1])==r['metrics']['first_tool']
        kinds={w.split('-')[0] for w in wanted}
        assert kinds in ({'tool.draw'},{'tool.dialog'})
        r['drawing']=kinds=={'tool.draw'}
        tools=r['proposed_tools']
        r['route']=tools[0].partition('-')[0] if tools else 'none'
    return rows,sha256(payload).hexdigest()


def summary(rows):
    draw=[r for r in rows if r['drawing']]
    other=[r for r in rows if not r['drawing']]
    edits=[r for r in rows if 'board' in r['metrics']]
    assert all(r['drawing'] for r in edits)
    return dict(drawing=len(draw),first_draw=sum(r['route']=='tool.draw' for r in draw),
                first_dialog_instead=sum(r['route']=='tool.dialog' for r in draw),
                no_first_tool=sum(r['route']=='none' for r in draw),
                exact_first_draw_tool=sum(r['metrics']['first_tool'] for r in draw),
                edits=len(edits),correct_edit=sum(r['metrics']['board'] for r in edits),
                dialogue=len(other),first_draw_instead=sum(r['route']=='tool.draw' for r in other),
                changed_during_dialogue=sum(r['metrics']['unwanted'] for r in other))


def compare(before,after):
    assert all(key(a)==key(b) and a['drawing']==b['drawing'] for a,b in zip(before,after,strict=True))
    pairs=[(a,b) for a,b in zip(before,after) if a['drawing']]
    return dict(changed_drawing_target=sum(a['target']!=b['target'] for a,b in pairs),
                lost=sum(a['route']=='tool.draw'!=b['route'] for a,b in pairs),
                gained=sum(a['route']!='tool.draw'==b['route'] for a,b in pairs))


def main():
    report={}
    for model in ('toolVSS','wireVSS','toolLLM'):
        editions=['next','reference-dialogue'] if model=='toolLLM' else [
            'next','varied','dialogue','state','reference-dialogue','backgrounds']
        rows={}
        entries={}
        for edition in editions:
            rows[edition],stamp=results(edition,model)
            entries[edition]=dict(sha256=stamp,**summary(rows[edition]))
            print(model,edition,*list(entries[edition].values())[1:])
        changes={}
        for a,b in zip(editions,editions[1:]):
            changes[a+' -> '+b]=compare(rows[a],rows[b])
        if 'varied' in rows:
            assert not changes['varied -> dialogue']['changed_drawing_target']
            changes['varied -> reference-dialogue']=compare(rows['varied'],rows['reference-dialogue'])
        report[model]=dict(results=entries,paired=changes)
        print(changes)
    DEST.write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':main()
