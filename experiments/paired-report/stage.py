"""Write a review patch and apply it only to an isolated copy outside the repository."""
from pathlib import Path
from difflib import unified_diff
from hashlib import sha256
import json,os

base=Path(__file__).resolve().parents[2]
out=Path(os.environ['R']).resolve()/'paired-report'
assert not out.is_relative_to(base)
path='experiments/schema_tools/frames.mjs'
request='experiments/compare/inference.mjs'
old=(base/path).read_text()
at="    if(type.startsWith('tool.identity-')){"
assert old.count(at)==1
new=old.replace(at,"""    if(type==='tool.dialog-report-pair'&&lib.reportPair){
      const graph=vm.circuit
      terminal={graph,writes:[],results:[lib.reportPair(graph,mem,call,published)]}
    }else if(type.startsWith('tool.identity-')){""")
patch=''.join(unified_diff(old.splitlines(True),new.splitlines(True),'a/'+path,'b/'+path))
for name,body in [(path,new),(request,(base/request).read_text()),('dispatch.patch',patch)]:
    target=out/name
    target.parent.mkdir(exist_ok=True,parents=True)
    assert not target.is_symlink() and target.resolve().is_relative_to(out)
    target.write_text(body)
link=out/'browser'
if not link.exists():link.symlink_to(base/'browser',target_is_directory=True)
assert link.is_symlink() and link.resolve()==base/'browser'
print(json.dumps(dict(source=sha256(old.encode()).hexdigest(),copy=sha256(new.encode()).hexdigest())))
