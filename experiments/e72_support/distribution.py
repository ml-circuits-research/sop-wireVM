"""Store only the evidence extension in Git. Check the reconstructed standalone zip."""
import io, json, zipfile, sys
import numpy as np
from fit_support import digest,pack,ROOT,WORK

delta = ROOT/'source.npz'
out = WORK/'toolVSS-e72.zip'
report = json.loads((ROOT/'fit.json').read_text())['archive']
if '--extract' in sys.argv:
    assert digest(out.read_bytes())==report['sha256']
    with zipfile.ZipFile(out) as archive, np.load(io.BytesIO(archive.read('acts.npz')),allow_pickle=False) as weights:
        np.savez_compressed(delta,**{k:weights[k] for k in weights if k.startswith('source_')})
with np.load(delta,allow_pickle=False) as params:
    parent,model = pack(dict(params))
assert digest(parent)==report['parent_sha256'] and digest(model)==report['sha256']
WORK.mkdir(parents=True,exist_ok=True)
out.write_bytes(model)
print(delta.stat().st_size,len(model),digest(model))
