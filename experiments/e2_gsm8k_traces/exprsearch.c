/* exprsearch.c - count functionally distinct arithmetic expressions that reach a target value.
 *
 * Used by analyze.py. One problem per input line:
 *     id S target gold_fp n  v1 f1  v2 f2 ... vn fn
 * S        largest expression size (number of binary operations), 1..5
 * target   the value to reach
 * gold_fp  fingerprint of the reference expression (0 = none)
 * vi fi    a leaf: its real value and its fingerprint in the field Z_p, p = 2^61 - 1
 *
 * An expression is a binary tree over the leaves with + - * /. Every expression carries its real value and
 * a fingerprint: the same expression evaluated in Z_p on the leaves' fingerprints. Two expressions with the
 * same fingerprint are the same rational function of the leaves (Schwartz-Zippel, up to a negligible error),
 * so they are kept once, at their smallest size. A - A and A / A on the very same entry are not built.
 *
 * Output line:  id n S  h1 .. hS  gold_size  status
 * hs         the number of functionally distinct expressions of size s whose value is the target
 * gold_size  the size at which the reference expression was met (0 = not met)
 * status     ok, or big when the entry cap was reached (counts are then lower bounds)
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <math.h>

typedef unsigned __int128 u128;
typedef uint64_t u64;
static const u64 P = ((u64)1 << 61) - 1;
#define MAXS 5
#define MAXLEAF 64
#define CAP 9000000L

static inline u64 addm(u64 a, u64 b) { u64 c = a + b; return c >= P ? c - P : c; }
static inline u64 subm(u64 a, u64 b) { return a >= b ? a - b : a + P - b; }
static inline u64 mulm(u64 a, u64 b) { u128 z = (u128)a * b; u64 lo = (u64)(z & P), hi = (u64)(z >> 61); u64 c = lo + hi; return c >= P ? c - P : c; }
static u64 powm(u64 a, u64 e) { u64 r = 1; while (e) { if (e & 1) r = mulm(r, a); a = mulm(a, a); e >>= 1; } return r; }

typedef struct { double v; u64 f, finv; } Ent;
typedef struct { Ent *e; long n, cap; } Vec;
static void push(Vec *x, double v, u64 f) {
    if (x->n == x->cap) { x->cap = x->cap ? x->cap * 2 : 256; x->e = realloc(x->e, x->cap * sizeof(Ent)); }
    x->e[x->n].v = v; x->e[x->n].f = f; x->e[x->n].finv = f ? powm(f, P - 2) : 0; x->n++;
}

/* open-addressing set of fingerprints; the stored key is f + 1 so that 0 marks an empty slot */
static u64 *tab; static long tcap, tn;
static void tinit(long cap) { tcap = cap; tn = 0; tab = calloc(tcap, sizeof(u64)); }
static inline long slot(u64 k, long cap) { return (long)((k * 0x9E3779B97F4A7C15ULL) >> 20) & (cap - 1); }
static int tinsert(u64 f);
static void tgrow(void) {
    u64 *old = tab; long oc = tcap; tinit(oc * 2);
    for (long i = 0; i < oc; i++) if (old[i]) tinsert(old[i] - 1);
    free(old);
}
static int tinsert(u64 f) { /* 1 = new */
    if (tn * 2 >= tcap) tgrow();
    u64 k = f + 1; long i = slot(k, tcap);
    while (tab[i]) { if (tab[i] == k) return 0; i = (i + 1) & (tcap - 1); }
    tab[i] = k; tn++; return 1;
}
static int thas(u64 f) {
    u64 k = f + 1; long i = slot(k, tcap);
    while (tab[i]) { if (tab[i] == k) return 1; i = (i + 1) & (tcap - 1); }
    return 0;
}

static Vec V[MAXS + 1];
static long hits[MAXS + 1];
static u64 hitfp[4096]; static int nhit;
static double target; static u64 gold; static int goldsize; static long total; static int big;

static inline int isTarget(double v) { return fabs(v - target) <= 1e-6 * fmax(1.0, fabs(target)); }

static inline void emit(int s, int last, double v, u64 f) {
    if (!isfinite(v) || fabs(v) > 1e15) return;
    if (last) {
        if (!isTarget(v) || thas(f)) return;
        for (int k = 0; k < nhit; k++) if (hitfp[k] == f) return;
        if (nhit < 4096) hitfp[nhit++] = f;
        hits[s]++; if (gold && f == gold) goldsize = s;
        return;
    }
    if (big) return;
    if (!tinsert(f)) return;
    push(&V[s], v, f); total++;
    if (total >= CAP) big = 1;
    if (isTarget(v)) { hits[s]++; if (gold && f == gold) goldsize = s; }
}

int main(void) {
    static char line[1 << 16];
    while (fgets(line, sizeof line, stdin)) {
        char id[128]; int S, n, off = 0, used;
        if (sscanf(line, "%127s %d %lf %lu %d%n", id, &S, &target, &gold, &n, &used) < 5) continue;
        off = used; if (S > MAXS) S = MAXS; if (n > MAXLEAF) n = MAXLEAF;
        for (int s = 0; s <= MAXS; s++) { V[s].n = 0; hits[s] = 0; }
        if (tab) free(tab);
        tinit(1 << 12); nhit = 0; goldsize = 0; total = 0; big = 0;
        for (int i = 0; i < n; i++) {
            double v; u64 f;
            if (sscanf(line + off, "%lf %lu%n", &v, &f, &used) < 2) break;
            off += used;
            if (tinsert(f)) push(&V[0], v, f);
        }
        for (int s = 1; s <= S; s++) {
            int last = (s == S);
            for (int i = 0; i < s; i++) {
                int j = s - 1 - i; Vec *A = &V[i], *B = &V[j];
                for (long ia = 0; ia < A->n; ia++) {
                    Ent a = A->e[ia];
                    for (long ib = 0; ib < B->n; ib++) {
                        Ent b = B->e[ib];
                        if (i < j || (i == j && ia <= ib)) {
                            emit(s, last, a.v + b.v, addm(a.f, b.f));
                            emit(s, last, a.v * b.v, mulm(a.f, b.f));
                        }
                        if (i == j && ia == ib) continue;
                        emit(s, last, a.v - b.v, subm(a.f, b.f));
                        if (b.v != 0.0 && b.f != 0) emit(s, last, a.v / b.v, mulm(a.f, b.finv));
                    }
                }
            }
        }
        printf("%s %d %d", id, n, S);
        for (int s = 1; s <= S; s++) printf(" %ld", hits[s]);
        printf(" %d %s\n", goldsize, big ? "big" : "ok");
    }
    return 0;
}
