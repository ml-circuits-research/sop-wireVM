# Learning from the next observation

We compare policies trained to ask for a supported reply or for a reply with an exact continuation.<br>
Training on the GB10 used 36,943 reachable positions in 16,142 dialogues. The two targets differ at 8,105 positions.<br>
Evaluation is in progress. No demo changes or claims about autonomous chat.

[Protocol](protocol.md) · [Local view](../../wirevm/tools/acquisition.py) · [Private environment](arena.py) · [Train counts](train.json) · [Fitting](fit.json)

The environment reuses witnessed user words. It assumes that a user would supply a particular utterance if asked about the method and field associated with a newly visible literal. The policy has no access to archived system utterances. It sees one position at a time. No service is executed. A successful first operation does not imply a successful complete conversation.

## Reproduction

Use the [parent setup](../language_core/README.md#reproducere) from the repository root.

```bash
source experiments/local_frames/env.sh
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$LCL/collect.py" train
python "$LCL/collect.py" dev test soda
env -u CUDA_VISIBLE_DEVICES python "$LCL/teach.py"
```
