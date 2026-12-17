"""Audit existing uncompressed predictions. No model invocation or new labels."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re


def main():
    if os.environ.get('WIREVM_EDITOR_WORLD') == '1':
        from shared import SPEC, WORK
        here,work=SPEC.parent,WORK
    else:
        here=Path(__file__).resolve().parent
        work=Path(os.environ['DR'])/'reference-dialogue'
    meta=json.loads((work/'toolLLM-test-report.json').read_text())
    assert meta['manifest']==sha256((here/'dataset.json').read_bytes()).hexdigest()
    rows=json.loads((work/'toolLLM-test.json').read_text())
    assert len(rows)==meta['counts']['success'][1]
    errors=Counter(x['error'] for x in rows if x['error'])
    assert sum(errors.values())==meta['counts']['refusal'][0]
    group=[x for x in rows if x['source']=='talk-reference-ambiguity']
    def role(call):
        match=re.search(r'\brole=\$literal\.([^\s]+)',call)
        return match.group(1) if match else '(missing)'
    first=[x for x in group if int(x['turn'])<2]
    sessions={x['session'] for x in group}
    assert len(first)==2*len(sessions)
    by_role={}
    for name in sorted({role(x['target']) for x in first}):
        subset=[x for x in first if role(x['target'])==name]
        assert {x['session'] for x in subset}==sessions
        by_role[name]=dict(mentions=len(subset),written=sum(x['metrics']['write_correct'] for x in subset),
                           generated=Counter(role(x['program']) for x in subset),
                           refused=sum(bool(x['error']) for x in subset))
    choices=[x for x in group if 'ambiguous_resolved' in x['metrics']]
    assert len(choices)==len(sessions)
    result=dict(dataset=meta['manifest'],requests=len(rows),refusals=errors,
                ambiguity_sessions=len(sessions),introductions=by_role,
                clarification=sum(x['metrics']['ambiguous_resolved'] for x in choices),
                asserted=sum(x['metrics']['assertion_on_unresolved'] for x in choices),
                example=[{k:x[k] for k in ('text','program','target','error','reply')} for x in group
                         if x['session']==first[0]['session']])
    (here/'comparison/toolLLM-role-audit.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    print(len(rows),sum(errors.values()),by_role)


if __name__=='__main__':main()
