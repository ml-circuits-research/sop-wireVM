"""The original tone audit, direct action checks and blind script comparisons for both branches."""
from assemble_reactions import ROOT,WORK
from wirevm.toolvss import ToolChat
from evaluate import evaluate,blind
import json,sys
import measure,measure_tone


if __name__=='__main__':
    parent=sys.argv[1]
    folder=ROOT/parent
    folder.mkdir(exist_ok=True)
    source=ROOT.parent/('e63_support' if parent=='e63' else 'e65_choice')
    model=WORK/f'toolVSS-e66-{parent}.zip'
    measure_tone.analyze(model,folder)
    counts=measure.assess(ToolChat(model),list(measure.rows('test')),measure.prior(),[])
    (folder/'intents.json').write_text(json.dumps(counts,indent=2)+'\n')
    evaluate(model,model.stem,folder)
    blind(model.stem,folder,660000+int(parent[1:]),'toolVSS-'+parent,source)
