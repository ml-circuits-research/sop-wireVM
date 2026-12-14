"""The same story associations with the original browser predictor and earlier pure pretraining."""
import json
from pathlib import Path
import sys
from tokenizers import Tokenizer
from compare import data,pairs,predict,metric,root
from wirevm import assistant,distribution

models=Path(sys.argv[1])
tok=Tokenizer.from_file(str(models/'e15/tokenizer.json'))
dev=[(uid,t) for uid,s,t in data('stories-spacy-v1') if s=='test']
out={}
tests=None
for name,source in [('wave1',models/'vsa-scale-1'),('wave9',models/'vsa-scale-9'),
                    ('pure10',models/'control/vsa-scale-10'),('social',Path('models/chat-social-17316.zip')),
                    ('paired',models/'e14/pairs-100/matched-10')]:
    with distribution.directory(source) as folder:
        codec,net,_=assistant.load(folder)
    if tests is None:
        tests=pairs(dev,codec,tok)
        symbols=codec.symbols
    assert symbols==codec.symbols
    stats=predict(net,codec,[row[:3] for row in tests])
    result=metric([(float(stats[k][0]),int(stats[k][1])) for k,_,_,_ in tests])
    print(name,result,flush=True)
    out[name]=result
(root/'transfer.json').write_text(json.dumps(out,indent=2)+'\n')
