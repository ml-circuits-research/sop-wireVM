"""Summarize paired decisions and replay the original reviewer probes."""
import csv,json
from collections import Counter
from wirevm.toolvss import ToolChat
from wirevm.corpus import multiline
from wirevm.converse import read_turns
from assemble_reactions import WORK,ROOT


def summarize():
    decisions=json.loads((ROOT/'selection.json').read_text())
    replay=json.loads((ROOT/'replay.json').read_text())
    summary={}
    for parent in ['e63','e65']:
        s=decisions[parent]
        counts=Counter()
        for p in sorted(ROOT.glob('changed-*.csv')):
            with p.open() as f:
                for row in csv.DictReader(f):
                    if row['parent']==parent:
                        counts['gained' if row['after']==row['reference'] else
                               'lost' if row['before']==row['reference'] else 'neither']+=1
        assert counts['gained']-counts['lost']==s['after']-s['before']
        assert sum(counts.values())==s['changes']
        r=replay[parent]
        name='toolVSS-e66-'+parent
        comments=json.loads((ROOT/parent/(name+'.json')).read_text())['comments']
        memory=json.loads((ROOT.parent/'e55_session'/(name+'.json')).read_text())
        scripts=r['scripts']
        gain=(s['polar_after']-s['polar_before'])/s['polar']
        checks=dict(sign_family=gain>=.03,overall=s['after']>=s['before'],
                    opposite=comments['opposite']<=42,repetitions=r['soda']['after']['repeat']<=r['soda']['before']['repeat'],
                    requests=all(scripts['after'][k]>=scripts['before'][k] for k in ('noadvice','noquestion')),
                    contrast=all(scripts['after'][k]>=scripts['before'][k] for k in ('positive','negative')),
                    persona=scripts['after']['persona']>=scripts['before']['persona'],
                    catalog=r['catalog']['counts']['all_three']>=99,memory=sum(row['both'] for row in memory.values())==500)
        summary[parent]=dict(paired=counts,sign_family_gain=gain,checks=checks,eligible=parent=='e63' and all(checks.values()))
    (ROOT/'checks.json').write_text(json.dumps(summary,indent=2)+'\n')


def probes():
    bot=ToolChat(WORK/'toolVSS-e66-e63.zip')
    with (ROOT/'review-probes.csv').open('w') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow(['set','input','action','answer'])
        with (ROOT.parent/'e53_chat/current-probes.csv').open() as f:
            for row in csv.DictReader(f):
                bot.reset()
                reply=bot.respond(dict(circuits=[multiline(row['sop'])]))
                w.writerow(['original',row['prompt'],bot.explanation['act'],reply['text']])
        for t in ["I was excited at first, but now I'm miserable.","She loves cardboard tunnels.",
                  "I miss my old friends.","I feel a little better.","Her flight got cancelled.",
                  "I'm learning the piano.","I got a new car.","It's my birthday.","I lost my job."]:
            bot.reset()
            reply=bot.respond(read_turns([t],reader=bot.reader)[0])
            w.writerow(['exploratory',t,bot.explanation['act'],reply['text']])


if __name__=='__main__':
    summarize()
    probes()
