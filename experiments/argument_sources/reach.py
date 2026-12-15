"""Count which local gains can occur before a broken operation path."""
import json
from path import HEADER as PATH
from scorecard import HEAD, HERE, load, rows_from


def reach(split):
    path = load(HERE/'path.json')[split]
    conditional = load(HERE/'results.json')[split]
    dialogue = rows_from('operation-path-'+split,path['manifest'],PATH)
    end = {r['dialogue']:r for r in dialogue}
    turns = rows_from('argument-sources-'+split,conditional['manifest'],HEAD)
    assert len(end)==len(dialogue)
    gains = [r for r in turns if r['exact'] and not r['base_exact']]
    assert len(gains)==conditional['exact']['gained']
    def passed(g):
        return end[g['dialogue']]['joint_through']>g['turn']//2
    blocked = sum(end[g['dialogue']]['joint_replayed']==0 for g in gains)
    new = [r for r in dialogue if r['joint_failure']==0 and r['revisable_failure']!=0]
    lost = [r for r in dialogue if r['joint_failure']!=0 and r['revisable_failure']==0]
    count = sum(map(passed,gains))
    return dict(conditional=len(gains),blocked_before_or_at_first_call=blocked,
                blocked_later=len(gains)-blocked-count,survived=count,
                paths_gained=len(new),paths_lost=len(lost))


if __name__=='__main__':
    data = {s:reach(s) for s in ('dev','test')}
    print(data)
    (HERE/'reach.json').write_text(json.dumps(data,indent=2)+'\n')
