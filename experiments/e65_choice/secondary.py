"""Report direct intents and tone independent of meeting the selection gates."""
import csv,json
from data import ROOT,WORK
from choice_audit import candidate,base
import measure,measure_tone
from evaluate import evaluate,blind


if __name__=='__main__':
    path=WORK/'toolVSS-e65.zip'
    seen=measure.prior()
    cases=list(measure.rows('test'))
    report={}
    for key,bot in [('e63',base()),('e65',candidate())]:
        report[key]=measure.assess(bot,cases,seen,[])
        print(key,report[key]['all'],flush=True)
    (ROOT/'intents.json').write_text(json.dumps(report,indent=2)+'\n')
    measure_tone.analyze(path,ROOT)
    evaluate(path,path.stem,ROOT)
    blind(path.stem,ROOT,650013,'toolVSS-e63',ROOT.parent/'e63_support')
