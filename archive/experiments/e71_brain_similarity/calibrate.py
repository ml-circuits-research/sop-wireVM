"""The only fitted scalar, exclusively from construction questions and statements."""
import hashlib
import json
import numpy as np
from inputs import construction, TRAIN, ROOT, WORK
from stars71 import Bank
from wirevm.tools.brain_similarity import cutoff

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    bank = Bank('train')
    statements,questions = construction()
    assert set(bank.ids)==set(statements)|set(questions)
    scores, truth = [],[]
    for text,(owner,field) in questions.items():
        for other,(who,key) in statements.items():
            if who==owner:
                truth.append(field==key)
                scores.append([int(field==key)]+[bank.cosine(arm,text,other) for arm in 'BCDE'])
    gate = cutoff(scores,truth)
    report = dict(cutoff=gate,questions=len(questions),claims=len(statements),
                  pairs=len(truth),positive=sum(truth),e38_sha256=TRAIN,
                  protocol_sha256=sha(ROOT/'protocol.md'),corpus_sha256=sha(ROOT/'corpus.json'),
                  assets={name:sha(WORK/'dist'/name) for name in ['vocab.json','vec128.f16.npy']})
    hits = np.array(scores)>=gate
    for i,arm in enumerate('ABCDE'):
        report[arm] = dict(tp=int(hits[truth,i].sum()),fp=int(hits[~np.array(truth),i].sum()))
    path = ROOT/'calibration.json'
    if path.exists():
        assert report==json.loads(path.read_text())
    else:
        path.write_text(json.dumps(report,indent=2)+'\n')
    print(report)


if __name__=='__main__':
    main()
