"""Partition coverage failures without changing VM tools or predictor inputs."""
import json
from collections import Counter,defaultdict
from planner import source, memory, root


def classify(vm,gold):
    now=set(vm.wmem)
    possible=set()
    for name,args in vm.candidates(['tool.ctx-find']):
        fork=vm.fork()
        possible.update(fork.step(fork.call(name,**args)))
    def match(keys,store,strict):
        values=([s for _,s in store[k].strings()] for k in keys if not k.startswith('q'))
        return any(v==[gold] if strict else gold in v for v in values)
    if match(now,vm.wmem,True):
        return 'current_wire'
    if match(possible,vm.ctxt,True):
        return 'retrieved_wire'
    if match(now,vm.wmem,False) or match(possible,vm.ctxt,False):
        return 'shared_wire'
    if match(vm.ctxt,vm.ctxt,True):
        return 'unretrieved_wire'
    if match(vm.ctxt,vm.ctxt,False):
        return 'unretrieved_shared'
    return 'no_exact_literal'


if __name__=='__main__':
    counts=defaultdict(Counter)
    for name,split,past,cur,gold in source():
        if split in ('train','test'):
            label=classify(memory(past,cur),gold)
            counts[split+'/'+name][label]+=1
            counts[split][label]+=1
    print(counts['train'],counts['test'])
    (root/'coverage.json').write_text(json.dumps(counts,indent=2)+'\n')
