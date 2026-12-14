"""Save the ordinary Syntax readings once for each selected definition and request."""
import json
from select_wiki import work
from wirevm import reading
assert reading.reader_name()=='spacy-direct'
items=json.loads((work/'candidates.json').read_text())
for offset in range(0,len(items),16000):
    texts=[s for _,_,a,_,q in items[offset:offset+16000] for s in (a,q)]
    values=reading.read(texts,jobs=6)
    assert len(texts)==len(values)
    print(offset,len(values),sum(not x for x in values),flush=True)
