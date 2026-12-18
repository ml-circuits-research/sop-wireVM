"""Review finished sessions while new ones are generated. Bind the review to the final edition."""
import argparse
import json
from pathlib import Path
import subprocess
from archive import string
from curate import Edition,require,verdicts

HERE=Path(__file__).resolve().parent


def views(row, steps):
    public={k:row[k] for k in ('session','text','public_context')}
    public['turn']=int(row['turn'])
    result={k:row[k] for k in ('session','program','response','error','after')}
    result['turn']=int(row['turn'])
    result['attempts']=[{k:string(s[k]) for k in ('status','action','error','result')} for s in steps]
    return public,result


def packet(root,start,end,folder,unfinished=False):
    require(not folder.exists(),'Never overwrite a review')
    replay=subprocess.run(['node',str(HERE/'packets.mjs'),str(root),str(start),str(end),*(['--unfinished'] if unfinished else [])],
                          capture_output=True,text=True)
    require(not replay.returncode,replay.stderr)
    pairs=[]
    for line in replay.stdout.splitlines():
        data=json.loads(line)
        for r in data['turns']:
            pairs.append(views(r,[s for s in data['steps'] if s['turn']==r['turn']]))
    folder.mkdir(parents=True)
    for i,name in enumerate(('requests','effects')):
        with (folder/(name+'.jsonl')).open('x') as out:
            for pair in pairs:
                print(json.dumps(pair[i],ensure_ascii=False),file=out)
    print(start,end,len(pairs),'requests')


def verify(source,packets,with_votes):
    actual={}
    for _,session in Edition(source).sessions():
        for item in session['turns']:
            row=item['row']
            key=row['session'],int(row['turn'])
            require(key not in actual,'Duplicate turn')
            actual[key]=views(row,item['attempts'])
    expected=set()
    for d in packets:
        inputs,outputs=[map(json.loads,(d/k).read_text().splitlines())
                        for k in ('requests.jsonl','effects.jsonl')]
        allowed=set()
        for x,y in zip(inputs,outputs,strict=True):
            key=x['session'],x['turn']
            require(key not in expected and actual.get(key)==(x,y),'Overlapping or changed review '+str(key))
            expected.add(key)
            if not y['error']:
                allowed.add(key)
        if with_votes:
            reviews,_=verdicts([d/'verdicts.csv'],['codex-review'],False)
            require(set(reviews)==allowed and all(set(x)=={'codex-review'} for x in reviews.values()),
                    'Review must cover precisely the committed turns in its own packet')
    require(expected==actual.keys(),'Incomplete review partition')
    print(len(expected),'matching source turns')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_subparsers(required=True)
    a=mode.add_parser('prepare')
    a.add_argument('root',type=Path)
    a.add_argument('start',type=int)
    a.add_argument('end',type=int)
    a.add_argument('folder',type=Path)
    a.add_argument('--unfinished',action='store_true')
    a.set_defaults(fn=packet)
    a=mode.add_parser('verify')
    a.add_argument('source',type=Path)
    a.add_argument('packets',nargs='+',type=Path)
    a.add_argument('--with-votes',action='store_true')
    a.set_defaults(fn=verify)
    args=vars(p.parse_args())
    args.pop('fn')(**args)
