"""Replay a published native policy by domain with its own state, only on development."""
from hashlib import sha256
import json
from pathlib import Path
from subprocess import Popen, PIPE
import sys
from domains import category
from evaluate import DEST, HERE, tests

name = sys.argv[1]
base = DEST/'continued/verification/compare'
live = Path('../nlu-demo/docs/model-comparison')
manifest = json.loads((live/'manifest.json').read_text())
policy = next(i for i in manifest['items'] if i['name']==name)
assert policy['arm'] in ('typed','plain') and 'variant' not in policy
digest = sha256((live/'build'/(name+'.zip')).read_bytes()).hexdigest()
prior = json.loads((Path(__file__).parent/'results'/(name+'-development.json')).read_text())
assert prior['weights'] == digest == manifest['files'][name+'.zip']
archive = json.loads((base/'preview/manifest.json').read_text())
for file in (name+'.zip','runtime.zip','kernels.wasm'):
    assert manifest['files'][file] == archive['files'][file]
assert policy in archive['items']
scores = {k:[0,0] for k in ('draw','dialog','supplement','all')}
with Popen(['node',str(HERE/'test-runner.mjs'),str(base),name,'null'],stdin=PIPE,stdout=PIPE) as runner:
    for panel,groups in tests('typed','dev'):
        assert not panel
        runner.stdin.write(json.dumps(dict(panel=panel,groups=groups)).encode()+b'\n')
        runner.stdin.flush()
        for group,outcomes in zip(groups,json.loads(runner.stdout.readline()),strict=True):
            for r,(ok,*_) in zip(group,outcomes,strict=True):
                if r.get('example')=='context':
                    continue
                assert r['split']=='dev'
                part = 'supplement' if r.get('module') else category(r)[0]
                for key in (part,'all'):
                    scores[key][0] += int(ok)
                    scores[key][1] += 1
    runner.stdin.close()
    assert runner.wait()==0
assert scores['all'] == [prior['scores']['all'][k] for k in ('success','total')]
print(json.dumps(dict(name=name,sha256=digest,split='dev',scores=scores),indent=2))
