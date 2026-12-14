"""Sanity check on short test questions, using the supplied SOP inputs without re-reading."""
import json,subprocess
from wirevm import corpus
from prepare_mix import root,base,cache
def run():
    folder=cache/'probe'
    folder.mkdir(exist_ok=True)
    probes=[]
    for name in ('instruct-advice','instruct-questions'):
        for uid,split,ts in corpus.load(name):
            if split!='test' or len(ts)!=2 or not all(all(t['circuits']) for t in ts):continue
            q,r=ts
            if not q['text'].strip().endswith('?') or len(q['text'].split())>15 or len(r['text'].split())>12:continue
            probes.append(dict(turn='1',source=name,uid=uid,user=q['text'],input=q['circuits']))
    (folder/'spacy-inputs.json').write_text(json.dumps(probes))
    result=[dict(source=t['source'],uid=t['uid'],user=t['user']) for t in probes]
    for name in ['brief','qa','instruction','interleaved']:
        model=base.parent/'models'/('e18/wave-22/brief' if name=='brief' else 'e20/'+name)
        output=folder/(name+'.json')
        subprocess.run(['node',root.parent/'e16_transfer/panel.mjs',model/'browser.zip','spacy',folder,'greedy',output],check=True)
        for entry,row in zip(result,json.loads(output.read_text()),strict=True):
            entry[name]=row['text']
            if row.get('error'):entry[name+'_error']=row['error']
    (root/'probe.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':run()
