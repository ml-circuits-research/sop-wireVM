"""Is the same last message interpreted differently when the prior exchange changes?"""
import sys,json,csv
from collections import Counter
from blind import root,write,randomizer
def context():return json.loads((root/'context/rvss-inputs.json').read_text())
def bpe(wave):
    import bpe_chat
    bpe_chat.panels=['context']
    bpe_chat.inputs=lambda _:context()
    bpe_chat.run(wave)
def evaluate(wave,cmd,block=''):
    folder=root/f'wave-{wave}'
    data=context()
    tones=root/'context/tone.csv'
    if tones.exists():
        with tones.open() as f:labels={r['text']:r['tone'] for r in csv.DictReader(f)}
    else:labels={}
    groups={}
    pool=set()
    for mode in ['greedy','selector','bpe']:
        rows=json.loads((folder/f'context-{mode}.json').read_text())
        assert len(rows)==len(data)==80
        groups[mode]={}
        for i in range(0,len(rows),5):
            a,b,n=(data[i+j] for j in (1,3,4))
            assert a['user']==b['user']==n['user'] and a['input']==b['input']==n['input']
            assert all(rows[i+j]['historyTurns']==int(j<4) for j in (1,3,4))
            texts=[rows[i+j]['text'] for j in (1,3,4)]
            groups[mode][n['session'].removesuffix('-empty')]=texts
            pool.update(texts)
    need=sorted(pool-labels.keys())
    randomizer(f'tone-{wave}').shuffle(need)
    if cmd=='show':
        for i,s in enumerate(need,1):print(i,s)
    elif cmd=='rate':
        for v,c in zip(need,block.replace('.',''),strict=True):
            labels[v]={'p':'positive','n':'negative','o':'other'}[c]
        with tones.open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['text','tone'])
            w.writerows(sorted(labels.items()))
    elif cmd=='report':
        report={}
        for mode,cases in groups.items():
            freq=Counter()
            for case,(a,b,n) in cases.items():
                x,y,z=[labels[q] for q in (a,b,n)]
                freq['pairs']+=1
                freq['changed_text']+=int(a!=b)
                freq['changed_tone']+=int(x!=y)
                freq['both_expected']+=int(x=='positive' and y=='negative')
                freq['both_reversed']+=int(x=='negative' and y=='positive')
                freq['expected_sides']+=int(x=='positive')+int(y=='negative')
                freq['empty_expected_sides']+=int(z!='other')
                freq['changed_vs_empty']+=int(a!=n)+int(b!=n)
            report[mode]=freq
            print(mode,dict(freq))
        write(folder/'context.json',report)
if __name__=='__main__':
    cmd,wave=sys.argv[1],int(sys.argv[2])
    if cmd=='bpe':bpe(wave)
    else:evaluate(wave,cmd,*sys.argv[3:])
