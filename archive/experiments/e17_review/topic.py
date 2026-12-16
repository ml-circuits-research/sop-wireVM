"""Secondary review. Reuse masked judgments for contextual failures, grade topicality separately."""
from ab import arms,key,previous,short
from blind import examples,root,randomizer,write
from collections import defaultdict,Counter
import csv,sys
# Situations, events, interests and feelings. Exclude chat management and social rituals.
topics=dict(visit='1',tough='12',win='123',lost='123',music='12',meet='3',friend='12',hike='123',cat='123',
            learning='123',happy='123',anxious='123',talk='3',studio='1234',bike='1245',club='123',park='23',
            bakery='12345',library='23',word='2',visitor='12',orchard='123',nerves='23',yard='1234',trip='123',
            craft='123',quiet='124',move='123',race='234')
# Changes of fortune or plan within one subject, defined by the user messages.
updates=dict(lost='2',hike='3',learning='3',studio='4',bike='4',club='3',bakery='24',
             orchard='23',yard='3',trip='3',craft='3',move='3',race='3')
def run(wave,cmd,start=0,stop=200,marks='',*,inherited=()):
    dest=root/f'wave-{wave}'
    file=dest/'topic.csv'
    def read(path):
        with path.open() as f:return {r['key']:r['label'] for r in csv.DictReader(f)}
    main=read(dest/'blind.csv')
    codes=read(file) if file.exists() else {}
    prior_codes={}
    for prior in inherited:prior_codes.update(read(prior))
    for i in (10,22,39):
        if i<wave or (i==wave and short):
            old=previous/f'wave-{i}/topic.csv'
            if old.exists():prior_codes.update(read(old))
    if wave==39:
        prior_codes.update(read(previous.parent/'e18_topics/wave-22/topic.csv'))
    data=examples(wave,arms)
    rng=randomizer(('brief-topic-' if short else 'topic-')+str(wave))
    labels={'d':'detail','s':'situation','g':'generic'}
    tasks=[]
    counts=defaultdict(lambda:defaultdict(Counter))
    for (_,s,t),options in data.items():
        if t not in topics.get(s,''):continue
        hist=next(iter(options.values()))
        prompts=[u for u,r in hist]
        rows={}
        for arm,history in options.items():
            assert [u for u,r in history]==prompts
            text=history[-1][1]
            uid=key([prompts,text])
            if main[key(history)]=='odd':label='odd'
            else:
                if uid in prior_codes:codes[uid]=prior_codes[uid]
                else:rows[uid]=text
                label=codes.get(uid)
            if cmd=='report':
                assert label
                for group,eligible in [('topic',True),('followup',int(t)>1),('update',t in updates.get(s,''))]:
                    if eligible:counts[arm][group][label]+=1
        variants=sorted(rows.items())
        rng.shuffle(variants)
        if variants:tasks.append((prompts,variants))
    rng.shuffle(tasks)
    if cmd=='show':
        print(len(tasks))
        for i,(prompts,answers) in enumerate(tasks[start:stop],start+1):
            print(i,' / '.join(prompts))
            print(' | '.join(v for k,v in answers))
    elif cmd=='rate':
        for (_,answers),block in zip(tasks[start:stop],marks.split(),strict=True):
            for (uid,v),code in zip(answers,block,strict=True):
                assert uid not in codes
                codes[uid]=labels[code]
        with file.open('w') as f:
            writer=csv.writer(f,lineterminator='\n')
            writer.writerow(['key','label'])
            writer.writerows(sorted(codes.items()))
    elif cmd=='report':
        for arm,groups in counts.items():
            for group,c in groups.items():
                c['total']=sum(c.values())
                c['linked']=c['detail']+c['situation']
            print(arm,dict(groups['topic']),dict(groups['update']))
        write(dest/'topic.json',counts)
if __name__=='__main__':
    run(int(sys.argv[2]),sys.argv[1],*map(int,sys.argv[3:5]),*sys.argv[5:])
