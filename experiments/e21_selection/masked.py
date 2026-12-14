"""Same masked review as E20. Only the quantized learned selector differs from E18."""
from pathlib import Path
import sys,json
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e20_generalize'))
import review
def responses(wave,arm,panel):
    if arm=='adapted':file=root/f'{panel}-selector.json'
    else:file=root.parent/f'e18_topics/wave-22/{panel}-brief-{arm}.json'
    return json.loads(file.read_text())
if __name__=='__main__':
    review.root=root
    review.responses=responses
    review.groups={1:['greedy','selector','adapted']}
    review.main()
