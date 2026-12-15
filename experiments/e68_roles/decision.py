"""Recount the frozen checks using the published evidence, without a reader or local cache."""
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
E67=ROOT.parent/'e67_events'


def read(path):
    return json.loads(path.read_text())


def compare(directory,tag):
    replay=read(directory/'paired.json')
    control=replay['soda']['e66']
    soda=replay['soda'][tag]
    with (directory/'soda-changes.csv').open() as f:
        changed=list(csv.DictReader(f))
    assert soda['changed']==sum(r['e66']!=r[tag] for r in changed)
    assert soda['evidence_changed']==sum(r['act'+tag[1:]]=='event-evidence' and r['e66']!=r[tag] for r in changed)
    panel=read(directory/f'toolVSS-{tag}-panel.json')
    scripts=replay['scripts'][tag]
    assert panel['totals']['question']==scripts['question']
    memory=read(ROOT.parent/f'e55_session/toolVSS-{tag}.json')
    checks=dict(replay=soda['evidence_changed']>=10, empty=soda['empty']==scripts['empty']==0,
                repeat=soda['repeat']<=control['repeat'], questions=.2<=scripts['question']/scripts['turns']<=.5,
                restrictions=scripts['noadvice']+scripts['noquestion']==21,
                contrast=scripts['positive']+scripts['negative']>=5,persona=scripts['persona']>=8,
                catalog=replay['catalog']['counts']['all_three']>=99,
                memory=len(memory)==5 and all(r['both']==100 for r in memory.values()))
    data=read(directory/'transfer.json')
    after=data['chosen']['unseen']
    before=read(E67/'transfer.json')['chosen']['unseen']
    stats=data['paired']
    for key in ('all','unseen'):
        v=stats[key]
        assert v['old_selected']==v['retained_same']+v['selected_different']+v['removed']
        assert data['chosen'][key]['literal']==v['matching_both']+v['gained_match']
        assert read(E67/'transfer.json')['chosen'][key]['literal']==v['matching_both']+v['lost_match']
    with (directory/'probes.csv').open() as f:
        probe={r['input']:r for r in csv.DictReader(f)}
    seen=stats['all']
    checks.update(same_question=2*seen['retained_same']>=seen['old_selected'],
                  unseen_rate=after['literal']*before['count']>before['literal']*after['count'],
                  absolute_matches=10*after['literal']>=7*before['literal'],
                  observed_marker=all(not probe[q]['structure'] for q in
                      ['I am looking at the moon.','I am looking forward to a trip.']),
                  observed_quantity=not probe['I read two books.']['structure']
                      and ' it' not in probe['I bought two tickets.'][tag].lower().split('?')[0],
                  observed_topic=not probe['I had a strange dream about a ship.']['structure'])
    return dict(checks=checks,retained=seen['retained_same']/seen['old_selected'],
                unseen_literal_rate=after['literal']/after['count'],
                absolute_ratio=after['literal']/before['literal'],passed=all(checks.values()))


if __name__=='__main__':
    result={tag:compare(folder,tag) for tag,folder in [('e68',ROOT),('e68b',ROOT/'pooled')]}
    (ROOT/'checks.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)
