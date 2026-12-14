"""CPU-only preflight on real intermediate checkpoints, with no optimization."""
import copy,json,torch
from learn import a,PointVSA,CircuitVSS,deepen,archive,models,source
def check():
    torch.set_num_threads(1)
    torch.manual_seed(371)
    for k in ['wire','point','circuit']:
        path=models/'e19/direct/focused.zip' if k=='circuit' else source/(k+'-wave-10')/'assistant.zip'
        cfg,state=archive.unpack(path)
        net=CircuitVSS(**cfg['config']) if k=='circuit' else PointVSA() if k=='point' else a.Assistant(pure=True)
        net.load_state_dict(state)
        net.eval()
        def predict(x):
            if k=='circuit':return net(x,torch.zeros(x.shape[:2],dtype=torch.long))
            return net.encode(x)
        x=torch.randn(2,11,8192 if k=='circuit' else 2432)
        shallow=sum(p.numel() for p in net.parameters())
        y=predict(x)
        deepen(net)
        z=predict(x)
        assert torch.equal(y,z)
        print(k,shallow,sum(p.numel() for p in net.parameters()),float((z-y).abs().max()))
if __name__=='__main__':
    with torch.inference_mode():check()
