import json
from pathlib import Path
import sys
from wirevm import corpus
root=Path(__file__).parent
sys.path.insert(0,str(root.parent/'e11_scale'))
from data_check import verify

report=verify('social-practice')
prompts={r['user'].lower().strip(' .!?') for r in json.loads((root/'volume-17316'/'social.json').read_text())['replies']}
report['matched_user_texts']=sorted({t['text'].lower().strip(' .!?') for _,split,ts in corpus.load('social-practice')
                                     if split=='train' for t in ts if t['role']=='user'}&prompts)
print(json.dumps(report,indent=2))
