"""Unchanged script, polarity, direct intent and lookup checks."""
import json
from wirevm.toolvss import ToolChat
from assemble_evidence import ROOT,WORK
from evaluate import evaluate,blind
import measure,measure_tone


if __name__=='__main__':
    model=WORK/'toolVSS-e69.zip'
    measure_tone.analyze(model,ROOT)
    counts=measure.assess(ToolChat(model),list(measure.rows('test')),measure.prior(),[])
    (ROOT/'intents.json').write_text(json.dumps(counts,indent=2)+'\n')
    evaluate(model,model.stem,ROOT)
    blind(model.stem,ROOT,690003,'toolVSS-e66-e63',ROOT.parent/'e66_reactions/e63')
    print(counts['all'])
