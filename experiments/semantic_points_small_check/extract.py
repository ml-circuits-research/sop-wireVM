"""Read SODA modules, extract frames per sentence, group into turns and conversations. Writes one pickle.

  SP_DATASET=/path/to/sop-llm-dataset/dataset SP_OUT=out python3 -I extract.py scale-soda-0000,scale-soda-0001,scale-soda-0002 scale-soda-0120
"""
import os, sys, csv, gzip, glob, pickle, collections, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sopline import parse
from frames import frames
ROOT = os.environ.get('SP_DATASET', 'dataset').rstrip('/') + '/'      # the dataset/ folder of sop-llm-dataset
OUT = os.environ.get('SP_OUT', 'out').rstrip('/') + '/'
os.makedirs(OUT, exist_ok=True)
csv.field_size_limit(10**8)

def load(module, splits):
    conv = collections.OrderedDict()
    for f in sorted(glob.glob(ROOT + module + '/part-*.csv.gz')):
        with gzip.open(f, 'rt', newline='') as fh:
            for r in csv.DictReader(fh):
                if r['split'] not in splits:
                    continue
                conv.setdefault(r['item'], {}).setdefault(int(r['turn']), {'role': r['role'], 's': []})['s'].append(
                    (int(r['sentence']), r['text'], frames(parse(r['sop'])) if r['sop'] else []))
    out = []
    for item, turns in conv.items():
        ts = [turns[k] for k in sorted(turns)]
        if len(ts) < 2 or any(t['role'] not in ('speaker1', 'speaker2') for t in ts):
            continue
        out.append((item, [(t['role'], ' '.join(x[1] for x in sorted(t['s'])), [x[2] for x in sorted(t['s'], key=lambda x: x[0])]) for t in ts]))
    return out

t0 = time.time()
data = {'train': [], 'test': []}
for m in sys.argv[1].split(','):
    data['train'] += load(m, ('train',))
    print(m, len(data['train']), round(time.time() - t0), flush=True)
for m in sys.argv[2].split(','):
    data['test'] += load(m, ('train', 'test'))
    print(m, len(data['test']), round(time.time() - t0), flush=True)
pickle.dump(data, open(OUT + 'frames.pkl', 'wb'))
n = sum(len(t) for _, t in data['train'])
print('train conversations', len(data['train']), 'turns', n, 'test conversations', len(data['test']), 'turns', sum(len(t) for _, t in data['test']))
