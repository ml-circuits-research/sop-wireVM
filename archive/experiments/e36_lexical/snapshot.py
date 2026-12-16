"""Export both quantized arms from the same completed module group."""
import json
import sys
import time

import torch
from train import init, save, ARMS, work


def main(stage):
    torch.set_num_threads(1)
    while True:
        if (work/'progress.json').is_file():
            n = len(json.loads((work/'progress.json').read_text())['stages'])
            if n>=stage:
                break
        if (work/'train.status').read_text().strip()!='running':
            raise RuntimeError('training stopped before milestone')
        time.sleep(15)
    if all((work/f'{arm}-{stage:02d}/assistant.zip').is_file() for arm in ARMS):
        return
    time.sleep(6)
    if all((work/f'{arm}-{stage:02d}/assistant.zip').is_file() for arm in ARMS):
        return
    ck = torch.load(work/'resume.pt',map_location='cpu',weights_only=True)
    assert len(ck['report'])==stage
    _,codec,nets,_ = init()
    for arm in ARMS:
        nets[arm].load_state_dict(ck['nets'][arm])
    save(nets,codec,stage,sum(row['steps'] for row in ck['report']))


if __name__=='__main__':
    main(int(sys.argv[1]))
