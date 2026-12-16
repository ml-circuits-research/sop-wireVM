"""Build matched free-chat summaries. Failed turns count and missing ratings remain visible."""
import json
from judge import root,compare,load
from plausible import read,summarize

def report(waves):
    variants=['social/fresh-greedy']
    detail=[]
    pools=[]
    for wave in waves:
        for stage in ('mixed','focused'):
            prefix=f'wave-{wave}/{stage}/fresh-'
            detail.extend(prefix+m for m in ['greedy','search','rerank','brainvss-greedy','brainvss-search'])
            if stage=='focused':
                variants.extend(prefix+m for m in ['greedy','search','rerank'])
                pools.append(prefix+'rerank')
    grades=read('fresh')
    return dict(social=summarize('fresh',variants,grades,False),
                available=summarize('fresh',pools,grades,True),
                diagnostics=compare([root/(file+'.json') for file in dict.fromkeys(variants+detail)],load()))

if __name__=='__main__':
    import sys
    print(json.dumps(report([int(w) for w in sys.argv[1:]]),indent=2))
