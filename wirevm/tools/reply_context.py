"""Score existing reaction families using three separately attributed dialogue turns."""
import numpy as np
from . import open_move


def encode(turn):
    return open_move.features(turn)


def pool(table,features):
    if not features:
        return np.zeros(table.shape[1],dtype=np.float32)
    return table[features].astype(np.float32).mean(axis=0)


def probabilities(model,statement,question,answer):
    """The caller supplies the actual speaker order. No reaction text is an input."""
    if not question or not answer or (model['include_prior'] and not statement):
        return None
    parts = [statement if model['include_prior'] else [],question,answer]
    vec = np.concatenate([pool(model['table'],ids) for ids in parts])
    hidden = np.maximum(0,model['hidden'].astype(np.float32)@vec+model['hidden_bias'])
    z = model['output'].astype(np.float32)@hidden+model['output_bias']
    z = np.exp(z-z.max())
    return z/z.sum()


def choose(model,statement,question,answer):
    probs=probabilities(model,statement,question,answer)
    if probs is not None:
        return str(model['names'][probs.argmax()])
    return ''
