"""Measure UI interception independently of the three candidate policies."""
from collections import Counter
import json
import subprocess
from shared import WORK, episodes, fingerprint, parse


def audit():
    rows=[(row['text'],parse(row['calls'])[0].type)
          for episode in episodes(('test',)) for row in episode]
    script="""
      import {shortcut} from './browser/editor-guide.mjs'
      import {readFileSync} from 'node:fs'
      const turns=JSON.parse(readFileSync(0,'utf8'))
      process.stdout.write(JSON.stringify(turns.map(shortcut)))
    """
    found=json.loads(subprocess.check_output(['node','--input-type=module','-e',script],
                    input=json.dumps([text for text,_ in rows]).encode()))
    counts=Counter()
    examples=[]
    for (text,op),decision in zip(rows,found,strict=True):
        if not decision:continue
        counts[decision['kind']+' / '+op]+=1
        if len(examples)<20:examples.append(dict(text=text,shortcut=decision,first=op))
    result=dict(dataset=fingerprint(),requests=len(rows),intercepted=sum(counts.values()),
                by_shortcut_and_expected_first_call=dict(counts.most_common()),examples=examples)
    print(result)
    (WORK/'shortcuts.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':audit()
