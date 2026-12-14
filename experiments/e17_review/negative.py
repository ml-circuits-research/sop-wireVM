"""Fixed English SODA training prompts for online-model hard negatives, excluding all test panels."""
from bpe_data import root,prev,base,write
import sys,json,csv,random
from wirevm import corpus
sys.path.insert(0,str(prev))
from mine import panels,norm
folder=base/'rank'
def blocked():
    with (root/'holdout.csv').open() as f:return panels()|{norm(r['user']) for r in csv.DictReader(f)}
if __name__=='__main__':
    folder.mkdir(exist_ok=True,parents=True)
    deny=blocked()
    rng=random.Random(458)
    # Only the first turn is sampled, so there is no mismatched generation history.
    for i in range(8):
        name=f'scale-soda-{i:04d}'
        examples=[]
        for uid,split,ts in corpus.load(name):
            if split=='train' and len(ts)>=4 and all(all(t['circuits']) for t in ts) and norm(ts[0]['text']) not in deny:
                if 3<=len(ts[0]['text'].split())<=24:examples.append([uid,ts[0]['circuits']])
        write(folder/f'inputs-{i}.json',rng.sample(examples,512))
        print(name,flush=True)
