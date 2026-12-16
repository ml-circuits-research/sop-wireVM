"""Export validation inputs outside the shipped application from the evaluation archive."""
from wording_archive import items
from wording_test import test,DEST
import json
from collections import defaultdict

if __name__=='__main__':
    source={r['text']:r['sop'].replace('\\n','\n') for r in items('test-syntax')}
    dialogues=defaultdict(list)
    for r in items('runs'):
        if r['policy']!='expanded':
            continue
        rows=dialogues[r['uid']]
        if r['user']:
            rows.append(dict(sop=source[r['user']],text=r['user'],actions=[]))
        rows[-1]['actions'].append(r['action'])
    payload=[dict(uid=t.uid,nodes=t.nodes,messages=dialogues[t.uid]) for t in test()]
    (DEST/'parity.json').write_text(json.dumps(payload))
