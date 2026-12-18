"""Build a development-only stress panel without changing the model selection rule."""
import json, os
from pathlib import Path
from recipes import episodes,reserved

def collect():
    root=Path(os.environ['WORKDIR'])
    donors=[]
    with (root/'dev.jsonl').open('w') as file:
        for group in episodes(('dev',)):
            if any(map(reserved,group)):continue
            row=group[0]
            assert all(r['split']=='dev' for r in group)
            file.write(json.dumps(group)+'\n')
            if not row['source'].startswith('talk-') or row['example']=='context':continue
            if [k for k in row['calls'].split() if k.startswith('tool.')]==['tool.dialog-relate','tool.dialog-field','tool.dialog-write']:
                donors.append(row)
    print(len(donors),len({r['text'] for r in donors}),len({tuple(r['calls'].split()[2:4]) for r in donors}))

if __name__=='__main__':collect()
