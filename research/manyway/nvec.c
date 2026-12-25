// River solver for 2 to 6 players, whole ranges at once. Each opponent's cards are checked against
// the hero's cards but not against each other's (exact for two players, an approximation beyond),
// and a tie is paid as a two-way split. Best response is exact inside that model.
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

// ---- static tables for showdowns ----
static int *ord[MAXN];            // each seat's hands, weakest first
static int *cstart[MAXN], *clist[MAXN], *cpos[MAXN][2]; // per card: that seat's hands holding it (by strength); place of each hand in its two card lists
static int *LT[MAXN][MAXN], *LE[MAXN][MAXN], *CLT[MAXN][MAXN][2], *CLE[MAXN][MAXN][2], *SAME[MAXN][MAXN];
static int cmp_p; static int cmp(const void *a, const void *b) { int x = hs[cmp_p][*(const int *)a], y = hs[cmp_p][*(const int *)b]; return x < y ? -1 : x > y; }
static void tables(void) {
    for (int p = 0; p < N; p++) { ord[p] = malloc(nh[p] * sizeof(int)); for (int h = 0; h < nh[p]; h++) ord[p][h] = h; cmp_p = p; qsort(ord[p], nh[p], sizeof(int), cmp);
        cstart[p] = calloc(53, sizeof(int)); clist[p] = malloc(2 * nh[p] * sizeof(int)); int fill[52] = {0};
        for (int h = 0; h < nh[p]; h++) { cstart[p][hc[p][h][0] + 1]++; cstart[p][hc[p][h][1] + 1]++; }
        for (int c = 0; c < 52; c++) cstart[p][c + 1] += cstart[p][c];
        for (int k = 0; k < nh[p]; k++) { int h = ord[p][k]; for (int e = 0; e < 2; e++) { int c = hc[p][h][e]; clist[p][cstart[p][c] + fill[c]++] = h; } } }
    for (int i = 0; i < N; i++) for (int j = 0; j < N; j++) { if (i == j) continue;
        LT[i][j] = malloc(nh[i] * sizeof(int)); LE[i][j] = malloc(nh[i] * sizeof(int)); SAME[i][j] = malloc(nh[i] * sizeof(int));
        for (int e = 0; e < 2; e++) { CLT[i][j][e] = malloc(nh[i] * sizeof(int)); CLE[i][j][e] = malloc(nh[i] * sizeof(int)); }
        for (int h = 0; h < nh[i]; h++) { int s = hs[i][h], a = 0, b = 0;
            for (int k = 0; k < nh[j]; k++) { int t = hs[j][ord[j][k]]; if (t < s) a++; if (t <= s) b++; } LT[i][j][h] = a; LE[i][j][h] = b;
            SAME[i][j][h] = -1; for (int k = 0; k < nh[j]; k++) if (hc[j][k][0] == hc[i][h][0] && hc[j][k][1] == hc[i][h][1]) SAME[i][j][h] = k;
            for (int e = 0; e < 2; e++) { int c = hc[i][h][e]; a = b = 0; for (int k = cstart[j][c]; k < cstart[j][c + 1]; k++) { int t = hs[j][clist[j][k]]; if (t < s) a++; if (t <= s) b++; } CLT[i][j][e][h] = a; CLE[i][j][e][h] = b; } } }
}
static double MF = 0;
// for hero i and opponent j with reach r: mass of j's hands that do not clash with each hero hand (tot), and of those, weaker (lt) and not stronger (le)
static void masses(int i, int j, const double *r, double *tot, double *lt, double *le, int need_sd) {
    double pre[nh[j] + 1]; double cp[2 * nh[j] + 1]; double T = 0; pre[0] = 0;
    for (int k = 0; k < nh[j]; k++) { T += r[ord[j][k]]; pre[k + 1] = T; }
    double ctot[52];
    for (int c = 0; c < 52; c++) { double s = 0; for (int k = cstart[j][c]; k < cstart[j][c + 1]; k++) { cp[k] = s; s += r[clist[j][k]]; } ctot[c] = s; }
    for (int h = 0; h < nh[i]; h++) { int c1 = hc[i][h][0], c2 = hc[i][h][1], sm = SAME[i][j][h]; double rs = sm >= 0 ? r[sm] : 0;
        tot[h] = T - ctot[c1] - ctot[c2] + rs;
        if (need_sd) { int a1 = cstart[j][c1] + CLT[i][j][0][h], a2 = cstart[j][c2] + CLT[i][j][1][h], b1 = cstart[j][c1] + CLE[i][j][0][h], b2 = cstart[j][c2] + CLE[i][j][1][h];
            double x1 = a1 < cstart[j][c1 + 1] ? cp[a1] : ctot[c1], x2 = a2 < cstart[j][c2 + 1] ? cp[a2] : ctot[c2], y1 = b1 < cstart[j][c1 + 1] ? cp[b1] : ctot[c1], y2 = b2 < cstart[j][c2 + 1] ? cp[b2] : ctot[c2];
            lt[h] = pre[LT[i][j][h]] - x1 - x2; le[h] = pre[LE[i][j][h]] - y1 - y2 + rs; } }
}
static int PAIR = 1;
static short *CPL[MAXN][MAXN], *CPE[MAXN][MAXN]; static int *SJK[MAXN][MAXN];
static void pair_tables(void) {
    for (int i = 0; i < N; i++) for (int j = 0; j < N; j++) { if (i == j) continue;
        CPL[i][j] = malloc((long)nh[i] * 52 * sizeof(short)); CPE[i][j] = malloc((long)nh[i] * 52 * sizeof(short)); SJK[i][j] = malloc(nh[i] * sizeof(int));
        for (int h = 0; h < nh[i]; h++) { int s = hs[i][h];
            for (int c = 0; c < 52; c++) { int a = 0, b = 0; for (int k = cstart[j][c]; k < cstart[j][c + 1]; k++) { int t = hs[j][clist[j][k]]; if (t < s) a++; if (t <= s) b++; } CPL[i][j][h * 52 + c] = a; CPE[i][j][h * 52 + c] = b; }
            SJK[i][j][h] = SAME[i][j][h]; } }
}
// per opponent: prefix sums by strength (pre), and per card with one extra end slot (cp at cstart[c] + c + count)
typedef struct { double *pre, *cp, T, ctot[52]; } Opp;
static void opp_fill(int j, const double *r, Opp *o) {
    o->pre = malloc((nh[j] + 1) * sizeof(double)); o->cp = malloc((2 * nh[j] + 52) * sizeof(double)); double T = 0; o->pre[0] = 0;
    for (int k = 0; k < nh[j]; k++) { T += r[ord[j][k]]; o->pre[k + 1] = T; } o->T = T;
    for (int c = 0; c < 52; c++) { double s = 0; int b = cstart[j][c] + c; for (int k = cstart[j][c]; k < cstart[j][c + 1]; k++) { o->cp[b + k - cstart[j][c]] = s; s += r[clist[j][k]]; } o->cp[b + cstart[j][c + 1] - cstart[j][c]] = s; o->ctot[c] = s; }
}
// fills win (all in-opponents weaker), lev (none stronger) and any (no condition), each the mass of opponent hands that fit
static void combos(int hero, int inmask, double **reach, double *win, double *lev, double *any) {
    int nhh = nh[hero]; double tot[nhh], lt[nhh], le[nhh]; Opp o[MAXN]; int ids[MAXN], no = 0;
    for (int h = 0; h < nhh; h++) { win[h] = 1; lev[h] = 1; any[h] = 1; }
    for (int j = 0; j < N; j++) { if (j == hero) continue; int in = inmask >> j & 1; masses(hero, j, reach[j], tot, lt, le, in);
        for (int h = 0; h < nhh; h++) { any[h] *= tot[h]; win[h] *= in ? lt[h] : tot[h]; lev[h] *= in ? le[h] : tot[h]; }
        if (PAIR && N > 2) { opp_fill(j, reach[j], &o[no]); ids[no++] = j; } }
    if (!PAIR || N <= 2) return;
    for (int a = 0; a < no; a++) for (int b = a + 1; b < no; b++) { int j = ids[a], k = ids[b]; Opp *oj = &o[a], *ok = &o[b]; int jin = inmask >> j & 1, kin = inmask >> k & 1;
        if (oj->T <= 0 || ok->T <= 0) continue;
        // identical hands held by both: prefix over j's order
        double sp[nh[j] + 1]; sp[0] = 0; for (int x = 0; x < nh[j]; x++) { int hj = ord[j][x], sm = SJK[j][k][hj]; sp[x + 1] = sp[x] + (sm >= 0 ? reach[j][hj] * reach[k][sm] : 0); }
        double TT = 0; for (int c = 0; c < 52; c++) TT += oj->ctot[c] * ok->ctot[c]; double cany = (TT - sp[nh[j]]) / (oj->T * ok->T); if (cany > 1) cany = 1;
        const short *lj = CPL[hero][j], *ej = CPE[hero][j], *lk = CPL[hero][k], *ek = CPE[hero][k];
        for (int h = 0; h < nhh; h++) { any[h] *= 1 - cany;
            if (!jin && !kin) { win[h] *= 1 - cany; lev[h] *= 1 - cany; continue; }
            double sl = 0, se = 0;
            for (int c = 0; c < 52; c++) { int bj = cstart[j][c] + c, bk = cstart[k][c] + c;
                double xl = jin ? oj->cp[bj + lj[h * 52 + c]] : oj->ctot[c], yl = kin ? ok->cp[bk + lk[h * 52 + c]] : ok->ctot[c];
                double xe = jin ? oj->cp[bj + ej[h * 52 + c]] : oj->ctot[c], ye = kin ? ok->cp[bk + ek[h * 52 + c]] : ok->ctot[c];
                sl += xl * yl; se += xe * ye; }
            double pjl = jin ? oj->pre[LT[hero][j][h]] : oj->T, pkl = kin ? ok->pre[LT[hero][k][h]] : ok->T, pje = jin ? oj->pre[LE[hero][j][h]] : oj->T, pke = kin ? ok->pre[LE[hero][k][h]] : ok->T;
            // identical-hand part: both must fit their own condition; with one seat free the other's threshold decides
            double sml = jin ? sp[LT[hero][j][h]] : (kin ? -1 : sp[nh[j]]), sme = jin ? sp[LE[hero][j][h]] : -1;
            if (sml < 0) { sml = 0; sme = 0; for (int x = 0; x < nh[j]; x++) { int hj = ord[j][x], sm = SJK[j][k][hj]; if (sm < 0) continue; double m = reach[j][hj] * reach[k][sm]; int s = hs[j][hj]; if (s < hs[hero][h]) sml += m; if (s <= hs[hero][h]) sme += m; } }
            double cl = pjl * pkl > 0 ? (sl - sml) / (pjl * pkl) : 0, ce = pje * pke > 0 ? (se - sme) / (pje * pke) : 0; if (cl > 1) cl = 1; if (ce > 1) ce = 1; if (cl < 0) cl = 0; if (ce < 0) ce = 0;
            win[h] *= 1 - cl; lev[h] *= 1 - ce; } }
    for (int a = 0; a < no; a++) { free(o[a].pre); free(o[a].cp); }
}
static void term(const Node *n, int hero, double **reach, double *out) {
    int nhh = nh[hero]; double win[nhh], lev[nhh], any[nhh];
    int sd = n->kind == 2 && (n->inmask >> hero & 1);
    combos(hero, sd ? n->inmask : 0, reach, win, lev, any);
    if (sd) for (int h = 0; h < nhh; h++) out[h] = n->pot * (win[h] + 0.5 * (lev[h] - win[h])) - n->inv[hero] * any[h];
    else { double u = ((n->kind == 1 && (n->inmask >> hero & 1)) ? n->pot : 0) - n->inv[hero]; for (int h = 0; h < nhh; h++) out[h] = any[h] * u; }
}
// ---- solver ----
static double PULL = 0; enum { TRAIN, AVG, BR };
static void strat(const Node *n, const float *tab, double *sg) { int p = n->player, na = n->na, m = nh[p];
    for (int h = 0; h < m; h++) { const float *x = tab + n->off + (long)h * na; double tot = 0; for (int a = 0; a < na; a++) tot += x[a] > 0 ? x[a] : 0; for (int a = 0; a < na; a++) sg[a * m + h] = tot > 0 ? (x[a] > 0 ? x[a] : 0) / tot : 1.0 / na; } }
// T[seat]: the table that seat's strategy is read from (regrets when training, sums otherwise)
static void walk(int id, int hero, double **reach, float **Rt, float **St, int mode, int t, double *out) {
    const Node *n = &nodes[id]; int nhh = nh[hero];
    if (n->kind) { term(n, hero, reach, out); return; }
    int p = n->player, na = n->na, m = nh[p]; double *sg = malloc(sizeof(double) * na * m);
    strat(n, mode == TRAIN ? Rt[p] : St[p], sg);
    double *nr = malloc(sizeof(double) * m), *old = reach[p];
    if (p != hero) { double v[nhh]; for (int h = 0; h < nhh; h++) out[h] = 0;
        for (int a = 0; a < na; a++) { int any = 0; for (int h = 0; h < m; h++) { nr[h] = old[h] * sg[a * m + h]; if (nr[h] > 0) any = 1; } if (!any) continue;
            reach[p] = nr; walk(n->child[a], hero, reach, Rt, St, mode, t, v); reach[p] = old; for (int h = 0; h < nhh; h++) out[h] += v[h]; }
        free(sg); free(nr); return; }
    double *va = malloc(sizeof(double) * na * nhh);
    for (int a = 0; a < na; a++) { for (int h = 0; h < m; h++) nr[h] = old[h] * sg[a * m + h]; reach[p] = nr; walk(n->child[a], hero, reach, Rt, St, mode, t, va + a * nhh); reach[p] = old; }
    if (mode == BR) { for (int h = 0; h < nhh; h++) { double b = va[h]; for (int a = 1; a < na; a++) if (va[a * nhh + h] > b) b = va[a * nhh + h]; out[h] = b; } }
    else { for (int h = 0; h < nhh; h++) { double v = 0; for (int a = 0; a < na; a++) v += sg[a * nhh + h] * va[a * nhh + h]; out[h] = v; } }
    if (mode == TRAIN) { double tf = t, pos = pow(tf, 1.5) / (pow(tf, 1.5) + 1), sd = pow(tf / (tf + 1), 2); double z[nhh];
        if (PULL > 0) { double w1[nhh], w2[nhh]; combos(hero, 0, reach, w1, w2, z); }
        float *R = Rt[p] + n->off, *S = St[p] + n->off;
        for (int h = 0; h < nhh; h++) { double pm = 0; if (PULL > 0) for (int a = 0; a < na; a++) pm += sg[a * nhh + h] * (sg[a * nhh + h] - 1.0 / na);
            for (int a = 0; a < na; a++) { float *r = R + (long)h * na + a, *s = S + (long)h * na + a; double pen = PULL > 0 ? PULL * P0 * z[h] * (sg[a * nhh + h] - 1.0 / na - pm) : 0;
                double x = *r * (*r > 0 ? pos : 0.5) + va[a * nhh + h] - out[h] - pen; *r = x; *s = *s * sd + old[h] * sg[a * nhh + h]; } } }
    free(sg); free(nr); free(va);
}
static double **fresh(void) { double **r = malloc(N * sizeof(double *)); for (int p = 0; p < N; p++) { r[p] = malloc(nh[p] * sizeof(double)); for (int h = 0; h < nh[p]; h++) r[p][h] = hw[p][h]; } return r; }
// value and best-response value per seat for the profile where each seat reads St[seat]; hv gets each hand's value
static void evaluate(float **St, double *ev, double *br, double **hv) {
    double **reach = fresh();
    #pragma omp parallel for schedule(dynamic)
    for (int p = 0; p < N; p++) { double **rc = fresh(); int m = nh[p]; double v[m], b[m], z[m], w1[m], w2[m]; combos(p, 0, rc, w1, w2, z);
        walk(0, p, rc, St, St, AVG, 0, v); walk(0, p, rc, St, St, BR, 0, b);
        double zs = 0, e = 0, bb = 0; for (int h = 0; h < m; h++) { zs += hw[p][h] * z[h]; e += hw[p][h] * v[h]; bb += hw[p][h] * b[h]; if (hv) hv[p][h] = z[h] > 0 ? v[h] / z[h] : 0; }
        ev[p] = e / zs; br[p] = bb / zs; for (int j = 0; j < N; j++) free(rc[j]); free(rc); }
    for (int j = 0; j < N; j++) free(reach[j]); free(reach);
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

// ---- exact card clashes by sampling: hero and one opponent keep whole ranges, the other seats get dealt hands ----
typedef struct { int hero, j; const int *hand; const char *ok; int mode, t, level; float **Rt, **St; double *Q1, *Q2; long *QN; signed char *pol; } Ctx;
enum { P_AVG, P_TRAIN, P_BR };
static void pterm(const Node *n, const Ctx *c, const double *rj, double w, double *out) {
    int hero = c->hero, j = c->j, nhh = nh[hero]; double tot[nhh], lt[nhh], le[nhh];
    int sd = n->kind == 2 && (n->inmask >> hero & 1), jin = sd && (n->inmask >> j & 1);
    masses(hero, j, rj, tot, lt, le, jin);
    if (!sd) { double u = ((n->kind == 1 && (n->inmask >> hero & 1)) ? n->pot : 0) - n->inv[hero]; for (int h = 0; h < nhh; h++) out[h] = c->ok[h] ? w * u * tot[h] : 0; return; }
    int m = 0, tc = 0; for (int k = 0; k < N; k++) if (k != hero && k != j && (n->inmask >> k & 1)) { int s = hs[k][c->hand[k]]; if (s > m) { m = s; tc = 1; } else if (s == m) tc++; }
    double pot = n->pot, inv = n->inv[hero];
    for (int h = 0; h < nhh; h++) { if (!c->ok[h]) { out[h] = 0; continue; } int s = hs[hero][h]; double x;
        if (s < m) x = -inv * tot[h];
        else { int t = s == m ? tc : 0; x = jin ? pot / (1 + t) * lt[h] + pot / (2 + t) * (le[h] - lt[h]) - inv * tot[h] : (pot / (1 + t) - inv) * tot[h]; }
        out[h] = w * x; }
}
static void pwalk(int id, const Ctx *c, double *rj, double *rh, double w, int below, double *out) {
    const Node *n = &nodes[id]; int hero = c->hero, nhh = nh[hero];
    if (n->kind) { pterm(n, c, rj, w, out); return; }
    if (c->mode == P_BR && c->level && !below && n->height[hero] < c->level) { for (int h = 0; h < nhh; h++) out[h] = 0; return; }
    int p = n->player, na = n->na;
    float **tab = c->mode == P_TRAIN ? c->Rt : c->St;
    if (p != hero && p != c->j) { const float *x = tab[p] + n->off + (long)c->hand[p] * na; double sg[MAXA], tot = 0, v[nhh];
        for (int a = 0; a < na; a++) { sg[a] = x[a] > 0 ? x[a] : 0; tot += sg[a]; } for (int h = 0; h < nhh; h++) out[h] = 0;
        for (int a = 0; a < na; a++) { double pr = tot > 0 ? sg[a] / tot : 1.0 / na; if (pr <= 0) continue; pwalk(n->child[a], c, rj, rh, w * pr, below, v); for (int h = 0; h < nhh; h++) out[h] += v[h]; }
        return; }
    int m = nh[p]; double *sg = malloc(sizeof(double) * na * m); strat(n, tab[p], sg);
    if (p == c->j) { double *nr = malloc(sizeof(double) * m), v[nhh]; for (int h = 0; h < nhh; h++) out[h] = 0;
        for (int a = 0; a < na; a++) { int any = 0; for (int h = 0; h < m; h++) { nr[h] = rj[h] * sg[a * m + h]; if (nr[h] > 0) any = 1; } if (!any) continue;
            pwalk(n->child[a], c, nr, rh, w, below, v); for (int h = 0; h < nhh; h++) out[h] += v[h]; }
        free(nr); free(sg); return; }
    double *va = malloc(sizeof(double) * na * nhh), *nr = c->mode == P_TRAIN ? malloc(sizeof(double) * nhh) : 0;
    int here = c->mode == P_BR && c->level && n->height[hero] == c->level;
    for (int a = 0; a < na; a++) { if (nr) for (int h = 0; h < nhh; h++) nr[h] = rh[h] * sg[a * nhh + h]; pwalk(n->child[a], c, rj, nr ? nr : rh, w, below || here, va + a * nhh); }
    for (int h = 0; h < nhh; h++) { double x = 0; for (int a = 0; a < na; a++) x += sg[a * nhh + h] * va[a * nhh + h]; out[h] = x; }
    if (c->mode == P_BR) {
        if (here) { for (int h = 0; h < nhh; h++) if (c->ok[h]) { long o = n->off + (long)h * na; c->QN[o]++; for (int a = 0; a < na; a++) { double d = va[a * nhh + h] - out[h]; c->Q1[o + a] += d; c->Q2[o + a] += d * d; } } }
        else for (int h = 0; h < nhh; h++) { signed char b = c->pol[n->off + (long)h * na]; if (b >= 0) out[h] = va[b * nhh + h]; }
    } else if (c->mode == P_TRAIN) { float *R = c->Rt[p] + n->off, *S = c->St[p] + n->off;
        for (int h = 0; h < nhh; h++) if (c->ok[h]) for (int a = 0; a < na; a++) { R[(long)h * na + a] += va[a * nhh + h] - out[h]; S[(long)h * na + a] += c->t * rh[h] * sg[a * nhh + h]; } }
    free(sg); free(va); if (nr) free(nr);
}
// deal hands to every seat but hero and j; returns the cards used
static uint64_t deal_others(Rng *r, int hero, int j, int *hand) {
    for (;;) { uint64_t used = 0; int good = 1;
        for (int p = 0; p < N && good; p++) { if (p == hero || p == j) continue; int h = (int)(unit(r) * nh[p]); uint64_t mk = (1ULL << hc[p][h][0]) | (1ULL << hc[p][h][1]); if (used & mk) good = 0; used |= mk; hand[p] = h; }
        if (good) return used; }
}
static void setup(int hero, int j, uint64_t used, char *ok, double *rj, double *rh) {
    for (int h = 0; h < nh[hero]; h++) { ok[h] = !(used & ((1ULL << hc[hero][h][0]) | (1ULL << hc[hero][h][1]))); rh[h] = ok[h] ? hw[hero][h] : 0; }
    for (int h = 0; h < nh[j]; h++) rj[h] = (used & ((1ULL << hc[j][h][0]) | (1ULL << hc[j][h][1]))) ? 0 : hw[j][h];
}
static int ENUM = 0;
// s-th combination of hands for the seats other than hero and j (in seat order); returns 0 when the hands clash
static long enum_count(int hero, int j) { long c = 1; for (int p = 0; p < N; p++) if (p != hero && p != j) c *= nh[p]; return c; }
static int enum_deal(long s, int hero, int j, int *hand, uint64_t *used) { uint64_t u = 0;
    for (int p = 0; p < N; p++) { if (p == hero || p == j) continue; int h = s % nh[p]; s /= nh[p]; uint64_t mk = (1ULL << hc[p][h][0]) | (1ULL << hc[p][h][1]); if (u & mk) return 0; u |= mk; hand[p] = h; } *used = u; return 1; }
// true values and a floor on each seat's best-response gain for the profile St; M samples per pass
static void ptrue(float **St, long M, uint64_t seed, double *ev, double *gain, double **hv, double zcut) {
    #pragma omp parallel for schedule(dynamic)
    for (int hero = 0; hero < N; hero++) { int nhh = nh[hero]; Rng r = { (seed + hero * 7919 + 3) * 0x9E3779B97F4A7C15ULL | 1 };
        double *Q1 = calloc(total, sizeof(double)), *Q2 = calloc(total, sizeof(double)); long *QN = calloc(total, sizeof(long)); signed char *pol = malloc(total); memset(pol, -1, total);
        int hand[MAXN]; char ok[nhh]; double rh[nhh], out[nhh], tot[nhh]; int H = nodes[0].height[hero];
        Ctx c = { hero, 0, hand, ok, P_BR, 0, 0, 0, St, Q1, Q2, QN, pol };
        for (int L = 1; L <= H; L++) { c.level = L;
            long MM = ENUM ? enum_count(hero, (hero + 1) % N) : M;
            for (long s = 0; s < MM; s++) { int j = ENUM ? (hero + 1) % N : (hero + 1 + (int)(unit(&r) * (N - 1))) % N; c.j = j; double rj[nh[j]]; uint64_t used; if (ENUM) { if (!enum_deal(s, hero, j, hand, &used)) continue; } else used = deal_others(&r, hero, j, hand); setup(hero, j, used, ok, rj, rh); pwalk(0, &c, rj, rh, 1.0, 0, out); }
            for (int i = 0; i < nn; i++) { Node *n = &nodes[i]; if (n->kind || n->player != hero || n->height[hero] != L) continue;
                for (int h = 0; h < nhh; h++) { long o = n->off + (long)h * n->na; long cnt = QN[o]; if (cnt < (ENUM ? 1 : 30)) continue; int b = -1; double bz = ENUM ? 0 : zcut;
                    for (int a = 0; a < n->na; a++) { double mu = Q1[o + a] / cnt, var = Q2[o + a] / cnt - mu * mu; double z = var > 1e-12 * mu * mu ? mu / sqrt(var / cnt) : (mu > 0 ? 1e9 : 0); if (ENUM) z = mu; if (mu > 0 && z > bz) { bz = z; b = a; } } pol[o] = b; } } }
        double num = 0, den = 0, g = 0; double *hn = calloc(nhh, sizeof(double)), *hd = calloc(nhh, sizeof(double)); double o2[nhh];
        long MM = ENUM ? enum_count(hero, (hero + 1) % N) : M;
        for (long s = 0; s < MM; s++) { int j = ENUM ? (hero + 1) % N : (hero + 1 + (int)(unit(&r) * (N - 1))) % N; c.j = j; double rj[nh[j]]; uint64_t used; if (ENUM) { if (!enum_deal(s, hero, j, hand, &used)) continue; } else used = deal_others(&r, hero, j, hand); setup(hero, j, used, ok, rj, rh);
            c.mode = P_AVG; c.level = 0; pwalk(0, &c, rj, rh, 1.0, 0, out); c.mode = P_BR; pwalk(0, &c, rj, rh, 1.0, 0, o2); masses(hero, j, rj, tot, 0, 0, 0);
            for (int h = 0; h < nhh; h++) if (ok[h]) { num += hw[hero][h] * out[h]; den += hw[hero][h] * tot[h]; g += hw[hero][h] * (o2[h] - out[h]); hn[h] += out[h]; hd[h] += tot[h]; } }
        ev[hero] = num / den; gain[hero] = g / den; if (hv) for (int h = 0; h < nhh; h++) hv[hero][h] = hd[h] > 0 ? hn[h] / hd[h] : 0;
        free(Q1); free(Q2); free(QN); free(pol); free(hn); free(hd); }
}
// refine a solution on the true game: sampled iterations, plain regret matching, later steps weigh more in the average
static void ptrain(float *R, float *S, int from, int to, uint64_t seed) {
    float *Rt[MAXN], *St[MAXN]; for (int p = 0; p < N; p++) { Rt[p] = R; St[p] = S; }
    #pragma omp parallel
    { Rng r = { (seed + 31 * (omp_get_thread_num() + 1)) * 0xD1B54A32D192ED03ULL | 1 }; int hand[MAXN];
      #pragma omp for schedule(static)
      for (int it = from; it < to; it++) for (int hero = 0; hero < N; hero++) { int nhh = nh[hero]; char ok[nhh]; double rh[nhh], out[nhh]; int j = (hero + 1 + (int)(unit(&r) * (N - 1))) % N; double rj[nh[j]];
          Ctx c = { hero, j, hand, ok, P_TRAIN, it - from + 1, 0, Rt, St, 0, 0, 0, 0 }; uint64_t used = deal_others(&r, hero, j, hand); setup(hero, j, used, ok, rj, rh); pwalk(0, &c, rj, rh, 1.0, 0, out); } }
}
int main(int argc, char **argv) {
    if (argc < 3) { fprintf(stderr, "nvec spot steps [runs] [pull] [raises]\n"); return 1; }
    FILE *f = fopen(argv[1], "r"); int steps = atoi(argv[2]); int runs = argc > 3 ? atoi(argv[3]) : 2; PULL = argc > 4 ? atof(argv[4]) : 0; KR = argc > 5 ? atoi(argv[5]) : 1;
    if (getenv("NV_MF")) MF = atof(getenv("NV_MF")); if (fscanf(f, "%d %lf %lf", &N, &P0, &STK) != 3) return 1; for (int i = 0; i < 5; i++) if (fscanf(f, "%d", &board[i]) != 1) return 1;
    for (int p = 0; p < N; p++) { if (fscanf(f, "%d", &nh[p]) != 1) return 1; hc[p] = malloc(nh[p] * sizeof(int[2])); hw[p] = malloc(nh[p] * sizeof(float)); hs[p] = malloc(nh[p] * sizeof(int));
        for (int h = 0; h < nh[p]; h++) { if (fscanf(f, "%d %d %f", &hc[p][h][0], &hc[p][h][1], &hw[p][h]) != 3) return 1; int c[7] = { board[0], board[1], board[2], board[3], board[4], hc[p][h][0], hc[p][h][1] }; hs[p][h] = eval7(c) + 1; } }
    float inv0[MAXN] = {0}; build((1 << N) - 1, (1 << N) - 1, 0, 0, inv0, 0); tables(); pair_tables(); if (getenv("NV_NOPAIR")) PAIR = 0;
    int dec = 0, ends = 0; for (int i = 0; i < nn; i++) { if (nodes[i].kind == 0) dec++; else if (nodes[i].kind == 2) ends++; }
    if (getenv("NV_FEAT")) { // per seat and hand: showdown share if everyone checks, mean and least share of an opponent's range beaten, tie share, strength percentile
        int *alls = malloc(1326 * sizeof(int)); int na = 0; for (int x = 0; x < 52; x++) for (int y = x + 1; y < 52; y++) { int bad = 0; for (int i = 0; i < 5; i++) if (board[i] == x || board[i] == y) bad = 1; if (bad) continue; int c[7] = { board[0], board[1], board[2], board[3], board[4], x, y }; alls[na++] = eval7(c) + 1; }
        FILE *o = fopen(getenv("NV_FEAT"), "w"); double **reach = fresh();
        for (int p = 0; p < N; p++) { int m = nh[p]; double win[m], lev[m], any[m], tot[m], lt[m], le[m], mb[m], nb[m], tb[m]; combos(p, (1 << N) - 1, reach, win, lev, any);
            for (int h = 0; h < m; h++) { mb[h] = 0; nb[h] = 1; tb[h] = 0; }
            for (int j = 0; j < N; j++) { if (j == p) continue; masses(p, j, reach[j], tot, lt, le, 1); for (int h = 0; h < m; h++) { double b = tot[h] > 0 ? lt[h] / tot[h] : 0, t = tot[h] > 0 ? (le[h] - lt[h]) / tot[h] : 0; mb[h] += b / (N - 1); if (b < nb[h]) nb[h] = b; tb[h] += t / (N - 1); } }
            for (int h = 0; h < m; h++) { int below = 0; for (int i = 0; i < na; i++) if (alls[i] < hs[p][h]) below++; fprintf(o, "%.5f %.5f %.5f %.5f %.5f ", any[h] > 0 ? (win[h] + 0.5 * (lev[h] - win[h])) / any[h] : 0, mb[h], nb[h], tb[h], (double)below / na); }
            fprintf(o, "\n"); }
        fclose(o); return 0; }
    printf("players %d | decisions %d | showdowns %d | memory %.0f MB per run | pull %.3f | raises %d\n", N, dec, ends, total * 8.0 / 1e6, PULL, KR);
    float *S[8]; double evs[8][MAXN], gains[8]; double *hv[8][MAXN];
    for (int k = 0; k < runs; k++) {
        float *R = malloc(total * sizeof(float)); S[k] = calloc(total, sizeof(float)); uint64_t s = 88172645463325252ULL * (k + 1);
        for (long i = 0; i < total; i++) { s ^= s << 13; s ^= s >> 7; s ^= s << 17; R[i] = k >= 2 ? (float)(((s >> 11) * (1.0 / 9007199254740992.0) * 2 - 1) * 0.5 * P0 * 100) : 0; }
        float *Rt[MAXN], *St[MAXN]; for (int p = 0; p < N; p++) { Rt[p] = R; St[p] = S[k]; hv[k][p] = malloc(nh[p] * sizeof(double)); }
        double t0 = omp_get_wtime(); double ev[MAXN], br[MAXN];
        int sw = getenv("NV_SWITCH") ? atoi(getenv("NV_SWITCH")) : 0; int pair0 = PAIR;
        for (int t = 1; t <= steps; t++) { PAIR = (t <= sw) ? 0 : pair0;
            for (int q = 0; q < N; q++) { int hero = k == 1 ? N - 1 - q : q; double **reach = fresh(); double out[nh[hero]]; walk(0, hero, reach, Rt, St, TRAIN, t, out); for (int j = 0; j < N; j++) free(reach[j]); free(reach); }
            if (!getenv("NV_QUIET") && (t == steps / 4 || t == steps / 2)) { evaluate(St, ev, br, 0); double g = 0; for (int p = 0; p < N; p++) if (br[p] - ev[p] > g) g = br[p] - ev[p]; if (!getenv("NV_QUIET")) printf("  run %d step %d: %.3f%% (%.0f s)\n", k, t, g / P0 * 100, omp_get_wtime() - t0); fflush(stdout); }
        }
        PAIR = pair0; double secs = omp_get_wtime() - t0;
        evaluate(St, evs[k], br, hv[k]); gains[k] = 0; double sum = 0; for (int p = 0; p < N; p++) { if (br[p] - evs[k][p] > gains[k]) gains[k] = br[p] - evs[k][p]; sum += evs[k][p]; }
        printf("run %d | %d steps in %.0f s (%.3f s a step) | values", k, steps, secs, secs / steps); for (int p = 0; p < N; p++) printf(" %.3f", evs[k][p] / P0 * 100);
        printf(" (%% of pot, sum %.2f) | most one seat gains alone %.3f%%\n", sum / P0 * 100, gains[k] / P0 * 100); fflush(stdout);
        if (k == 0 && getenv("NV_OUT")) { FILE *o = fopen(getenv("NV_OUT"), "w"); fprintf(o, "%.5f\n", gains[k] / P0); for (int p = 0; p < N; p++) { fprintf(o, "%.6f", evs[k][p] / P0); for (int h = 0; h < nh[p]; h++) fprintf(o, " %.5f", hv[k][p][h] / P0); fprintf(o, "\n"); } fclose(o); }
        if (getenv("NV_TRUE")) { long M = atol(getenv("NV_TRUE")); ENUM = getenv("NV_ENUM") != 0; double tev[MAXN], tg[MAXN]; double t1 = omp_get_wtime(); for (int p = 0; p < N; p++) heights(0, p);
            ptrue(St, M, 17, tev, tg, 0, 3.0); double mg = 0, sx = 0; printf("  true game, shortcut solution: values"); for (int p = 0; p < N; p++) { printf(" %.3f", tev[p] / P0 * 100); sx += tev[p]; if (tg[p] > mg) mg = tg[p]; }
            printf(" (sum %.2f) | one seat can gain at least %.3f%% (%.0f s)\n", sx / P0 * 100, mg / P0 * 100, omp_get_wtime() - t1); fflush(stdout);
            int rs = getenv("NV_REFINE") ? atoi(getenv("NV_REFINE")) : 0;
            if (rs) { /* regrets from the shortcut are in pot-mass units of the same kind; restart the average */ memset(S[k], 0, total * sizeof(float)); int done = 0;
                { double mass[MAXN], allm = 1; for (int p = 0; p < N; p++) { mass[p] = 0; for (int h = 0; h < nh[p]; h++) mass[p] += hw[p][h]; allm *= mass[p]; }
                  for (int i = 0; i < nn; i++) { Node *n = &nodes[i]; if (n->kind) continue; double sc = 1.0 / pow(allm / mass[n->player], (N - 2.0) / (N - 1.0)); for (long x = 0; x < (long)nh[n->player] * n->na; x++) R[n->off + x] *= sc; } }
                for (int stage = 0; stage < 3; stage++) { int to = rs * (stage + 1) / 3; t1 = omp_get_wtime(); ptrain(R, S[k], done, to, 5 + k); double tt = omp_get_wtime() - t1; done = to;
                    ptrue(St, M, 23 + stage, tev, tg, 0, 3.0); mg = 0; sx = 0; printf("  true game after %d sampled steps (%.0f s):", to, tt); for (int p = 0; p < N; p++) { printf(" %.3f", tev[p] / P0 * 100); sx += tev[p]; if (tg[p] > mg) mg = tg[p]; }
                    printf(" (sum %.2f) | one seat can gain at least %.3f%%\n", sx / P0 * 100, mg / P0 * 100); fflush(stdout); } } }
        free(R);
        if (k == 0 && getenv("NV_EXACT")) { long M = atol(getenv("NV_EXACT")); double evx[MAXN]; double *hx[MAXN]; for (int p = 0; p < N; p++) hx[p] = malloc(nh[p] * sizeof(double));
            profile(St, M, 4242, evx, hx); printf("same strategies, every card clash counted (%ld sampled deals): values", M); double sx = 0; for (int p = 0; p < N; p++) { printf(" %.3f", evx[p] / P0 * 100); sx += evx[p]; } printf(" (sum %.2f)\n", sx / P0 * 100);
            double f = sum / sx, e1 = 0, e2 = 0, e3 = 0; for (int p = 0; p < N; p++) { double a1 = 0, a2 = 0, a3 = 0, off = (evs[k][p] - evx[p]); for (int h = 0; h < nh[p]; h++) { a1 += fabs(hv[k][p][h] - hx[p][h]); a2 += fabs(hv[k][p][h] / f - hx[p][h]); a3 += fabs(hv[k][p][h] - off - hx[p][h]); } e1 += a1 / nh[p] / N; e2 += a2 / nh[p] / N; e3 += a3 / nh[p] / N; }
            printf("a hand's value, shortcut against exact: %.3f%% of the pot as it comes, %.3f%% after scaling the total to the pot, %.3f%% after shifting each seat\n", e1 / P0 * 100, e2 / P0 * 100, e3 / P0 * 100); fflush(stdout); }
    }
    for (int k = 1; k < runs; k++) {
        double sp = 0, hm = 0, hx = 0; for (int p = 0; p < N; p++) { double d = fabs(evs[k][p] - evs[0][p]) / P0 * 100; if (d > sp) sp = d; double m = 0, w = 0; for (int h = 0; h < nh[p]; h++) { double x = fabs(hv[k][p][h] - hv[0][p][h]) / P0 * 100; m += hw[p][h] * x; w += hw[p][h]; if (x > hx) hx = x; } hm += m / w / N; }
        double wg = 0; int nm = 0, wm = 0;
        for (int m = 1; m < (1 << N) - 1; m++) { float *T[MAXN]; for (int p = 0; p < N; p++) T[p] = (m >> p & 1) ? S[k] : S[0]; double ev[MAXN], br[MAXN]; evaluate(T, ev, br, 0);
            for (int p = 0; p < N; p++) if (br[p] - ev[p] > wg) { wg = br[p] - ev[p]; wm = m; } nm++; }
        printf("run %d against run 0 | a seat's value differs by at most %.3f%% | a hand's value: average %.3f%%, worst %.3f%% | seats mixed (%d mixes): most one seat gains %.3f%% (mix %d)\n", k, sp, hm, hx, nm, wg / P0 * 100, wm); fflush(stdout);
    }
    return 0;
}
