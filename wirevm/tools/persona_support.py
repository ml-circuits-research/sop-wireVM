"""Optional evidence check inside the existing persona operation."""
import numpy as np
from . import conversation,intent,source_match,session
from .. import Refused


def encode(segment):
    return intent.features([segment],separate=True)


def distribution(model,ids):
    vocab = model['persona_vocabulary']
    idx = np.searchsorted(vocab,ids).clip(max=len(vocab)-1)
    valid = idx[vocab[idx]==ids]
    logits = model['persona_bias'].astype(np.float64)+model['persona_coef'][valid].sum(axis=0,dtype=np.float64)
    weights = np.exp(logits-logits.max())
    return weights/weights.sum()


def check(vm,src,group):
    head = vm.wmem[src.get('turn')]
    segment = conversation.clauses(vm.wmem,head)[-1]
    links = source_match.projection(segment,head)
    if any(noun not in session.FORMS['pronoun'] for _,noun in links):
        raise Refused('persona fact cannot answer an attribute of another entity')
    model = vm.kb['persona_verifier']
    i = list(model['persona_labels']).index(group)
    scores = distribution(model,encode(segment))
    cut = float(model['persona_cut'][i])
    if scores[i]<cut or i!=int(scores[1:].argmax())+1:
        raise Refused('requested property lacks persona evidence')
    vm.proof['persona_check'] = dict(act=group,score=float(scores[i]),cut=cut,turn=head.id)
