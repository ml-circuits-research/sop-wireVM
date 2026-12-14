"""Use the E17 masked, conversation-level development review for E20."""
import csv,json,sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e17_review'))
import ab,blind,topic

groups={1:['brief','soda-4','soda-32'],2:['brief','soda-124','dialogue','instruction'],3:['brief','qa','rehearsal','interleaved']}

def responses(wave,arm,panel):
    path=root.parent/f'e18_topics/wave-22/{panel}-brief-greedy.json' if arm=='brief' else root/arm/f'{panel}-greedy.json'
    return json.loads(path.read_text())

def main():
    wave=int(sys.argv[2])
    mode=sys.argv[1]
    ab.private=ab.private/('generalize' if root.name=='e20_generalize' else root.name)
    ab.private.mkdir(exist_ok=True,parents=True)
    ab.arms=topic.arms=groups[wave]
    ab.root=topic.root=root
    ab.comparisons=[(ab.arms[0],k) for k in ab.arms[1:]]+[tuple(ab.arms[-2:])]
    blind.responses=responses
    dest=root/f'wave-{wave}'
    dest.mkdir(exist_ok=True)
    if mode=='prepare':
        ab.prepare(wave)
        ids={ab.key(turns) for choices in ab.examples(wave,ab.arms).values() for turns in choices.values()}
        if not (dest/'blind.csv').exists():
            prior=[root.parent/'e18_topics/wave-22/blind.csv']
            prior.extend(root/f'wave-{i}/blind.csv' for i in range(1,wave))
            grades={}
            for path in prior:
                with path.open() as f:
                    for row in csv.DictReader(f):
                        if row['key'] in ids:grades[row['key']]=row['label']
            with (dest/'blind.csv').open('w') as f:
                writer=csv.writer(f,lineterminator='\n')
                writer.writerow(['key','label'])
                writer.writerows(sorted(grades.items()))
            print(len(grades),'inherited of',len(ids))
    elif mode.startswith('topic-'):
        prior=[root.parent/'e18_topics/wave-22/topic.csv']+[root/f'wave-{i}/topic.csv' for i in range(1,wave)]
        topic.run(wave,mode[6:],*(int(v) for v in sys.argv[3:5]),*sys.argv[5:],inherited=prior)
    elif mode=='report':ab.review(wave,mode,0,36)
    else:ab.review(wave,mode,int(sys.argv[3]),int(sys.argv[4]),sys.argv[5].split() if mode=='rate' else [])
if __name__=='__main__':main()
