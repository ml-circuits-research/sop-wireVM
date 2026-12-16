"""Paired diagnostics. Preserve the full held-out E72 panel as-is."""
from ground_data import HERE,readings,save
from measure_ground import bots
from support_eval import primary,controls
from regress import conversations,verify_attribution,long_replay,intents
import json,csv,sys


def sink(name,header,records,report):
    report.update(save('replay-'+name,header,records))
    (HERE/(name+'.json')).write_text(json.dumps(report,indent=2)+'\n')


def main():
    dialogs = conversations() if 'chat' in sys.argv else []
    local,_,new = bots()
    agents = [local,new]
    if 'memory' in sys.argv:
        gs = readings()
        for b in agents:
            b.reader.known.update(gs)
        primary(agents,gs,sink)
        controls(agents,gs,sink)
    if dialogs:
        checks = dict(attribution=verify_attribution(agents,HERE),long=long_replay(agents,dialogs,HERE))
        checks['intents'],changed = intents(agents)
        checks['changed_intents'] = len(changed)
        with (HERE/'changed-intents.csv').open('w') as f:
            w = csv.writer(f,lineterminator='\n')
            w.writerow(['index','label','base_act','base','learned_act','learned'])
            w.writerows(changed)
        (HERE/'regression.json').write_text(json.dumps(checks,indent=2)+'\n')
        print(checks)


if __name__=='__main__':
    main()
