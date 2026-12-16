"""Export only the original frozen test sessions. Training comes from the verified varied stream."""
from shared import *

if __name__=='__main__':
    assert VARIED and not DIALOGUE
    path=WORK.parent/'dialogue'
    path.mkdir(exist_ok=True)
    with gzip.open(path/'prior-test.csv.gz','wt',compresslevel=1) as f:
        out=csv.writer(f,lineterminator='\n')
        count=0
        for group in episodes(('test',)):
            for r in group:
                out.writerow([*(r[k] for k in HEADER),r['input'],'base'])
                count+=1
    assert count==specification()['counts']['test.turns']
    print(count)
