"""Review all additional options anonymously on the same searchVSS histories."""
from topic import topics,updates
from ab import key
from blind import examples,root,randomizer,responses,write
from panels import inputs,panels
from collections import Counter
import csv,sys

def run(wave,cmd,start=0,end=200,marks=''):
    dest=root/f'wave-{wave}'
    file=dest/'alternatives.csv'
    def read(path):
        with path.open() as f:return {r['key']:r['label'] for r in csv.DictReader(f)}
    grades=read(file) if file.exists() else {}
    original=read(dest/'topic.csv')
    main=read(dest/'blind.csv')
    data=examples(wave,['selector'])
    rng=randomizer('options-'+str(wave))
    tasks=[]
    all_rows=[]
    for panel in panels:
        for info,r in zip(inputs(panel),responses(wave,'selector',panel),strict=True):
            s,t=info['session'],info['turn']
            if t not in topics.get(s,''):continue
            history=data[(panel,s,t)]['selector']
            prompts=[u for u,a in history]
            options=r.get('search',{}).get('options',[])
            prior=[v for u,v in history[:-1]]
            picked=r.get('search',{}).get('selected')
            labels=[]
            task={}
            for j,o in enumerate(options):
                uid=key([history[:-1],prompts[-1],o['text']])
                if j==picked:
                    assert r['text']==o['text']
                    label='odd' if main[key(history)]=='odd' else original[key([prompts,r['text']])]
                else:
                    task[uid]=o['text']
                    label=grades.get(uid)
                labels.append(label)
            if task:
                answers=sorted(task.items())
                rng.shuffle(answers)
                tasks.append((history[:-1],prompts[-1],answers))
            all_rows.append((t in updates.get(s,''),labels,picked))
    rng.shuffle(tasks)
    if cmd=='show':
        print(len(tasks))
        for i,(history,p,answers) in enumerate(tasks[start:end],start+1):
            print(i,' '.join(u+' ~ '+a+' /' for u,a in history),p)
            print(' | '.join(v for k,v in answers))
    if cmd=='rate':
        for (_,p,answers),block in zip(tasks[start:end],marks.split(),strict=True):
            for (uid,v),code in zip(answers,block,strict=True):
                assert uid not in grades
                grades[uid]={'d':'detail','s':'situation','g':'generic','x':'odd'}[code]
        with file.open('w') as f:
            writer=csv.writer(f,lineterminator='\n')
            writer.writerow(['key','label'])
            writer.writerows(sorted(grades.items()))
    if cmd=='report':
        report={}
        for name,probe in [('topic',all_rows),('update',[r for r in all_rows if r[0]])]:
            result=Counter()
            for _,labels,i in probe:
                assert None not in labels
                result['prompts']+=1
                result['options']+=len(labels)
                for k,accepted in [('linked',{'detail','situation'}),('detail',{'detail'})]:
                    result[k+'_available']+=any(c in accepted for c in labels)
                    result[k+'_selected']+=int(i is not None and labels[i] in accepted)
            report[name]=result
        write(dest/'alternatives.json',report)
        print(report)
if __name__=='__main__':run(int(sys.argv[2]),sys.argv[1],*map(int,sys.argv[3:5]),*sys.argv[5:])
