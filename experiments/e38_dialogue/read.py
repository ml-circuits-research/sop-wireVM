from spec import inputs,base
from wirevm import reading
import time,json
start=time.monotonic()
reader=reading.Readings('rvss')
texts=sorted(set(inputs()))
sops=reader.read(texts,jobs=6,chunk=100)
print(len(texts),reader.fresh,sum(bool(s) for s in sops),time.monotonic()-start)
(base/'read.json').write_text(json.dumps(dict(zip(texts,sops))))
