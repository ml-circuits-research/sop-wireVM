"""Reuse E17's exact masked-grading protocol on complete-reply predictions."""
import csv,json,sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e17_review'))
import blind,ab

runs={
    1:['direct/focused','direct/practice-12','direct/focused-clean-focused','direct/practice-12-clean-focused'],
    2:['direct/practice-12','direct/practice-12-clean-focused','direct/practice-12-clean-focused-x4',
       'direct/practice-12-bundle-focused','direct/practice-12-bundle-focused-x4'],
    3:['direct/focused','distance/focused','wide/focused','direct/practice-12',
       'distance/practice-12'],
    4:['direct/practice-12','distance/practice-12','wide/practice-12','distance/practice-12-clean-focused-x4']
}

def responses(wave,arm,panel):
    experiment,model=arm.split('/')
    return json.loads((root/experiment/f'{panel}-{model}.json').read_text())

def main():
    wave=int(sys.argv[2])
    mode=sys.argv[1]
    ab.private=ab.private/'whole-reply'
    ab.private.mkdir(exist_ok=True,parents=True)
    ab.arms=runs[wave]
    ab.root=root
    ab.comparisons=[(ab.arms[0],k) for k in ab.arms[1:]]
    paired={1:[(1,3)],2:[(1,2),(3,4),(2,4)],3:[(3,4)],4:[(1,3)]}
    ab.comparisons.extend((ab.arms[a],ab.arms[b]) for a,b in paired[wave])
    blind.responses=responses
    dest=root/f'wave-{wave}'
    dest.mkdir(exist_ok=True)
    if mode=='prepare':
        ab.prepare(wave)
        ids={ab.key(turns) for choices in ab.examples(wave,ab.arms).values() for turns in choices.values()}
        if not (dest/'blind.csv').exists():
            prior=[root.parent/f'e17_review/wave-{i}/blind.csv' for i in (10,22,39)]
            prior.extend(root.parent/f'e18_topics/wave-{i}/blind.csv' for i in (22,39))
            for i in range(1,wave):prior.append(root/f'wave-{i}/blind.csv')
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
    elif mode=='report':
        ab.review(wave,mode,0,36)
    else:
        ab.review(wave,mode,int(sys.argv[3]),int(sys.argv[4]),sys.argv[5].split() if mode=='rate' else [])

if __name__=='__main__':main()
