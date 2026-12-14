"""Pipe the decoded circuits to the original validator. The stream stays in memory."""
import json
from wirevm import corpus

for path in sorted(corpus.ROOT.glob('*/manifest.csv')):
    name = path.parent.name
    for _, _, turns in corpus.load(name):
        for turn in turns:
            for text, sop in zip(turn['texts'], turn['circuits']):
                if sop:
                    print(json.dumps([name, text, sop]))
