"""Run the actual three training encoders over the same simulated turns, without fitting or storing inputs."""
from multiprocessing import get_context
import time
from shared import *
from wire_data import encode_rows, ARITY
from gemma_data import example


def check(group):
    counts=Counter()
    errors=[]
    peak=Counter()
    def rows():
        for episode in group:
            it=prepared(episode)
            while True:
                try:s,row=next(it)
                except StopIteration:break
                except ValueError as err:
                    errors.append(str(err))
                    break
                dev,prefix,tokens=example(s,row)
                peak['language_input']=max(peak['language_input'],prefix)
                peak['language_program']=max(peak['language_program'],len(tokens)-prefix)
                if not 0<prefix<len(tokens)-1:raise ValueError('invalid token boundaries')
                counts['dev' if dev else 'train']+=1
                counts['legacy_size_only']+=int(row.get('legacy_size_only',False))
                counts['toolLLM_target_tokens']+=len(tokens)-prefix
                yield row
    _,_,labels,lengths=encode_rows(rows())
    if counts['train']+counts['dev']!=len(lengths):raise ValueError('inconsistent row counts')
    counts['vss_decisions']=len(labels)//(3+ARITY)
    counts['sessions']=len(group)
    peak['positions']=max((n for n,_ in lengths),default=0)
    return counts,errors,peak


def main():
    counts=Counter()
    peak=Counter()
    start=time.monotonic()
    with get_context('fork').Pool(int(os.getenv('WIREVM_SIM_WORKERS','8'))) as pool:
        errors=[]
        for i,(part,failed,high) in enumerate(pool.imap(check,batches_of_sessions(episodes()))):
            if failed and not errors:print('first failures',failed[:3],flush=True)
            peak|=high
            errors.extend(failed)
            counts.update(part)
            if i%150==0:print(dict(counts),time.monotonic()-start,flush=True)
    if errors:
        print('failed sessions',len(errors),'examples',errors[:8])
        raise ValueError('Inspect failures before fitting')
    for k in ('train','dev'):
        if counts[k]!=specification()['counts'][k+'.turns']:raise ValueError('inconsistent split size')
    result=dict(dataset=fingerprint(),counts=dict(counts),maxima=dict(peak),seconds=time.monotonic()-start)
    print(result)
    (WORK/'runtime-inputs.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':main()
