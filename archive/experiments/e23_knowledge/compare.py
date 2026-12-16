"""Tabulate the same requests read with either formalizer, plus structural and transfer diagnostics."""
from score import signature,root,work
import csv,json
def compare():
    data=json.loads((root/'results.json').read_text())
    panel=json.loads((root/'panel.json').read_text())
    with (root/'summary.csv').open('w') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow('checkpoint reader valid unique new shapes unseen_shapes object_64 wiki_64 joke_16 another_A32 another_B32 pair_A32 pair_B32 pair_B32_new_join'.split())
        for tag,r in data.items():
            g=r['groups']
            out.writerow([*tag.rsplit('-',1),g['all']['valid'],r['unique'],r['novel'],r['shapes'],r['novel_shapes'],
                          g['fact']['objects'],g['define']['wiki'],g['joke']['humor'],g['next_A']['successful_followup'],
                          g['next_B']['successful_followup'],g['pair_A']['both_objects'],g['pair_B']['both_objects'],g['pair_B']['joined']])
    def differences(a,b,field):
        return [int(signature(x[field])!=signature(y[field])) for x,y in zip(a,b,strict=True)]
    def load(stem):return json.loads((work/(stem+'.json')).read_text())
    inputs=differences(load('rvss-inputs'),load('spacy-inputs'),'input')
    with (root/'reader.csv').open('w') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow(['checkpoint','kind','n','different_input','different_output','different_text'])
        for tag in sorted({tag.rsplit('-',1)[0] for tag in data}):
            if any(tag+'-'+r not in data for r in ('rvss','spacy')):continue
            a,b=load(tag+'-rvss'),load(tag+'-spacy')
            outputs=differences(a,b,'output')
            for kind in sorted(set(r['kind'] for r in panel)):
                ii=[i for i,q in enumerate(panel) if q['kind']==kind]
                out.writerow([tag,kind,len(ii),sum(inputs[i] for i in ii),sum(outputs[i] for i in ii),
                              sum(a[i]['text']!=b[i]['text'] for i in ii)])
if __name__=='__main__':compare()
