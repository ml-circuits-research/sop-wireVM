// Dense kernels for the portable inference worker. All arguments refer to owned WASM memory.
#include <stdint.h>
#include <wasm_simd128.h>

void linear(float *out, const float *a, const float *x, const float *bias, int rows, int cols) {
    for (int r=0; r<rows; ++r) {
        v128_t s=wasm_f32x4_splat(0), t=s;
        for (int j=0;j<cols;j+=8) {
            s=wasm_f32x4_add(s,wasm_f32x4_mul(wasm_v128_load(a+j),wasm_v128_load(x+j)));
            t=wasm_f32x4_add(t,wasm_f32x4_mul(wasm_v128_load(a+j+4),wasm_v128_load(x+j+4)));
        }
        a+=cols;
        s=wasm_f32x4_add(s,t);
        out[r]=bias[r]+wasm_f32x4_extract_lane(s,0)+wasm_f32x4_extract_lane(s,1)
                      +wasm_f32x4_extract_lane(s,2)+wasm_f32x4_extract_lane(s,3);
    }
}

// NumPy SeedSequence for one unsigned 64-bit entropy value and the default four-word pool.
static uint32_t mix(uint32_t v,uint32_t *h,uint32_t mult) {
    v^=*h; *h*=mult; v*=*h; return v^(v>>16);
}
static uint64_t next(__uint128_t *state,__uint128_t inc) {
    const __uint128_t mult=((__uint128_t)0x2360ed051fc65da4ULL<<64)|0x4385df649fccf645ULL;
    *state=*state*mult+inc;
    uint64_t x=(*state>>64)^*state;
    int rot=*state>>122;
    return (x>>rot)|(x<<((-rot)&63));
}
// NumPy samples a uniform binary choice from the high bit of each successive uint32.
void bipolar(uint8_t *bytes,int count,int dim,const uint32_t *seeds) {
    for (int i=0;i<count;i++,seeds+=2) {
        uint32_t h=0x43b0d7e5, pool[4],w[8];
        for (int j=0;j<4;j++) pool[j]=mix(j<2?seeds[j]:0,&h,0x931e8875);
        for (int j=0;j<4;j++) for (int k=0;k<4;k++) if (k!=j) {
            uint32_t z=0xca01f9dd*pool[k]-0x4973f715*mix(pool[j],&h,0x931e8875);
            pool[k]=z^(z>>16);
        }
        h=0x8b51f9dd;
        for (int j=0;j<8;j++) w[j]=mix(pool[j%4],&h,0x58f38ded);
        __uint128_t init=0,inc=0,state=0;
        for(int j=0;j<4;j++) {
            init=(init<<32)|w[j^1]; inc=(inc<<32)|w[4+(j^1)];
        }
        inc=(inc<<1)|1;
        next(&state,inc); state+=init; next(&state,inc);
        for(int j=0;j<dim;j+=8) {
            unsigned b=0;
            for(int k=0;k<8;k+=2) {
                uint64_t x=next(&state,inc);
                b|=(((x>>31)&1)|((x>>62)&2))<<k;
            }
            *bytes++=b;
        }
    }
}

// Exhaustive unbinding using an eight-bit dot-product table per group of components.
static float table[1024][256];
int best(const uint8_t *book,const float *q,int count,int dim,float *score) {
    int n=dim/8;
    for(int i=0;i<n;i++) {
        float *t=table[i]; t[0]=0;
        for(int j=0;j<8;j++) {
            float x=q[i*8+j]; int m=1<<j;
            for(int k=0;k<m;k++) {t[k+m]=t[k]+x; t[k]-=x;}
        }
    }
    int index=0; float top=-1e30f;
    for(int i=0;i<count;i++,book+=n) {
        float sum=0;
        for(int j=0;j<n;j++) sum+=table[j][book[j]];
        if(sum>top) {top=sum;index=i;}
    }
    *score=top;
    return index;
}
