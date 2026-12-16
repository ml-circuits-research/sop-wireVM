"""Optional frozen user-side semantic feature, computed only from the literals on input wires."""
import os
from pathlib import Path
import torch
from torch.nn import functional as F

from . import archive
from .vss import DEVICE

REVISION = '1110a243fdf4706b3f48f1d95db1a4f5529b4d41'
DEFAULT = Path.home() / 'semsim-venv/hf/hub/models--sentence-transformers--all-MiniLM-L6-v2/snapshots' / REVISION


def export(folder):
    from transformers import AutoModel
    base = Path(os.getenv('WIREVM_SENTENCE_ENCODER', DEFAULT))
    model = AutoModel.from_pretrained(base, local_files_only=True)
    archive.pack(folder/'utterance.zip', model, int8=True, config=model.config.to_dict(),
                 tokenizer=(base/'tokenizer.json').read_text(), source='sentence-transformers/all-MiniLM-L6-v2',
                 revision=REVISION)


class Meaning:
    def __init__(self, folder):
        from transformers import BertModel, BertConfig
        from tokenizers import Tokenizer
        cfg, weights = archive.unpack(folder/'utterance.zip')
        self.tokenizer = Tokenizer.from_str(cfg['tokenizer'])
        self.tokenizer.enable_padding()
        self.tokenizer.enable_truncation(max_length=128)
        net = BertModel(BertConfig.from_dict(cfg['config']))
        net.load_state_dict(weights)
        self.net = net.to(DEVICE).eval()
        self.cache = {}

    @torch.inference_mode()
    def prepare(self, sentences):
        missing = sorted(set(sentences).difference(self.cache), key=lambda s:(len(s),s))
        for i in range(0,len(missing),128):
            batch = missing[i:i+128]
            rows = self.tokenizer.encode_batch(batch)
            ids = torch.tensor([r.ids for r in rows], device=DEVICE)
            mask = torch.tensor([r.attention_mask for r in rows], device=DEVICE)
            output = self.net(input_ids=ids, attention_mask=mask).last_hidden_state
            codes = F.normalize((output*mask.unsqueeze(-1)).sum(1), dim=1)
            self.cache.update(zip(batch, codes.cpu().numpy()))

    def __call__(self, text):
        if text not in self.cache:
            self.prepare([text])
        return self.cache[text]
