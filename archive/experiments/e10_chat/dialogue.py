"""Replay the conversation suite with generated history only, record full responses."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import time
from wirevm.converse import Chat, read_turns

parser = argparse.ArgumentParser()
parser.add_argument('--models', type=Path, required=True)
parser.add_argument('--suite', type=Path, default=Path(__file__).with_name('sessions.csv'))
args = parser.parse_args()
with args.suite.open() as f:
    tests = list(csv.DictReader(f))
assert all(len(r)==4 for r in tests)
bot = Chat(args.models)
turns = read_turns([r['user'] for r in tests])
results = []
elapsed = time.monotonic()
for case,turn in zip(tests, turns, strict=True):
    if case['turn']=='1':
        bot.reset()
    result = bot.respond(turn)
    results.append(dict(**case, reply=result['text'], status=result['status'],
                        input=turn['circuits'], output=result['circuits'], realized=result['sentences'],
                        wires=result['wires'], drift=result['drift']))
print(json.dumps(dict(epoch=bot.epoch, turns=len(results), statuses=Counter(r['status'] for r in results),
                      seconds=round(time.monotonic()-elapsed,3), replies=results), indent=2))
