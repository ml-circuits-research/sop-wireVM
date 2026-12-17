"""Validate the real call circuits and SOP snapshots of the browser parity panel."""
import subprocess
from shared import *
from wirevm.tools.editor_policy import OPS


def validate():
    fixtures=json.loads((WORK/('replay.json' if CIRCUITS else 'parity.json')).read_text())
    used=Counter()
    rows=[single(PUBLIC)]
    for f in fixtures:
        before=Session.load(f['beforeSOP'])
        syntax=' || '.join(f['input'])
        vm=before.begin(syntax)
        for call in parse(f['gold']):
            used[call.type]+=1
            vm.step(call)
        after=close(vm)
        if after.dump()!=f['afterSOP'] or single(vm.events)!=f['trace']:
            raise ValueError('Changed snapshot or tool result at '+f['text'])
        rows.extend([' '.join(f['beforeSOP'].splitlines()),single((*vm.state,*vm.messages,*vm.events)),
                     ' '.join(f['afterSOP'].splitlines())])
    if set(used)!=set(OPS[1:]):raise ValueError('Incomplete tool coverage')
    subprocess.run(['node',str(HERE/'validate.mjs')],input='\n'.join(rows)+'\n',text=True,check=True)
    report=dict(dataset=fingerprint(),turns=len(fixtures),tools=len(used),
                dialogue_tools=sum(k.startswith('tool.dialog-') for k in used),
                snapshots=len(fixtures)*2,by_tool=dict(sorted(used.items())))
    print({k:v for k,v in report.items() if k!='by_tool'})
    (WORK/'runtime-contracts.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':validate()
