"""Read-only sentence comparisons. The encoder never returns tokens, tool arguments or text."""
import hashlib
from pathlib import Path

import numpy as np

REVISION = '1110a243fdf4706b3f48f1d95db1a4f5529b4d41'
FILES = {'model_qint8_arm64.onnx':'4278337fd0ff3c68bfb6291042cad8ab363e1d9fbc43dcb499fe91c871902474',
         'tokenizer.json':'be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037'}


class Encoder:
    def __init__(self, folder):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        folder = Path(folder)
        for name, digest in FILES.items():
            if hashlib.sha256((folder/name).read_bytes()).hexdigest() != digest:
                raise ValueError(f'wrong encoder input {name}')
        self.tokenizer = Tokenizer.from_file(str(folder/'tokenizer.json'))
        self.tokenizer.no_padding()
        self.tokenizer.enable_truncation(max_length=256)
        options = ort.SessionOptions()
        options.intra_op_num_threads = options.inter_op_num_threads = 1
        self.net = ort.InferenceSession(str(folder/'model_qint8_arm64.onnx'), options,
                                        providers=['CPUExecutionProvider'])

    def __call__(self, text):
        tokens = self.tokenizer.encode(text)
        data = {key: np.array([values], dtype=np.int64) for key,values in (
            ('input_ids', tokens.ids), ('attention_mask',tokens.attention_mask), ('token_type_ids',tokens.type_ids))}
        hidden, = self.net.run(['last_hidden_state'],data)
        mask = data['attention_mask'][0,:,None].astype(np.float32)
        point = (hidden[0]*mask).sum(axis=0)/mask.sum()
        return point / np.linalg.norm(point)


def neighbors(index, queries, k, batch=512, device='cpu'):
    """Exhaustive cosine with deterministic first-index tie handling. Index must be in tie order."""
    import torch
    if not 0 < k <= len(index):
        raise ValueError('invalid number of neighbors')
    with torch.inference_mode():
        table = torch.as_tensor(index,dtype=torch.float32,device=device).T.contiguous()
        ids, scores = [], []
        for pos in range(0,len(queries),batch):
            query = torch.as_tensor(queries[pos:pos+batch],dtype=torch.float32,device=device)
            matrix = query @ table
            choices, values = [], []
            for _ in range(k):
                val, pick = matrix.max(dim=1,keepdim=True)
                choices.append(pick)
                values.append(val)
                matrix.scatter_(1,pick,-float('inf'))
            ids.append(torch.cat(choices,dim=1).cpu().numpy())
            scores.append(torch.cat(values,dim=1).cpu().numpy())
    return np.concatenate(ids),np.concatenate(scores)


def closest_field(query, question, claims):
    """Use only tool-extracted fields with the requested owner. Ties favor the latest turn."""
    if query is None:
        return None
    matches = [(float(question @ point), row['field']) for row,point in claims
               if row and row['owner']==query[0] and row['positive']]
    return (query[0], max(matches,key=lambda m:m[0])[1]) if matches else query


def fixed_neighbors(idx, scores):
    """Use a precomputed dense ranking at the same call boundary as E60 sparse retrieval."""
    def lookup(features, table, k):
        if len(idx) != k or len(scores) != k:
            raise ValueError('unexpected vote width')
        mask = scores > 0
        return idx[mask], scores[mask]
    return lookup
