// River solver for 2 to 6 players by sampling the deal (chance-sampled CFR), with a sampled
// best-response check, a run-to-run comparison and a "seats from different runs" test.
// Experiment code for the theory chat; equal stacks, so no side pots.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
#include <omp.h>
#include <time.h>
#define MAXN 6
#define MAXA 5
typedef struct { int kind, player, na, child[MAXA], inmask; float inv[MAXN]; float pot; long off; int height[MAXN]; char lab[MAXA]; } Node;
static int N; static double P0, STK; static int board[5];
static int nh[MAXN]; static int (*hc[MAXN])[2]; static float *hw[MAXN]; static int *hs[MAXN];
static Node *nodes; static int nn = 0, cap = 0; static long total = 0;
static double BETS[2] = {0.33, 0.75}; static int NB = 2, KR = 1; static double RAISE = 0.6;

// ---- 7-card strength ----
static int eval7(const int *c) {
    int rc[13] = {0}, sc[4] = {0}, rm[4] = {0};
    for (int i = 0; i < 7; i++) { rc[c[i] / 4]++; sc[c[i] % 4]++; rm[c[i] % 4] |= 1 << (c[i] / 4); }
    int all = 0; for (int s = 0; s < 4; s++) all |= rm[s];
    int fl = -1; for (int s = 0; s < 4; s++) if (sc[s] >= 5) fl = s;
    #define STR(m, out) { out = -1; for (int h = 12; h >= 4; h--) if (((m >> (h - 4)) & 31) == 31) { out = h; break; } if (out < 0 && (m & 0x100F) == 0x100F) out = 3; }
    int st; if (fl >= 0) { STR(rm[fl], st); if (st >= 0) return (8 << 20) | st; }
    int quad = -1, trip[2] = {-1, -1}, pair[3] = {-1, -1, -1}, nt = 0, np = 0;
    for (int r = 12; r >= 0; r--) { if (rc[r] == 4) quad = r; else if (rc[r] == 3 && nt < 2) trip[nt++] = r; else if (rc[r] == 2 && np < 3) pair[np++] = r; }
    if (quad >= 0) { int k = -1; for (int r = 12; r >= 0; r--) if (r != quad && rc[r]) { k = r; break; } return (7 << 20) | (quad << 4) | k; }
    if (nt && (nt > 1 || np)) { int p = nt > 1 ? (np && pair[0] > trip[1] ? pair[0] : trip[1]) : pair[0]; return (6 << 20) | (trip[0] << 4) | p; }
    if (fl >= 0) { int v = 0, k = 0; for (int r = 12; r >= 0 && k < 5; r--) if (rm[fl] >> r & 1) { v = v * 13 + r; k++; } return (5 << 20) | v; }
    STR(all, st); if (st >= 0) return (4 << 20) | st;
    if (nt) { int v = trip[0], k = 0; for (int r = 12; r >= 0 && k < 2; r--) if (r != trip[0] && rc[r]) { v = v * 13 + r; k++; } return (3 << 20) | v; }
    if (np >= 2) { int k = -1; for (int r = 12; r >= 0; r--) if (r != pair[0] && r != pair[1] && rc[r]) { k = r; break; } return (2 << 20) | (pair[0] * 169 + pair[1] * 13 + k); }
    if (np == 1) { int v = pair[0], k = 0; for (int r = 12; r >= 0 && k < 3; r--) if (r != pair[0] && rc[r]) { v = v * 13 + r; k++; } return (1 << 20) | v; }
    { int v = 0, k = 0; for (int r = 12; r >= 0 && k < 5; r--) if (rc[r]) { v = v * 13 + r; k++; } return v; }
}
// ---- tree ----
static int newnode(void) { if (nn == cap) { cap = cap ? cap * 2 : 1024; nodes = realloc(nodes, cap * sizeof(Node)); } memset(&nodes[nn], 0, sizeof(Node)); return nn++; }
static int build(int inmask, int pend, int cur, int raises, const float *inv, double level) {
    int id = newnode(); Node nd; memset(&nd, 0, sizeof nd); nd.inmask = inmask; memcpy(nd.inv, inv, sizeof nd.inv);
    double pot = P0; for (int p = 0; p < N; p++) pot += inv[p]; nd.pot = pot;
    if (__builtin_popcount(inmask) == 1) { nd.kind = 1; nodes[id] = nd; return id; }
    if (!pend) { nd.kind = 2; nodes[id] = nd; return id; }
    int p = cur; while (!(pend >> p & 1)) p = (p + 1) % N; int nxt = (p + 1) % N;
    nd.kind = 0; nd.player = p; float iv[MAXN]; int na = 0;
    if (level == 0) {
        nd.lab[na] = 'k'; nd.child[na++] = build(inmask, pend & ~(1 << p), nxt, raises, inv, 0);
        double last = -1;
        for (int b = 0; b <= NB; b++) { double amt = b < NB ? BETS[b] * pot : STK; if (amt > STK) amt = STK; if (b == NB && STK > 1.0 * pot) continue; if (amt <= last + 1e-9) continue; last = amt;
            memcpy(iv, inv, sizeof iv); iv[p] = amt; nd.lab[na] = 'b'; nd.child[na++] = build(inmask, inmask & ~(1 << p), nxt, 0, iv, amt); }
    } else {
        nd.lab[na] = 'f'; nd.child[na++] = build(inmask & ~(1 << p), pend & ~(1 << p), nxt, raises, inv, level);
        memcpy(iv, inv, sizeof iv); iv[p] = level; nd.lab[na] = 'c'; nd.child[na++] = build(inmask, pend & ~(1 << p), nxt, raises, iv, level);
        if (raises < KR && level < STK - 1e-9) { double to = level + RAISE * (pot + level - inv[p]); if (to > STK || STK - to < 0.2 * to) to = STK;
            memcpy(iv, inv, sizeof iv); iv[p] = to; nd.lab[na] = 'r'; nd.child[na++] = build(inmask, inmask & ~(1 << p), nxt, raises + 1, iv, to); }
    }
    nd.na = na; nd.off = total; total += (long)nh[p] * na; nodes[id] = nd; return id;
}
static int heights(int id, int p) { Node *n = &nodes[id]; int h = 0; if (n->kind == 0) { for (int a = 0; a < n->na; a++) { int c = heights(n->child[a], p); if (c > h) h = c; } if (n->player == p) h++; } n->height[p] = h; return h; }
static inline void terminal(const Node *n, const int *hand, double *u) {
    int best = -1, cnt = 0;
    for (int p = 0; p < N; p++) { u[p] = -n->inv[p]; if (n->inmask >> p & 1) { int s = n->kind == 1 ? 0 : hs[p][hand[p]]; if (s > best) { best = s; cnt = 1; } else if (s == best) cnt++; } }
    for (int p = 0; p < N; p++) if ((n->inmask >> p & 1) && (n->kind == 1 ? 0 : hs[p][hand[p]]) == best) u[p] += n->pot / cnt;
}
// ---- sampling ----
typedef struct { uint64_t s; } Rng;
static inline uint64_t rnd(Rng *r) { r->s ^= r->s << 13; r->s ^= r->s >> 7; r->s ^= r->s << 17; return r->s; }
static inline double unit(Rng *r) { return (rnd(r) >> 11) * (1.0 / 9007199254740992.0); }
static void deal(Rng *r, int *hand) {
    for (;;) { uint64_t used = 0; int ok = 1;
        for (int p = 0; p < N && ok; p++) { int h = (int)(unit(r) * nh[p]); uint64_t m = (1ULL << hc[p][h][0]) | (1ULL << hc[p][h][1]); if (used & m) ok = 0; used |= m; hand[p] = h; }
        if (ok) return; }
}
// ---- training ----
static double PULL = 0;
static void cfr(int id, const int *hand, const double *reach, double *u, float *R, float *S, double wt) {
    const Node *n = &nodes[id];
    if (n->kind) { terminal(n, hand, u); return; }
    int p = n->player, na = n->na; float *r = R + n->off + (long)hand[p] * na, *s = S + n->off + (long)hand[p] * na;
    double sg[MAXA], tot = 0; for (int a = 0; a < na; a++) { sg[a] = r[a] > 0 ? r[a] : 0; tot += sg[a]; }
    for (int a = 0; a < na; a++) sg[a] = tot > 0 ? sg[a] / tot : 1.0 / na;
    double ua[MAXA][MAXN], rr[MAXN]; for (int q = 0; q < N; q++) u[q] = 0;
    double opp = 1; for (int q = 0; q < N; q++) if (q != p) opp *= reach[q];
    for (int a = 0; a < na; a++) {
        if (sg[a] == 0 && opp == 0) { for (int q = 0; q < N; q++) ua[a][q] = 0; continue; }
        memcpy(rr, reach, sizeof(double) * N); rr[p] *= sg[a]; cfr(n->child[a], hand, rr, ua[a], R, S, wt);
        for (int q = 0; q < N; q++) u[q] += sg[a] * ua[a][q];
    }
    if (opp > 0) { double pm = 0; if (PULL > 0) for (int a = 0; a < na; a++) pm += sg[a] * PULL * P0 * (sg[a] - 1.0 / na);
        for (int a = 0; a < na; a++) r[a] += opp * (ua[a][p] - u[p] - (PULL > 0 ? PULL * P0 * (sg[a] - 1.0 / na) - pm : 0)); }
    if (reach[p] > 0) for (int a = 0; a < na; a++) s[a] += wt * reach[p] * sg[a];
}
static void train(float *R, float *S, long iters, uint64_t seed, double init) {
    Rng r0 = { seed * 0x9E3779B97F4A7C15ULL | 1 };
    for (long i = 0; i < total; i++) { R[i] = init > 0 ? (unit(&r0) * 2 - 1) * init : 0; S[i] = 0; }
    #pragma omp parallel
    { Rng r = { (seed + 77 * (omp_get_thread_num() + 1)) * 0xD1B54A32D192ED03ULL | 1 }; int hand[MAXN]; double reach[MAXN], u[MAXN];
      #pragma omp for schedule(static)
      for (long t = 0; t < iters; t++) { deal(&r, hand); for (int q = 0; q < N; q++) reach[q] = 1; cfr(0, hand, reach, u, R, S, (double)(t % (iters / omp_get_num_threads()) + 1)); } }
}
// ---- evaluation ----
static inline void avg(const Node *n, const float *S, int h, double *sg) { const float *s = S + n->off + (long)h * n->na; double tot = 0; for (int a = 0; a < n->na; a++) tot += s[a]; for (int a = 0; a < n->na; a++) sg[a] = tot > 0 ? s[a] / tot : 1.0 / n->na; }
static void value(int id, const int *hand, float **T, double *u) {
    const Node *n = &nodes[id]; if (n->kind) { terminal(n, hand, u); return; }
    double sg[MAXA], ua[MAXN]; avg(n, T[n->player], hand[n->player], sg); for (int q = 0; q < N; q++) u[q] = 0;
    for (int a = 0; a < n->na; a++) if (sg[a] > 0) { value(n->child[a], hand, T, ua); for (int q = 0; q < N; q++) u[q] += sg[a] * ua[q]; }
}
// profile values; hv (optional) gets each hand's average value per seat
static void profile(float **T, long M, uint64_t seed, double *ev, double **hv) {
    double acc[MAXN] = {0}; double *cnt[MAXN];
    if (hv) for (int p = 0; p < N; p++) { cnt[p] = calloc(nh[p], sizeof(double)); memset(hv[p], 0, nh[p] * sizeof(double)); }
    Rng r = { seed | 1 }; int hand[MAXN]; double u[MAXN];
    for (long m = 0; m < M; m++) { deal(&r, hand); value(0, hand, T, u); for (int p = 0; p < N; p++) { acc[p] += u[p]; if (hv) { hv[p][hand[p]] += u[p]; cnt[p][hand[p]]++; } } }
    for (int p = 0; p < N; p++) { ev[p] = acc[p] / M; if (hv) { for (int h = 0; h < nh[p]; h++) if (cnt[p][h] > 0) hv[p][h] /= cnt[p][h]; free(cnt[p]); } }
}
// sampled best response for hero: learn a policy level by level, then value it on fresh deals
static double *Q; static signed char *pol; static int HERO, LEVEL; static float **TT;
static double brval(int id, const int *hand) {
    const Node *n = &nodes[id]; double u[MAXN];
    if (n->kind) { terminal(n, hand, u); return u[HERO]; }
    if (n->height[HERO] == 0) { value(id, hand, TT, u); return u[HERO]; }
    double sg[MAXA], v = 0;
    if (n->player == HERO) { signed char c = pol[n->off + (long)hand[HERO] * n->na]; if (c >= 0) return brval(n->child[(int)c], hand);
        avg(n, TT[HERO], hand[HERO], sg); for (int a2 = 0; a2 < n->na; a2++) if (sg[a2] > 0) v += sg[a2] * brval(n->child[a2], hand); return v; }
    avg(n, TT[n->player], hand[n->player], sg); for (int a = 0; a < n->na; a++) if (sg[a] > 0) v += sg[a] * brval(n->child[a], hand); return v;
}
static void search(int id, const int *hand, double w) {
    const Node *n = &nodes[id]; if (n->kind || n->height[HERO] < LEVEL) return;
    if (n->player == HERO) {
        if (n->height[HERO] == LEVEL) { double *q = Q + n->off + (long)hand[HERO] * n->na; for (int a = 0; a < n->na; a++) q[a] += w * brval(n->child[a], hand); return; }
        for (int a = 0; a < n->na; a++) search(n->child[a], hand, w); return; }
    double sg[MAXA]; avg(n, TT[n->player], hand[n->player], sg); for (int a = 0; a < n->na; a++) if (sg[a] > 0) search(n->child[a], hand, w * sg[a]);
}
static double gain_floor(float **T, int hero, long M, uint64_t seed, double ev_hero_unused) {
    (void)ev_hero_unused; HERO = hero; TT = T; memset(Q, 0, total * sizeof(double)); memset(pol, -1, total);
    int H = nodes[0].height[hero]; Rng r = { seed * 31 + hero * 977 + 5 }; int hand[MAXN];
    for (LEVEL = 1; LEVEL <= H; LEVEL++) {
        for (long m = 0; m < M; m++) { deal(&r, hand); search(0, hand, 1.0); }
        for (int i = 0; i < nn; i++) { Node *n = &nodes[i]; if (n->kind || n->player != hero || n->height[hero] != LEVEL) continue;
            for (int h = 0; h < nh[hero]; h++) { double *q = Q + n->off + (long)h * n->na; int b = -1; double bv = 0; int any = 0; for (int a = 0; a < n->na; a++) { if (q[a] != 0) any = 1; if (b < 0 || q[a] > bv) { b = a; bv = q[a]; } } pol[n->off + (long)h * n->na] = any ? b : -1; } }
    }
    // fresh deals: best-response policy against what the hero's own strategy earns on the same deals
    double g = 0, u[MAXN]; Rng r2 = { seed * 131 + hero * 7919 + 9 };
    for (long m = 0; m < M; m++) { deal(&r2, hand); double b = brval(0, hand); value(0, hand, T, u); g += b - u[hero]; }
    return g / M;
}
int main(int argc, char **argv) {
    if (argc < 4) { fprintf(stderr, "nriver spot iters evalM [runs] [pull] [raises]\n"); return 1; }
    FILE *f = fopen(argv[1], "r"); long iters = atol(argv[2]), M = atol(argv[3]); int runs = argc > 4 ? atoi(argv[4]) : 2; PULL = argc > 5 ? atof(argv[5]) : 0; KR = argc > 6 ? atoi(argv[6]) : 1;
    if (fscanf(f, "%d %lf %lf", &N, &P0, &STK) != 3) return 1; for (int i = 0; i < 5; i++) if (fscanf(f, "%d", &board[i]) != 1) return 1;
    for (int p = 0; p < N; p++) { if (fscanf(f, "%d", &nh[p]) != 1) return 1; hc[p] = malloc(nh[p] * sizeof(int[2])); hw[p] = malloc(nh[p] * sizeof(float)); hs[p] = malloc(nh[p] * sizeof(int));
        for (int h = 0; h < nh[p]; h++) { if (fscanf(f, "%d %d %f", &hc[p][h][0], &hc[p][h][1], &hw[p][h]) != 3) return 1; int c[7] = { board[0], board[1], board[2], board[3], board[4], hc[p][h][0], hc[p][h][1] }; hs[p][h] = eval7(c) + 1; } }
    float inv0[MAXN] = {0}; build((1 << N) - 1, (1 << N) - 1, 0, 0, inv0, 0); for (int p = 0; p < N; p++) heights(0, p);
    int dec = 0, ends = 0; for (int i = 0; i < nn; i++) { if (nodes[i].kind == 0) dec++; else if (nodes[i].kind == 2) ends++; }
    printf("players %d | decisions %d | showdowns %d | table %.1f MB per run | hands %d..%d | pull %.3f | raises %d\n", N, dec, ends, total * 8.0 / 1e6, nh[0], nh[N - 1], PULL, KR);
    float *R[4], *S[4]; double evs[4][MAXN], gains[4]; double *hv[4][MAXN];
    Q = malloc(total * sizeof(double)); pol = malloc(total);
    for (int k = 0; k < runs; k++) {
        R[k] = malloc(total * sizeof(float)); S[k] = malloc(total * sizeof(float));
        double t0 = omp_get_wtime(); train(R[k], S[k], iters, 1000 + k, k ? 0.5 * P0 : 0); double secs = omp_get_wtime() - t0; free(R[k]);
        float *T[MAXN]; for (int p = 0; p < N; p++) { T[p] = S[k]; hv[k][p] = malloc(nh[p] * sizeof(double)); }
        profile(T, M, 4242, evs[k], hv[k]); gains[k] = 0; double sum = 0;
        for (int p = 0; p < N; p++) { double g = gain_floor(T, p, M, 99, 0); if (g > gains[k]) gains[k] = g; sum += evs[k][p]; }
        printf("run %d | %.0f s | values", k, secs); for (int p = 0; p < N; p++) printf(" %.3f", evs[k][p] / P0 * 100);
        printf(" (%% of pot, sum %.2f) | most one seat gains alone (floor) %.3f%%\n", sum / P0 * 100, gains[k] / P0 * 100); fflush(stdout);
    }
    for (int k = 1; k < runs; k++) {
        double sp = 0, hm = 0; for (int p = 0; p < N; p++) { double d = fabs(evs[k][p] - evs[0][p]) / P0 * 100; if (d > sp) sp = d; double m = 0; for (int h = 0; h < nh[p]; h++) m += fabs(hv[k][p][h] - hv[0][p][h]); hm += m / nh[p] / P0 * 100 / N; }
        double wg = 0; int nm = 0;
        for (int m = 1; m < (1 << N) - 1; m++) { int pc = __builtin_popcount(m); if (N > 3 && pc != 1 && pc != N - 1 && pc != N / 2) continue; if (N > 4 && pc == N / 2 && (m % 3)) continue;
            float *T[MAXN]; for (int p = 0; p < N; p++) T[p] = (m >> p & 1) ? S[k] : S[0];
            for (int p = 0; p < N; p++) { double g = gain_floor(T, p, M / 2, 555 + m, 0); if (g > wg) wg = g; } nm++; }
        printf("run %d against run 0 | a seat's value differs by at most %.3f%% | a hand's value differs on average %.3f%% | seats mixed (%d mixes): most one seat gains %.3f%%\n", k, sp, hm, nm, wg / P0 * 100); fflush(stdout);
    }
    return 0;
}
