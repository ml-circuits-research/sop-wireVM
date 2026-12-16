"""Same polarity, CLINC, session and catalog audits as E60/E61, without overwriting the reference."""
from pathlib import Path
import json
import measure
import measure_tone
from read_comments import ROOT,WORK
from evaluate import blind

if __name__=='__main__':
    path=WORK/'toolVSS-e62.zip'
    measure_tone.analyze(path,ROOT)
    measure.run(path,ROOT)
    blind(path.stem,ROOT,620013,'toolVSS-e60',measure.ROOT)
