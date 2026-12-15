"""Repack the E56 base and the compact E57 supplemental parameters, without access to source comments."""
import hashlib
from pathlib import Path
import numpy as np
from collect import ROOT,WORK
from fit import save
from wirevm.converse import open_chat


def assemble(path):
    bot=open_chat('models/toolVSS-e56.zip',strategy='toolVSS')
    with np.load(ROOT/'affect.npz',allow_pickle=False) as supplemental:
        bot.policy.update(dict(supplemental))
    save(bot.policy,path)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==(ROOT/'bundle.sha256').read_text().strip()


if __name__=='__main__':
    WORK.mkdir(parents=True,exist_ok=True)
    assemble(WORK/'toolVSS-e57.zip')
