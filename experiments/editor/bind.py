"""Cache the exact integer bundles. Identical feature spaces are used in both fits and inference."""
from wire_data import *
from concurrent.futures import ThreadPoolExecutor

def atoms():
    # 32 independent bits per avalanche hash. uint32 overflow is intentional and portable.
    with np.errstate(over='ignore'):
        x=np.arange(BINS*(D//32),dtype=np.uint32).reshape(BINS,-1)+np.uint32(731)
        x=(x^(x>>16))*np.uint32(0x7feb352d)
        x=(x^(x>>15))*np.uint32(0x846ca68b)
        x=x^(x>>16)
    basis=2*np.unpackbits(x.astype('<u4').view(np.uint8),axis=1,bitorder='little').astype(np.int8)-1
    basis[0]=0
    return basis


def bind(basis,pairs,starts):
    role=basis[pairs[:,0]]
    value=basis[pairs[:,1]]
    return np.add.reduceat(role*value,starts,axis=0,dtype=np.int8)


def build():
    cache=np.load(WORK/'wires.npz')
    assert str(cache['digest'])==fingerprint()
    sizes=cache['sizes']
    assert max(sizes)<=127
    starts=np.cumsum([0,*sizes],dtype=np.int64)
    basis=atoms()
    pairs=cache['features']
    path=WORK/'bound.npy'
    vectors=np.lib.format.open_memmap(path,mode='w+',dtype=np.int8,shape=(len(sizes),D))
    def fill(i):
        j=min(len(sizes),i+1024)
        vectors[i:j]=bind(basis,pairs[starts[i]:starts[j]],starts[i:j]-starts[i])
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(fill,range(0,len(sizes),1024)))
    vectors.flush()
    print(vectors.shape,path.stat().st_size)

if __name__=='__main__':
    build()
