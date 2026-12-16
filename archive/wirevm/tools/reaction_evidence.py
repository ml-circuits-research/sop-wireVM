"""Score existing reaction families on a current user turn. No reply text in the model."""
import numpy as np
from . import context_tone, conversation, intent


def estimate(sentences, policy, *, explain=False):
    if not sentences or any(context_tone.contrast(s) or not context_tone.allowed(s) for s in sentences):
        return None
    features = intent.features(sentences, explain=True)
    keys = np.array(sorted(features), dtype=np.uint64)
    vocab = policy['reaction_vocab']
    at = vocab.searchsorted(keys).clip(max=len(vocab)-1)
    at = at[vocab[at] == keys]
    if not len(at):
        return None
    weights = policy['reaction_weights'][at].astype(np.float32) * policy['reaction_scales']
    scores = policy['reaction_bias'] + weights.sum(axis=0)
    top = int(scores.argmax())
    action = str(policy['reaction_names'][top])
    if action == 'other':
        return None
    probability = float(1 / np.exp(scores-scores[top]).sum())
    result = dict(action=action, probability=probability)
    if explain:
        # All coefficients can be reconstructed from the archive. Show the strongest
        # positive contributions relative to the abstention class, not just the words.
        other = int(np.flatnonzero(policy['reaction_names'] == 'other')[0])
        delta = weights[:, top] - weights[:, other]
        result['terms'] = [
            dict(feature=features[int(vocab[at[i]])], contribution=float(delta[i]),
                 examples=int(policy['reaction_df'][at[i]]))
            for i in np.argsort(-delta, kind='stable')[:5] if delta[i] > 0
        ]
        result['relative_bias'] = float(policy['reaction_bias'][top]-policy['reaction_bias'][other])
        result['relative_score'] = float(scores[top]-scores[other])
    return result


def prefer(ranked, vm, policy):
    """Respect protected actions and only supplement a missing tone observation."""
    if not vm.proof.get('reaction_open') or vm.proof.get('intent') or vm.proof.get('appraisal'):
        return ranked
    options = vm.proof['options']
    first = next(((i, act) for i, (act, _) in enumerate(ranked)
                  if act in options or act.startswith('@')), None)
    if not first or first[1] not in policy['reaction_replace']:
        return ranked
    header = next(iter(vm.wmem.values()))
    sentences = conversation.clauses(vm.wmem, header)
    proposal = estimate(sentences, policy, explain=True)
    if not proposal or proposal['probability'] < policy['reaction_threshold'][0]:
        return ranked
    action = proposal['action']
    if action not in options:
        return ranked
    proposal.update(previous=first[1], sign=str(dict(policy['tone_families'])[action]),
                    threshold=float(policy['reaction_threshold'][0]))
    vm.proof['reaction'] = proposal
    i = first[0]
    return ranked[:i] + [(action, proposal['probability'])] + ranked[i:]
