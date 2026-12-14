"""Score held-out continuations under WireLM with the exact prefix used by dialogue training."""
import json
import sys
import torch
from wirevm import vss, wirelm


@torch.no_grad()
def logp(model, vocab, turns):
    src, tgt, _ = wirelm.pair(dict(task='dialogue', turns=turns))
    prior = len(wirelm.pair(dict(task='dialogue', turns=turns[:-1]))[1])
    ids = vocab.encode(['<bos>', *src, '<sep>', *tgt])
    if len(ids) > model.longest:
        raise ValueError('out of window')
    x = torch.tensor(ids, device=vss.DEVICE)[None]
    start = len(src) + 2 + prior
    logits = model(x[:, :-1])[0, start-1:]
    return -torch.nn.functional.cross_entropy(logits, x[0, start:]).item()


model, vocab, config = wirelm.load(sys.argv[1])
correct = n = 0
for block in vss.groups(vss.complete('soda-pilot'), 1):
    base = [logp(model, vocab, [t]) for _, t in block]
    for i, (context, _) in enumerate(block):
        scores = [logp(model, vocab, [context, t])-s for (_, t), s in zip(block, base)]
        correct += scores.index(max(scores)) == i
        n += 1
print(json.dumps({k: v for k, v in config.items() if k != 'vocab'} | dict(correct=correct, total=n), indent=2))
