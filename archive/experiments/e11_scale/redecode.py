"""Counterfactual decodeNL on identical predicted circuits, including the same prior generated context."""
import argparse
from collections import Counter
import json
from pathlib import Path
from wirevm import decode_nl

root=Path(__file__).parent


def compare(path,net):
    data=json.loads(path.read_text())
    diffs=[]
    n=0
    for i,row in enumerate(data['replies'],1):
        parts=[]
        for sop in row['output']:
            text,literals=net.decode(sop)
            if Counter(literals)!=Counter(t for t,_ in decode_nl.features(sop)):
                raise ValueError('literal lost or added')
            parts.append(text)
            n+=1
        text=' '.join(parts)
        if row['reply']!=text:
            diffs.append(dict(index=i,user=row['user'],original=row['reply'],scaled=text))
    return dict(sentences=n,replies=len(data['replies']),changed=len(diffs),examples=diffs)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('models',type=Path)
    args=ap.parse_args()
    net=decode_nl.load(args.models/'decoder-scale/decodeNL.zip')
    report={}
    for pattern in ('wave-*','matched-*','pure-*'):
        for folder in sorted(root.glob(pattern)):
            for panel in ('short','opening','dialogue','site','follow','transfer'):
                path=folder/(panel+'.json')
                if path.exists() and path.stat().st_size:
                    report[folder.name+'/'+panel]=compare(path,net)
    (root/'redecode.json').write_text(json.dumps(report,indent=2)+'\n')
