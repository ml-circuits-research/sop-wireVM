"""Replay every row from the on-disk CSV in a fresh chat VM and validate the full SOP run."""
import csv
import json
import subprocess
from collections import Counter
from wirevm import parse,serialize
from wirevm.corpus import multiline
from wirevm.tools import conversation as c, toolvss
from wirevm.converse import open_chat
from emotions import WORK,ROOT


def check():
    bot=open_chat(strategy='toolVSS')
    counts=Counter()
    with (WORK/'runs.jsonl').open('w') as out:
        for name in ('reason','social'):
            with (WORK/(name+'.csv')).open() as file:
                for r in csv.DictReader(file):
                    sop=multiline(r['input'])
                    vm=toolvss.begin(bot.kb,sop,0,machine=c.ConversationVM)
                    for call in parse(multiline(r['calls'])):
                        if (call.type,dict(call.refs())) not in vm.candidates(c.NAMES):
                            raise ValueError('unavailable action')
                        vm.step(call)
                    if not vm.halted or serialize([vm.wmem[i] for i in vm.proof['output']])!=multiline(r['output']):
                        raise ValueError('replay mismatch')
                    ready,=[w for w in vm.wmem.values() if w.type=='dialog.ready']
                    if bot.surfaces[ready.get('text')]['output']!=r['decoded']:
                        raise ValueError('render mismatch')
                    if name=='reason':
                        reason=vm.proof['reasoning']
                        counts[reason['status']]+=1
                        if reason['status'] in ('supported','refuted') and not reason.get('proofs'):
                            raise ValueError('missing proof')
                    print(json.dumps(serialize(vm.circuit())),file=out)
                    counts[name]+=1
    with (WORK/'runs.jsonl').open() as f:
        raw=subprocess.check_output(['node','experiments/e38_dialogue/verify.mjs'],stdin=f,text=True)
    counts['schema_accepted']=json.loads(raw)['accepted']
    if counts['schema_accepted']!=counts['reason']+counts['social']:
        raise ValueError('missing schema validation')
    (ROOT/'replay.json').write_text(json.dumps(counts,indent=2)+'\n')
    print(counts)


if __name__=='__main__':
    check()
