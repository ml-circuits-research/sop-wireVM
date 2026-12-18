"""Replay the original multipart setup actions as train targets. Keep the source immutable."""
import csv
import gzip
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from supplements import freeze, groups, home, require, sha

source=Path('../sop-llm-dataset/dataset/assistant/editor-multipart-v1')
directory=home/'steps'


def prefixes(counts,manifests):
    edition=json.loads((source/'edition.json').read_bytes())
    require(sha(source/'manifest.csv')==edition['manifest_sha256'],'Changed multipart archive')
    manifests['multipart']=sha(source/'edition.json')
    seen=set()
    buffer=StringIO()
    index=csv.writer(buffer,lineterminator='\n')
    index.writerow(('slot','session','turn','before_sha256','after_sha256'))
    for group in groups(source,edition,'train'):
        rows=[]
        for row in group[:-1]:
            require(row['example']=='context' and row['split']=='train' and
                    row['session']==group[-1]['session'],'Invalid setup')
            key=row['session'],row['turn']
            require(key not in seen and int(row['turn'])==len(rows),'Duplicate or missing step')
            require(not rows or row['before_sha256']==rows[-1]['after_sha256'],'Discontinuous session')
            require(row['expected'].strip(),'Unusable program')
            index.writerow((len(seen),*key,row['before_sha256'],row['after_sha256']))
            seen.add(key)
            rows.append({**row,'example':'target'})
            counts['setup']+=1
        require(rows and rows[-1]['after_sha256']==group[-1]['before_sha256'],'Wrong final context')
        yield rows
    require(len(seen)==1068,'Partial coverage')
    raw=buffer.getvalue().encode()
    manifests['selection']=sha256(raw).hexdigest()
    (directory/'prefix-targets.csv.gz').write_bytes(gzip.compress(raw,mtime=0))


if __name__=='__main__':
    freeze(prefixes,directory)
