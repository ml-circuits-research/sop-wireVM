"""Compact distributions for inference. No optimizer or training data. Load directly from ZIP."""
import io
import json
import zipfile
from pathlib import Path


def pack(path, model, int8=False, **config):
    import torch
    weights = io.BytesIO()
    state = {}
    for k, v in model.state_dict().items():
        if int8 and v.is_floating_point() and v.ndim == 2:
            scale = (v.abs().amax(1, keepdim=True) / 127).clamp_min(1e-12)
            state[k] = ((v/scale).round().clamp(-127, 127).to(torch.int8).cpu(), scale.cpu())
        else:
            state[k] = (v.half() if v.is_floating_point() else v).cpu()
    torch.save(state, weights)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, 'w') as z:
        for name, data in [('config.json', json.dumps(config, sort_keys=True)), ('weights.pt', weights.getvalue())]:
            z.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)


def unpack(path):
    import torch
    with zipfile.ZipFile(path) as z:
        config = json.loads(z.read('config.json'))
        state = torch.load(io.BytesIO(z.read('weights.pt')), map_location='cpu', weights_only=True)
    return config, {k: v[0].float() * v[1] if isinstance(v, tuple) else v for k, v in state.items()}
