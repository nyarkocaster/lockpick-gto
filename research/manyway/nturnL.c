// Turn-and-river solver for 2 to 6 players (equal stacks), and the same turn solved alone with a
// value network standing in for the river. Experiment code for the theory chat.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
#include <omp.h>
#define MAXN 6
#define MAXA 5
typedef struct { int kind, player, na, child[MAXA], inmask, street; float inv[MAXN]; float pot, base; long off, blk; } Node;
static int N; static double P0, STK; static int board[5];
static int nh[MAXN]; static int (*hc[MAXN])[2]; static float *hw[MAXN]; static int *hs[MAXN];
static Node *nodes; static int nn = 0, cap = 0; static long total = 0;
static double BETS[2] = {0.33, 0.75}; static int NB = 2, KR = 1, TNB = 2, TKR = 1; static double RAISE = 0.6;
static int NR, rcard[52];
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

// ---- one set of showdown tables per river card (index NR = the turn, where strength is not used) ----
typedef struct { int *hs[MAXN], *ord[MAXN], *cstart[MAXN], *clist[MAXN], *LT[MAXN][MAXN], *LE[MAXN][MAXN], *CLT[MAXN][MAXN][2], *CLE[MAXN][MAXN][2], *SAME[MAXN][MAXN], *SJK[MAXN][MAXN]; short *CPL[MAXN][MAXN], *CPE[MAXN][MAXN]; float *pct[MAXN]; } Bd;
static Bd BD[53]; static float *PCT[MAXN];
static void save_board(int k) { Bd *b = &BD[k]; for (int i = 0; i < N; i++) { b->hs[i] = hs[i]; b->ord[i] = ord[i]; b->cstart[i] = cstart[i]; b->clist[i] = clist[i]; b->pct[i] = PCT[i];
    for (int j = 0; j < N; j++) { b->LT[i][j] = LT[i][j]; b->LE[i][j] = LE[i][j]; b->SAME[i][j] = SAME[i][j]; b->SJK[i][j] = SJK[i][j]; b->CPL[i][j] = CPL[i][j]; b->CPE[i][j] = CPE[i][j]; for (int e = 0; e < 2; e++) { b->CLT[i][j][e] = CLT[i][j][e]; b->CLE[i][j][e] = CLE[i][j][e]; } } } }
static void use_board(int k) { Bd *b = &BD[k]; for (int i = 0; i < N; i++) { hs[i] = b->hs[i]; ord[i] = b->ord[i]; cstart[i] = b->cstart[i]; clist[i] = b->clist[i]; PCT[i] = b->pct[i];
    for (int j = 0; j < N; j++) { LT[i][j] = b->LT[i][j]; LE[i][j] = b->LE[i][j]; SAME[i][j] = b->SAME[i][j]; SJK[i][j] = b->SJK[i][j]; CPL[i][j] = b->CPL[i][j]; CPE[i][j] = b->CPE[i][j]; for (int e = 0; e < 2; e++) { CLT[i][j][e] = b->CLT[i][j][e]; CLE[i][j][e] = b->CLE[i][j][e]; } } } }
static void make_boards(void) {
    for (int k = 0; k <= NR; k++) { int alls[1326], na = 0;
        if (k < NR) { board[4] = rcard[k]; for (int x = 0; x < 52; x++) for (int y = x + 1; y < 52; y++) { int bad = 0; for (int i = 0; i < 5; i++) if (board[i] == x || board[i] == y) bad = 1; if (bad) continue; int c[7] = { board[0], board[1], board[2], board[3], board[4], x, y }; alls[na++] = eval7(c) + 1; } }
        for (int p = 0; p < N; p++) { hs[p] = malloc(nh[p] * sizeof(int)); PCT[p] = malloc(nh[p] * sizeof(float));
            for (int h = 0; h < nh[p]; h++) { if (k == NR) { hs[p][h] = 1; PCT[p][h] = 0; continue; } int c[7] = { board[0], board[1], board[2], board[3], board[4], hc[p][h][0], hc[p][h][1] }; int blocked = c[5] == board[4] || c[6] == board[4];
                hs[p][h] = blocked ? 1 : eval7(c) + 1; int below = 0; for (int i = 0; i < na; i++) if (alls[i] < hs[p][h]) below++; PCT[p][h] = (float)below / na; } }
        tables(); pair_tables(); save_board(k); }
    use_board(NR);
}
// ---- tree ----
static int newnode(void) { if (nn == cap) { cap = cap ? cap * 2 : 4096; nodes = realloc(nodes, cap * sizeof(Node)); } memset(&nodes[nn], 0, sizeof(Node)); return nn++; }
static int LIGHT = 0; static long RBASE = 1L << 27, rtot = 0, rmax = 0;   // LIGHT: river tables live in one scratch area reused for every river start and card
static float **CV = 0, **CB = 0;   // LIGHT: per river start and seat, the value and best-response value handed back to the turn
static int build(int street, int inmask, int pend, int cur, int raises, const float *inv, double level, double base) {
    int id = newnode(); Node nd; memset(&nd, 0, sizeof nd); nd.inmask = inmask; nd.street = street; nd.base = base; memcpy(nd.inv, inv, sizeof nd.inv);
    double pot = P0; for (int p = 0; p < N; p++) pot += inv[p]; nd.pot = pot;
    if (__builtin_popcount(inmask) == 1) { nd.kind = 1; nodes[id] = nd; return id; }
    if (!pend) {
        if (street == 1) { nd.kind = 2; nodes[id] = nd; return id; }
        nd.kind = 3; nd.na = 1; nd.base = level; rtot = 0; int c = build(1, inmask, level >= STK - 1e-6 ? 0 : inmask, 0, 0, inv, level, level); nd.child[0] = c; nodes[id] = nd; return id; }
    int p = cur; while (!(pend >> p & 1)) p = (p + 1) % N; int nxt = (p + 1) % N;
    nd.kind = 0; nd.player = p; float iv[MAXN]; int na = 0; int nb = street == 0 ? TNB : NB;
    if (level <= base + 1e-9) {
        nd.child[na++] = build(street, inmask, pend & ~(1 << p), nxt, raises, inv, level, base);
        double last = -1;
        for (int b = 0; b <= nb; b++) { double to = b < nb ? base + BETS[nb == 1 ? 1 : b] * pot : STK; if (to > STK) to = STK; if (b == nb && STK - base > 1.0 * pot) continue; if (to <= last + 1e-9) continue; last = to;
            memcpy(iv, inv, sizeof iv); iv[p] = to; nd.child[na++] = build(street, inmask, inmask & ~(1 << p), nxt, 0, iv, to, base); }
    } else {
        nd.child[na++] = build(street, inmask & ~(1 << p), pend & ~(1 << p), nxt, raises, inv, level, base);
        memcpy(iv, inv, sizeof iv); iv[p] = level; nd.child[na++] = build(street, inmask, pend & ~(1 << p), nxt, raises, iv, level, base);
        if (raises < (street == 0 ? TKR : KR) && level < STK - 1e-9) { double to = level + RAISE * (pot + level - inv[p]); if (to > STK || STK - to < 0.2 * to) to = STK;
            memcpy(iv, inv, sizeof iv); iv[p] = to; nd.child[na++] = build(street, inmask, inmask & ~(1 << p), nxt, raises + 1, iv, to, base); }
    }
    nd.na = na; nd.blk = (long)nh[p] * na;
    if (LIGHT && street == 1) { nd.off = RBASE + rtot; rtot += nd.blk; if (rtot > rmax) rmax = rtot; }
    else { nd.off = total; total += nd.blk * (street == 1 ? NR : 1); }
    nodes[id] = nd; return id;
}
static void term(const Node *n, int hero, double **reach, double *out) {
    int nhh = nh[hero]; double win[nhh], lev[nhh], any[nhh];
    int sd = n->kind == 2 && (n->inmask >> hero & 1);
    combos(hero, sd ? n->inmask : 0, reach, win, lev, any);
    if (sd) for (int h = 0; h < nhh; h++) out[h] = n->pot * (win[h] + 0.5 * (lev[h] - win[h])) - n->inv[hero] * any[h];
    else { double u = ((n->kind == 1 && (n->inmask >> hero & 1)) ? n->pot : 0) - n->inv[hero]; for (int h = 0; h < nhh; h++) out[h] = any[h] * u; }
}
// ---- the network (weights written by train2.py) ----
#define NBIN 40
#define NF 33
static int HH = 64; static float *We1, *Be1, *We2, *Be2, *Wc1, *Bc1, *Wc2, *Bc2, *Wh1, *Bh1, *Wh2, *Bh2, *Wh3, *Bh3; static int NET = 0;
static float *rd(FILE *f, long n) { float *x = malloc(n * sizeof(float)); if (fread(x, sizeof(float), n, f) != (size_t)n) { fprintf(stderr, "short weight file\n"); exit(1); } return x; }
static int E1 = 96, EE = 64, C1 = 128, CC = 64;
static void load_net(const char *path) { FILE *f = fopen(path, "rb"); if (!f) { fprintf(stderr, "no weights\n"); exit(1); }
    if (getenv("DIMS")) sscanf(getenv("DIMS"), "%d,%d,%d,%d", &E1, &EE, &C1, &CC);
    We1 = rd(f, 43 * E1); Be1 = rd(f, E1); We2 = rd(f, E1 * EE); Be2 = rd(f, EE); Wc1 = rd(f, (3 * EE + 4) * C1); Bc1 = rd(f, C1); Wc2 = rd(f, C1 * CC); Bc2 = rd(f, CC);
    Wh1 = rd(f, (long)(NF + CC) * HH); Bh1 = rd(f, HH); Wh2 = rd(f, (long)HH * HH); Bh2 = rd(f, HH); Wh3 = rd(f, HH); Bh3 = rd(f, 1); fclose(f); NET = 1; }
static void lin(const float *x, int ni, const float *w, const float *b, int no, float *y, int relu) { for (int o = 0; o < no; o++) y[o] = b[o]; for (int i = 0; i < ni; i++) { float xi = x[i]; if (xi == 0) continue; const float *wr = w + (long)i * no; for (int o = 0; o < no; o++) y[o] += xi * wr[o]; } if (relu) for (int o = 0; o < no; o++) if (y[o] < 0) y[o] = 0; }
static int LEAFMODE = 0;   // 1 = network, 2 = showdown share alone
// value of every hero hand at the start of the river, for each river card, from the network
static double *LEAFA = 0;
static float **DELTA = 0; static int CAPTURE = 0; static double DAMP = 1.0; // per river start and seat: measured correction to the leaf value, per unit of opposing range
// what the network is told about one river start: a description of each seat still in, and six numbers per hero hand
typedef struct { int ni, hi; float spr; float seatv[MAXN][43]; double rmaxh; } Desc;
// relative rank: where a hand strength sits among all the hands in play (every seat's range pooled, each seat counted equally), 0 = weakest, 1 = strongest
typedef struct { int s; double w; } UE; static int ue_cmp(const void *a, const void *b) { int x = ((const UE *)a)->s, y = ((const UE *)b)->s; return x < y ? -1 : x > y; }
static int *US = 0, UN = 0; static double *UB = 0, *UQ = 0, UTOT = 0;
static double urank(int s) { int lo = 0, hi = UN; while (lo < hi) { int md = (lo + hi) / 2; if (US[md] < s) lo = md + 1; else hi = md; } if (UTOT <= 0) return 0.5; if (lo < UN && US[lo] == s) return (UB[lo] + 0.5 * UQ[lo]) / UTOT; return (lo < UN ? UB[lo] : UTOT) / UTOT; }
static void describe(const Node *n, int hero, double **r2, Desc *d, double *win, double *lev, double *any, float (*f6)[NF]) {
    int nhh = nh[hero]; int ins[MAXN], ni = 0, hi = -1; for (int p = 0; p < N; p++) if (n->inmask >> p & 1) { if (p == hero) hi = ni; ins[ni++] = p; }
    d->ni = ni; d->hi = hi; d->spr = (float)log(fmin(fmax((STK - n->base) / n->pot, 0.05), 20.0)); d->rmaxh = 0;
    combos(hero, n->inmask, r2, win, lev, any);
    { int tn = 0; for (int a = 0; a < ni; a++) tn += nh[ins[a]]; UE *pe = malloc((tn + 1) * sizeof(UE)); int k = 0;
      for (int a = 0; a < ni; a++) { int p = ins[a]; double T = 0; for (int h = 0; h < nh[p]; h++) T += r2[p][h]; if (T <= 0) continue; for (int h = 0; h < nh[p]; h++) if (r2[p][h] > 0) { pe[k].s = hs[p][h]; pe[k].w = r2[p][h] / T / ni; k++; } }
      qsort(pe, k, sizeof(UE), ue_cmp); free(US); free(UB); free(UQ); US = malloc((k + 1) * sizeof(int)); UB = malloc((k + 1) * sizeof(double)); UQ = malloc((k + 1) * sizeof(double)); UN = 0; double cum = 0;
      for (int i = 0; i < k; ) { int j = i; double e = 0; while (j < k && pe[j].s == pe[i].s) e += pe[j++].w; US[UN] = pe[i].s; UB[UN] = cum; UQ[UN] = e; UN++; cum += e; i = j; } UTOT = cum; free(pe); }
    for (int a = 0; a < ni; a++) { int p = ins[a]; double mx = 0, tot = 0; for (int h = 0; h < nh[p]; h++) if (r2[p][h] > mx) mx = r2[p][h]; if (p == hero) d->rmaxh = mx;
        float *sv = d->seatv[a]; for (int b = 0; b < 43; b++) sv[b] = 0;
        if (mx > 0) for (int h = 0; h < nh[p]; h++) { double w = r2[p][h] / mx; if (w <= 0) continue; int b = (int)(urank(hs[p][h]) * NBIN); if (b >= NBIN) b = NBIN - 1; sv[b] += w; tot += w; }
        if (tot > 0) for (int b = 0; b < NBIN; b++) sv[b] /= tot;
        sv[40] = a / 5.0f; sv[41] = (ni - 1 - a) / 5.0f; sv[42] = (float)log(tot / 300.0 + 1e-3); }
    double mb[nhh], lb[nhh], tb[nhh], tot[nhh], lt[nhh], le[nhh]; for (int h = 0; h < nhh; h++) { mb[h] = 0; lb[h] = 1; tb[h] = 0; }
    for (int a = 0; a < ni; a++) { int j = ins[a]; if (j == hero) continue; masses(hero, j, r2[j], tot, lt, le, 1);
        for (int h = 0; h < nhh; h++) { double b = tot[h] > 0 ? lt[h] / tot[h] : 0, t = tot[h] > 0 ? (le[h] - lt[h]) / tot[h] : 0; mb[h] += b / (ni - 1); if (b < lb[h]) lb[h] = b; tb[h] += t / (ni - 1); } }
    for (int h = 0; h < nhh; h++) { f6[h][0] = any[h] > 0 ? (float)((win[h] + 0.5 * (lev[h] - win[h])) / any[h]) : 0; f6[h][1] = (float)mb[h]; f6[h][2] = (float)lb[h]; f6[h][3] = (float)tb[h]; f6[h][4] = PCT[hero][h];
        f6[h][5] = (float)fmin(fmax(d->rmaxh > 0 ? r2[hero][h] / d->rmaxh : 0, 0.25), 1.0); for (int i = 6; i < NF; i++) f6[h][i] = 0; }
    // blockers: the share of each opponent's strongest, middle and weakest third that the hero's two cards remove; and how much of each opponent sits just above and just below the hero's hand
    for (int a = 0; a < ni; a++) { int j = ins[a]; if (j == hero) continue; int m = nh[j]; double T = 0; for (int h = 0; h < m; h++) T += r2[j][h]; if (T <= 0) continue;
        double pre[m + 1]; pre[0] = 0; for (int k = 0; k < m; k++) pre[k + 1] = pre[k] + r2[j][ord[j][k]];
        double cb[3][52]; memset(cb, 0, sizeof cb); double tm[3] = {0, 0, 0};
        for (int k = 0; k < m; k++) { int hj = ord[j][k]; double w = r2[j][hj]; if (w <= 0) continue; double mid = (pre[k] + 0.5 * w) / T; int t = mid < 1.0 / 3 ? 0 : mid < 2.0 / 3 ? 1 : 2; tm[t] += w; cb[t][hc[j][hj][0]] += w; cb[t][hc[j][hj][1]] += w; }
        for (int h = 0; h < nhh; h++) { int c1 = hc[hero][h][0], c2 = hc[hero][h][1]; for (int t = 0; t < 3; t++) if (tm[t] > 0) f6[h][6 + t] += (float)((cb[t][c1] + cb[t][c2]) / tm[t] / (ni - 1));
            float hp = PCT[hero][h]; static const float edge[5] = {0.0f, 0.02f, 0.05f, 0.12f, 0.25f}; int ix[9];
            for (int e = -4; e <= 4; e++) { float x = hp + (e < 0 ? -edge[-e] : edge[e]); if (e < 0) x -= 1e-7f; int lo = 0, hi2 = m; while (lo < hi2) { int md = (lo + hi2) / 2; if (PCT[j][ord[j][md]] <= x) lo = md + 1; else hi2 = md; } ix[e + 4] = lo; }
            for (int b = 0; b < 4; b++) { f6[h][9 + b] += (float)((pre[ix[5 + b]] - pre[ix[4 + b]]) / T / (ni - 1)); f6[h][13 + b] += (float)((pre[ix[4 - b]] - pre[ix[3 - b]]) / T / (ni - 1)); } } }
    // where the hand sits in the hero's own range, and how much of that range is just above and just below it
    { int m = nhh; double T = 0; for (int h = 0; h < m; h++) T += r2[hero][h]; if (T > 0) { double pre[m + 1]; pre[0] = 0; for (int k = 0; k < m; k++) pre[k + 1] = pre[k] + r2[hero][ord[hero][k]];
        for (int h = 0; h < nhh; h++) { float hp = PCT[hero][h]; float xs[5] = { hp - 0.15f, hp - 0.05f, hp - 1e-7f, hp + 0.05f, hp + 0.15f }; int ix[6];
            for (int e = 0; e < 5; e++) { int lo = 0, hi2 = m; while (lo < hi2) { int md = (lo + hi2) / 2; if (PCT[hero][ord[hero][md]] <= xs[e]) lo = md + 1; else hi2 = md; } ix[e] = lo; }
            { int lo = 0, hi2 = m; while (lo < hi2) { int md = (lo + hi2) / 2; if (PCT[hero][ord[hero][md]] <= hp) lo = md + 1; else hi2 = md; } ix[5] = lo; }
            f6[h][17] = (float)(pre[ix[2]] / T); f6[h][18] = (float)((pre[ix[3]] - pre[ix[5]]) / T); f6[h][19] = (float)((pre[ix[4]] - pre[ix[3]]) / T); f6[h][20] = (float)((pre[ix[2]] - pre[ix[1]]) / T); f6[h][21] = (float)((pre[ix[1]] - pre[ix[0]]) / T); } } }
    // inputs 22..32: the hand's relative rank; how much of the opponents sits in bands just above and just below it on that scale; how much of what beats it, and of what it beats, its two cards remove
    { double *uh = malloc(nhh * sizeof(double)); for (int h = 0; h < nhh; h++) { uh[h] = urank(hs[hero][h]); f6[h][22] = (float)uh[h]; }
      for (int a = 0; a < ni; a++) { int j = ins[a]; if (j == hero) continue; int m = nh[j]; double T = 0; for (int h = 0; h < m; h++) T += r2[j][h]; if (T <= 0) continue;
        double *pre = malloc((m + 1) * sizeof(double)), *uj = malloc(m * sizeof(double)), *cp = calloc((size_t)52 * (m + 1), sizeof(double)); pre[0] = 0;
        for (int k = 0; k < m; k++) { int hj = ord[j][k]; double w = r2[j][hj]; pre[k + 1] = pre[k] + w; uj[k] = urank(hs[j][hj]); }
        for (int c = 0; c < 52; c++) { double *q = cp + (size_t)c * (m + 1); for (int k = 0; k < m; k++) { int hj = ord[j][k]; q[k + 1] = q[k] + ((hc[j][hj][0] == c || hc[j][hj][1] == c) ? r2[j][hj] : 0); } }
        static const double edge[5] = {0.0, 0.02, 0.05, 0.12, 0.25};
        for (int h = 0; h < nhh; h++) { int ix[10];
            for (int e = 0; e < 5; e++) { double xa = uh[h] + edge[e] + 1e-9, xb = uh[h] - edge[e] - 1e-9; int lo = 0, hi2 = m; while (lo < hi2) { int md = (lo + hi2) / 2; if (uj[md] <= xa) lo = md + 1; else hi2 = md; } ix[e] = lo; lo = 0; hi2 = m; while (lo < hi2) { int md = (lo + hi2) / 2; if (uj[md] < xb) lo = md + 1; else hi2 = md; } ix[5 + e] = lo; }
            for (int b = 0; b < 4; b++) { f6[h][23 + b] += (float)((pre[ix[b + 1]] - pre[ix[b]]) / T / (ni - 1)); f6[h][27 + b] += (float)((pre[ix[5 + b]] - pre[ix[6 + b]]) / T / (ni - 1)); }
            int c1 = hc[hero][h][0], c2 = hc[hero][h][1]; const double *q1 = cp + (size_t)c1 * (m + 1), *q2 = cp + (size_t)c2 * (m + 1);
            double ab = pre[m] - pre[ix[0]], be = pre[ix[5]];
            if (ab > 0) f6[h][31] += (float)(((q1[m] - q1[ix[0]]) + (q2[m] - q2[ix[0]])) / ab / (ni - 1)); if (be > 0) f6[h][32] += (float)((q1[ix[5]] + q2[ix[5]]) / be / (ni - 1)); }
        free(pre); free(uj); free(cp); }
      free(uh); }
}
static void leaf(const Node *n, int hero, double **reach, double *out) {
    int nhh = nh[hero]; double acc[nhh], aacc[nhh]; int cnt[nhh]; for (int h = 0; h < nhh; h++) { acc[h] = 0; cnt[h] = 0; aacc[h] = 0; }
    int showdown_only = STK - n->base <= 1e-6;
    double *r2[MAXN]; for (int p = 0; p < N; p++) r2[p] = malloc(nh[p] * sizeof(double));
    float (*f6)[NF] = malloc(nhh * sizeof(float[NF]));
    for (int k = 0; k < NR; k++) { int card = rcard[k]; use_board(k);
        for (int p = 0; p < N; p++) for (int h = 0; h < nh[p]; h++) r2[p][h] = (hc[p][h][0] == card || hc[p][h][1] == card) ? 0 : reach[p][h];
        double win[nhh], lev[nhh], any[nhh]; Desc d; describe(n, hero, r2, &d, win, lev, any, f6);
        int net = !showdown_only && LEAFMODE == 1 && !getenv("NT_NONET"); float cpart[HH];
        if (net) { float e[MAXN][EE], t1[E1], cx[3 * EE + 4], c1[C1], c[CC]; for (int a = 0; a < d.ni; a++) { lin(d.seatv[a], 43, We1, Be1, E1, t1, 1); lin(t1, E1, We2, Be2, EE, e[a], 1); }
            for (int i = 0; i < EE; i++) { cx[i] = e[d.hi][i]; float s = 0, m = -1e30f; for (int a = 0; a < d.ni; a++) if (a != d.hi) { s += e[a][i]; if (e[a][i] > m) m = e[a][i]; } cx[EE + i] = s; cx[2 * EE + i] = m; }
            cx[3 * EE] = d.seatv[d.hi][40]; cx[3 * EE + 1] = d.seatv[d.hi][41]; cx[3 * EE + 2] = d.spr; cx[3 * EE + 3] = (d.ni - 1) / 5.0f;
            lin(cx, 3 * EE + 4, Wc1, Bc1, C1, c1, 1); lin(c1, C1, Wc2, Bc2, CC, c, 1);
            for (int o = 0; o < HH; o++) cpart[o] = Bh1[o]; for (int i = 0; i < CC; i++) { const float *wr = Wh1 + (long)(NF + i) * HH; for (int o = 0; o < HH; o++) cpart[o] += c[i] * wr[o]; } }
        for (int h = 0; h < nhh; h++) { if (hc[hero][h][0] == card || hc[hero][h][1] == card) continue; cnt[h]++; if (any[h] <= 0) continue;
            double share = f6[h][0], diff = 0;
            if (net) { float a1[HH], a2[HH]; for (int o = 0; o < HH; o++) a1[o] = cpart[o]; for (int i = 0; i < NF; i++) { const float *wr = Wh1 + (long)i * HH; for (int o = 0; o < HH; o++) a1[o] += f6[h][i] * wr[o]; } for (int o = 0; o < HH; o++) if (a1[o] < 0) a1[o] = 0;
                lin(a1, HH, Wh2, Bh2, HH, a2, 1); float y = Bh3[0]; for (int o = 0; o < HH; o++) y += a2[o] * Wh3[o]; diff = y; }
            acc[h] += ((share + diff) * n->pot - n->inv[hero]) * any[h]; aacc[h] += any[h]; } }
    use_board(NR); double f = 46.0 / (48.0 - 2 * N); const float *dl = DELTA ? DELTA[(n - nodes) * MAXN + hero] : 0;
    for (int h = 0; h < nhh; h++) { double A = cnt[h] ? f * aacc[h] / cnt[h] : 0; out[h] = cnt[h] ? f * acc[h] / cnt[h] : 0; if (dl) out[h] += dl[h] * A; if (LEAFA) LEAFA[h] = A; }
    for (int p = 0; p < N; p++) free(r2[p]); free(f6);
}
// write one training record for a river start taken from a finished full solve: v is the hero's value vector on this river card
#define KREC 64
static FILE *DUMPF = 0; static double ROOTMASS[MAXN]; static uint64_t dseed = 88172645463325252ULL; static long ndump = 0;
static double THINMIN = 0.02, HMIN = 0.02;   // record filters: least share of a seat's starting range still in, least weight of a hand in the seat's range
static void dump(const Node *n, int hero, double **r2, const double *v) {
    if (STK - n->base <= 1e-6) return; int nhh = nh[hero];
    for (int p = 0; p < N; p++) if (n->inmask >> p & 1) { double m = 0; for (int h = 0; h < nh[p]; h++) m += r2[p][h]; if (m < THINMIN * ROOTMASS[p]) return; }
    double win[nhh], lev[nhh], any[nhh]; Desc d; float (*f6)[NF] = malloc(nhh * sizeof(float[NF])); describe(n, hero, r2, &d, win, lev, any, f6);
    int ok[nhh], no = 0; for (int h = 0; h < nhh; h++) if (any[h] > 0 && d.rmaxh > 0 && r2[hero][h] / d.rmaxh >= HMIN) ok[no++] = h;
    if (no >= 8) { float rec[4 + MAXN * 43 + KREC * (NF + 2)]; memset(rec, 0, sizeof rec); rec[0] = d.ni; rec[1] = d.hi; rec[2] = d.spr; rec[3] = N;
        for (int a = 0; a < d.ni; a++) memcpy(rec + 4 + a * 43, d.seatv[a], 43 * sizeof(float));
        for (int k = 0; k < KREC && k < no; k++) { dseed ^= dseed << 13; dseed ^= dseed >> 7; dseed ^= dseed << 17; int j = k + (int)(dseed % (uint64_t)(no - k)); int h = ok[j]; ok[j] = ok[k]; ok[k] = h;
            float *x = rec + 4 + MAXN * 43 + k * (NF + 2); for (int i = 0; i < NF; i++) x[i] = f6[h][i];
            x[NF] = (float)((v[h] / any[h] + n->inv[hero]) / n->pot - f6[h][0]); x[NF + 1] = (float)fmax(r2[hero][h] / d.rmaxh, 0.005); }
        fwrite(rec, sizeof(float), sizeof rec / sizeof(float), DUMPF); ndump++; }
    free(f6);
}
// ---- solver ----
enum { TRAIN, AVG, BR };
static double TREM = 0.03; static const float *LOCK = 0;  // when set, turn strategies are read from this table and not trained
static int DL = 0, DIAG = 0;             // stop at the river and ask leaf()
static void strat(int p, int na, const float *x0, double *sg) { int m = nh[p];
    for (int h = 0; h < m; h++) { const float *x = x0 + (long)h * na; double tot = 0; for (int a = 0; a < na; a++) tot += x[a] > 0 ? x[a] : 0; for (int a = 0; a < na; a++) sg[a * m + h] = tot > 0 ? (x[a] > 0 ? x[a] : 0) / tot : 1.0 / na; } }
static double *WG = 0, *WS = 0, *WB = 0;   // where a deviating seat gains: per turn decision, the gain there and how often each action is played now and in the best reply
static void walk(int id, int hero, double **reach, float *R, float *S, int mode, int t, int ci, double *out) {
    const Node *n = &nodes[id]; int nhh = nh[hero];
    if (n->kind == 1 || n->kind == 2) { term(n, hero, reach, out); return; }
    if (n->kind == 3) {
        if (!(n->inmask >> hero & 1)) { double w1[nhh], w2[nhh], any[nhh]; combos(hero, 0, reach, w1, w2, any); for (int h = 0; h < nhh; h++) out[h] = -n->inv[hero] * any[h]; return; }
        if (DL) { leaf(n, hero, reach, out); return; }
        if (LIGHT) { const float *c = (mode == BR ? CB : CV)[id * MAXN + hero]; for (int h = 0; h < nhh; h++) out[h] = c ? c[h] : 0; return; }
        double acc[nhh], v[nhh]; int cnt[nhh]; for (int h = 0; h < nhh; h++) { acc[h] = 0; cnt[h] = 0; }
        double *r2[MAXN]; for (int p = 0; p < N; p++) r2[p] = malloc(nh[p] * sizeof(double));
        for (int k = 0; k < NR; k++) { int card = rcard[k]; use_board(k);
            for (int p = 0; p < N; p++) for (int h = 0; h < nh[p]; h++) r2[p][h] = (hc[p][h][0] == card || hc[p][h][1] == card) ? 0 : reach[p][h];
            walk(n->child[0], hero, r2, R, S, mode, t, k, v);
            if (DUMPF && mode == AVG) dump(n, hero, r2, v);
            for (int h = 0; h < nhh; h++) if (!(hc[hero][h][0] == card || hc[hero][h][1] == card)) { acc[h] += v[h]; cnt[h]++; } }
        use_board(NR); double f = 46.0 / (48.0 - 2 * N); for (int h = 0; h < nhh; h++) out[h] = cnt[h] ? f * acc[h] / cnt[h] : 0;
        for (int p = 0; p < N; p++) free(r2[p]);
        if (CAPTURE && mode == AVG) { double vl[nhh], A[nhh]; LEAFA = A; int lm0 = LEAFMODE; LEAFMODE = 1; leaf(n, hero, reach, vl); LEAFMODE = lm0; LEAFA = 0;
            float **slot = &DELTA[id * MAXN + hero]; if (!*slot) *slot = calloc(nhh, sizeof(float)); for (int h = 0; h < nhh; h++) if (A[h] > 0) (*slot)[h] += (float)(DAMP * (out[h] - vl[h]) / A[h]); }
        if (DIAG && mode == AVG) { double vl[nhh], A[nhh]; LEAFA = A; for (int lm = 1; lm <= 2; lm++) { LEAFMODE = lm; leaf(n, hero, reach, vl); double e = 0, w = 0, mxr = 0; for (int h = 0; h < nhh; h++) if (reach[hero][h] > mxr) mxr = reach[hero][h];
                for (int h = 0; h < nhh; h++) if (A[h] > 0 && reach[hero][h] > 0) { e += reach[hero][h] * fabs(out[h] - vl[h]) / (A[h] * n->pot); w += reach[hero][h]; }
                double opp = 0; for (int h = 0; h < nhh; h++) opp += A[h];
                if (lm == 1) printf("DIAG node %d hero %d in %d pot %.0f left %.0f oppmass %.3g heroreach %.3g | network off by %.2f%%", id, hero, __builtin_popcount(n->inmask), n->pot, STK - n->base, opp / nhh, w, w > 0 ? e / w * 100 : 0); else printf(" | share alone off by %.2f%%\n", w > 0 ? e / w * 100 : 0); }
            LEAFA = 0; }
        return; }
    int p = n->player, na = n->na, m = nh[p]; long o = n->off + (n->street == 1 ? ci * n->blk : 0); int locked = LOCK && n->street == 0;
    double *sg = malloc(sizeof(double) * na * m); strat(p, na, (locked ? LOCK : (mode == TRAIN ? R : S)) + o, sg);
    if (locked && mode == TRAIN) for (int i = 0; i < na * m; i++) sg[i] = (1 - TREM) * sg[i] + TREM / na;   // so every line is reached while the rivers are solved
    double *nr = malloc(sizeof(double) * m), *old = reach[p];
    if (p != hero) { double v[nhh]; for (int h = 0; h < nhh; h++) out[h] = 0;
        for (int a = 0; a < na; a++) { int any = 0; for (int h = 0; h < m; h++) { nr[h] = old[h] * sg[a * m + h]; if (nr[h] > 0) any = 1; } if (!any) continue;
            reach[p] = nr; walk(n->child[a], hero, reach, R, S, mode, t, ci, v); reach[p] = old; for (int h = 0; h < nhh; h++) out[h] += v[h]; }
        free(sg); free(nr); return; }
    double *va = malloc(sizeof(double) * na * nhh);
    for (int a = 0; a < na; a++) { for (int h = 0; h < m; h++) nr[h] = old[h] * sg[a * m + h]; reach[p] = nr; walk(n->child[a], hero, reach, R, S, mode, t, ci, va + a * nhh); reach[p] = old; }
    if (mode == BR) { for (int h = 0; h < nhh; h++) { double b = va[h]; int ba = 0; for (int a = 1; a < na; a++) if (va[a * nhh + h] > b) { b = va[a * nhh + h]; ba = a; } out[h] = b;
            if (WG && n->street == 0) { double cur = 0; for (int a = 0; a < na; a++) cur += sg[a * nhh + h] * va[a * nhh + h]; WG[id] += old[h] * (b - cur); for (int a = 0; a < na; a++) WS[id * MAXA + a] += old[h] * sg[a * nhh + h]; WB[id * MAXA + ba] += old[h]; } } }
    else { for (int h = 0; h < nhh; h++) { double v = 0; for (int a = 0; a < na; a++) v += sg[a * nhh + h] * va[a * nhh + h]; out[h] = v; } }
    if (mode == TRAIN && !locked) { double tf = t, pos = pow(tf, 1.5) / (pow(tf, 1.5) + 1), sd = pow(tf / (tf + 1), 2); float *Rn = R + o, *Sn = S + o;
        for (int h = 0; h < nhh; h++) for (int a = 0; a < na; a++) { float *r = Rn + (long)h * na + a, *s = Sn + (long)h * na + a; double x = *r * (*r > 0 ? pos : 0.5) + va[a * nhh + h] - out[h]; *r = x; *s = *s * sd + old[h] * sg[a * nhh + h]; } }
    free(sg); free(nr); free(va);
}
// LIGHT: go down the turn tree once with every seat's range; at each river start solve each river card on its own in the scratch area,
// then keep only each seat's value and best-response value there (and the gap to the network, for the next round)
static float *SCR = 0, *SCS = 0; static int OSTEPS = 300; static long nsolved = 0;
static void oracle(int id, const float *ST, double **rT, double **rU) {
    const Node *n = &nodes[id];
    if (n->kind == 1 || n->kind == 2) return;
    if (n->kind == 3) {
        int showdown_only = STK - n->base <= 1e-6; double f = 46.0 / (48.0 - 2 * N);
        double *aT[MAXN], *aU[MAXN], *acc[MAXN], *accb[MAXN]; int *cnt[MAXN];
        for (int p = 0; p < N; p++) { aT[p] = malloc(nh[p] * sizeof(double)); aU[p] = malloc(nh[p] * sizeof(double)); acc[p] = calloc(nh[p], sizeof(double)); accb[p] = calloc(nh[p], sizeof(double)); cnt[p] = calloc(nh[p], sizeof(int)); }
        for (int k = 0; k < NR; k++) { int card = rcard[k]; use_board(k);
            for (int p = 0; p < N; p++) for (int h = 0; h < nh[p]; h++) { int dead = hc[p][h][0] == card || hc[p][h][1] == card; aT[p][h] = dead ? 0 : rT[p][h]; aU[p][h] = dead ? 0 : rU[p][h]; }
            if (!showdown_only) { memset(SCR + RBASE, 0, rmax * sizeof(float)); memset(SCS + RBASE, 0, rmax * sizeof(float));
                for (int t = 1; t <= OSTEPS; t++) for (int hero = 0; hero < N; hero++) if (n->inmask >> hero & 1) { double v[nh[hero]]; walk(n->child[0], hero, aT, SCR, SCS, TRAIN, t, 0, v); } nsolved++; }
            for (int hero = 0; hero < N; hero++) if (n->inmask >> hero & 1) { int m = nh[hero]; double v[m], b[m]; walk(n->child[0], hero, aU, SCS, SCS, AVG, 0, 0, v); if (DUMPF) dump(n, hero, aU, v); walk(n->child[0], hero, aU, SCS, SCS, BR, 0, 0, b);
                for (int h = 0; h < m; h++) if (!(hc[hero][h][0] == card || hc[hero][h][1] == card)) { acc[hero][h] += v[h]; accb[hero][h] += b[h]; cnt[hero][h]++; } } }
        use_board(NR);
        for (int hero = 0; hero < N; hero++) if (n->inmask >> hero & 1) { int m = nh[hero]; float **cv = &CV[id * MAXN + hero], **cb = &CB[id * MAXN + hero]; if (!*cv) { *cv = calloc(m, sizeof(float)); *cb = calloc(m, sizeof(float)); }
            for (int h = 0; h < m; h++) { (*cv)[h] = cnt[hero][h] ? (float)(f * acc[hero][h] / cnt[hero][h]) : 0; (*cb)[h] = cnt[hero][h] ? (float)(f * accb[hero][h] / cnt[hero][h]) : 0; }
            if (NET) { double vl[m], A[m]; LEAFA = A; int lm0 = LEAFMODE; LEAFMODE = 1; leaf(n, hero, rU, vl); LEAFMODE = lm0; LEAFA = 0;
                float **slot = &DELTA[id * MAXN + hero]; if (!*slot) *slot = calloc(m, sizeof(float)); for (int h = 0; h < m; h++) if (A[h] > 0) (*slot)[h] += (float)(DAMP * ((*cv)[h] - vl[h]) / A[h]); } }
        for (int p = 0; p < N; p++) { free(aT[p]); free(aU[p]); free(acc[p]); free(accb[p]); free(cnt[p]); }
        return; }
    int p = n->player, na = n->na, m = nh[p]; double *sg = malloc(sizeof(double) * na * m); strat(p, na, ST + n->off, sg);
    double *nT = malloc(m * sizeof(double)), *nU = malloc(m * sizeof(double)), *oT = rT[p], *oU = rU[p];
    for (int a = 0; a < na; a++) { for (int h = 0; h < m; h++) { nU[h] = oU[h] * sg[a * m + h]; nT[h] = oT[h] * ((1 - TREM) * sg[a * m + h] + TREM / na); }
        rT[p] = nT; rU[p] = nU; oracle(n->child[a], ST, rT, rU); rT[p] = oT; rU[p] = oU; }
    free(sg); free(nT); free(nU);
}
static double **fresh(void) { double **r = malloc(N * sizeof(double *)); for (int p = 0; p < N; p++) { r[p] = malloc(nh[p] * sizeof(double)); for (int h = 0; h < nh[p]; h++) r[p][h] = hw[p][h]; } return r; }
static void evaluate(float *S, double *ev, double *br, double **hv) {
    double **rc = fresh();
    for (int p = 0; p < N; p++) { int m = nh[p]; double v[m], b[m], z[m], w1[m], w2[m]; combos(p, 0, rc, w1, w2, z);
        walk(0, p, rc, S, S, AVG, 0, 0, v); walk(0, p, rc, S, S, BR, 0, 0, b);
        double zs = 0, e = 0, bb = 0; for (int h = 0; h < m; h++) { zs += hw[p][h] * z[h]; e += hw[p][h] * v[h]; bb += hw[p][h] * b[h]; if (hv) hv[p][h] = z[h] > 0 ? v[h] / z[h] : 0; }
        ev[p] = e / zs; br[p] = bb / zs; }
    for (int j = 0; j < N; j++) free(rc[j]); free(rc);
}
static void train(float *R, float *S, int steps, const char *name) {
    double t0 = omp_get_wtime(); double **reach = fresh();
    for (int t = 1; t <= steps; t++) for (int hero = 0; hero < N; hero++) { double out[nh[hero]]; walk(0, hero, reach, R, S, TRAIN, t, 0, out); }
    printf("%s: %d steps in %.0f s (%.2f s a step)\n", name, steps, omp_get_wtime() - t0, (omp_get_wtime() - t0) / steps); fflush(stdout);
}
static void report(const char *name, float *S, double *ev, double **hv) {
    double br[MAXN]; evaluate(S, ev, br, hv); double g = 0, sum = 0; printf("%s: values", name); for (int p = 0; p < N; p++) { printf(" %.2f", ev[p] / P0 * 100); sum += ev[p]; if (br[p] - ev[p] > g) g = br[p] - ev[p]; }
    printf(" (%% of pot, sum %.1f) | most one seat gains alone %.3f%%\n", sum / P0 * 100, g / P0 * 100); fflush(stdout);
}
static void copy_turn(float *dst, const float *src) { for (int i = 0; i < nn; i++) if (nodes[i].kind == 0 && nodes[i].street == 0) memcpy(dst + nodes[i].off, src + nodes[i].off, nodes[i].blk * sizeof(float)); }
static void norm_turn(float *S) { for (int i = 0; i < nn; i++) if (nodes[i].kind == 0 && nodes[i].street == 0) { int na = nodes[i].na, m = nh[nodes[i].player]; float *x = S + nodes[i].off;
    for (int h = 0; h < m; h++) { double t = 0; for (int a = 0; a < na; a++) t += x[h * na + a] > 0 ? x[h * na + a] : 0; for (int a = 0; a < na; a++) x[h * na + a] = t > 0 ? (float)((x[h * na + a] > 0 ? x[h * na + a] : 0) / t) : 1.0f / na; } } }
static void mix_turn(float *S, const float *P, double w) { for (int i = 0; i < nn; i++) if (nodes[i].kind == 0 && nodes[i].street == 0) { long o = nodes[i].off; for (long k = 0; k < nodes[i].blk; k++) S[o + k] = (float)(w * S[o + k] + (1 - w) * P[o + k]); } }
static void first_freq(const float *S, double *fr) { const Node *n = &nodes[0]; int p = n->player, m = nh[p]; double sg[n->na * m], w = 0; strat(p, n->na, S + n->off, sg); for (int a = 0; a < n->na; a++) fr[a] = 0;
    for (int h = 0; h < m; h++) { w += hw[p][h]; for (int a = 0; a < n->na; a++) fr[a] += hw[p][h] * sg[a * m + h]; } for (int a = 0; a < n->na; a++) fr[a] = fr[a] / w * 100; }
int main(int argc, char **argv) {
    if (argc < 3) { fprintf(stderr, "nturn spot steps [weights]\n"); return 1; }
    FILE *f = fopen(argv[1], "r"); int steps = atoi(argv[2]); if (getenv("HH")) HH = atoi(getenv("HH")); if (argc > 3) load_net(argv[3]);
    if (getenv("NT_TREM")) TREM = atof(getenv("NT_TREM")); if (getenv("NT_TNB")) TNB = atoi(getenv("NT_TNB")); if (getenv("NT_TKR")) TKR = atoi(getenv("NT_TKR")); if (getenv("NV_NOPAIR")) PAIR = 0;
    if (fscanf(f, "%d %lf %lf", &N, &P0, &STK) != 3) return 1; for (int i = 0; i < 4; i++) if (fscanf(f, "%d", &board[i]) != 1) return 1;
    for (int p = 0; p < N; p++) { if (fscanf(f, "%d", &nh[p]) != 1) return 1; hc[p] = malloc(nh[p] * sizeof(int[2])); hw[p] = malloc(nh[p] * sizeof(float)); for (int h = 0; h < nh[p]; h++) if (fscanf(f, "%d %d %f", &hc[p][h][0], &hc[p][h][1], &hw[p][h]) != 3) return 1; }
    if (getenv("NT_REC")) { // a river start with given ranges and values (from the engine's street export): write one record per seat
        if (fscanf(f, "%d", &board[4]) != 1) return 1; double *val[MAXN]; double **r2 = malloc(N * sizeof(double *));
        for (int p = 0; p < N; p++) { val[p] = malloc(nh[p] * sizeof(double)); r2[p] = malloc(nh[p] * sizeof(double)); for (int h = 0; h < nh[p]; h++) { if (fscanf(f, "%lf", &val[p][h]) != 1) return 1; r2[p][h] = hw[p][h]; } }
        NR = 1; rcard[0] = board[4]; make_boards(); use_board(0); Node nd; memset(&nd, 0, sizeof nd); nd.inmask = (1 << N) - 1; nd.pot = P0; nd.base = 0; DUMPF = fopen(getenv("NT_REC"), "ab");
        for (int hero = 0; hero < N; hero++) { int nhh = nh[hero]; double win[nhh], lev[nhh], any[nhh]; Desc d; float (*f6)[NF] = malloc(nhh * sizeof(float[NF])); describe(&nd, hero, r2, &d, win, lev, any, f6);
            int ok[nhh], no = 0; for (int h = 0; h < nhh; h++) if (any[h] > 0 && d.rmaxh > 0 && r2[hero][h] / d.rmaxh >= 0.02 && val[hero][h] > -1e8) ok[no++] = h;
            if (no >= 8) { float rec[4 + MAXN * 43 + KREC * (NF + 2)]; memset(rec, 0, sizeof rec); rec[0] = d.ni; rec[1] = d.hi; rec[2] = d.spr; rec[3] = 3;
                for (int a = 0; a < d.ni; a++) memcpy(rec + 4 + a * 43, d.seatv[a], 43 * sizeof(float));
                for (int k = 0; k < KREC && k < no; k++) { dseed ^= dseed << 13; dseed ^= dseed >> 7; dseed ^= dseed << 17; int j = k + (int)(dseed % (uint64_t)(no - k)); int h = ok[j]; ok[j] = ok[k]; ok[k] = h;
                    float *x = rec + 4 + MAXN * 43 + k * (NF + 2); for (int i = 0; i < NF; i++) x[i] = f6[h][i]; x[NF] = (float)(val[hero][h] / P0 - f6[h][0]); x[NF + 1] = (float)(r2[hero][h] / d.rmaxh); }
                fwrite(rec, sizeof(float), sizeof rec / sizeof(float), DUMPF); }
            free(f6); }
        fclose(DUMPF); return 0; }
    int want = getenv("NT_RIVERS") ? atoi(getenv("NT_RIVERS")) : 48; NR = 0;
    if (want >= 48) { for (int c = 0; c < 52; c++) { int bad = 0; for (int i = 0; i < 4; i++) if (board[i] == c) bad = 1; if (!bad) rcard[NR++] = c; } }
    else for (int r = 0; r < 13; r++) for (int s0 = 0; s0 < 4; s0++) { int c = r * 4 + (r + s0) % 4, bad = 0; for (int i = 0; i < 4; i++) if (board[i] == c) bad = 1; if (!bad) { rcard[NR++] = c; break; } }
    if (getenv("NT_LIGHT")) LIGHT = 1;
    make_boards(); float inv0[MAXN] = {0}; build(0, (1 << N) - 1, (1 << N) - 1, 0, 0, inv0, 0, 0);
    if (LIGHT) { RBASE = total; nn = 0; total = 0; rmax = 0; rtot = 0; build(0, (1 << N) - 1, (1 << N) - 1, 0, 0, inv0, 0, 0); }   // second pass now that the size of the turn tables is known
    int dt = 0, dr = 0, ch = 0; for (int i = 0; i < nn; i++) { if (nodes[i].kind == 0) { if (nodes[i].street) dr++; else dt++; } else if (nodes[i].kind == 3) ch++; }
    printf("players %d | turn decisions %d | river starts %d | river decisions %d x %d cards | memory %.0f MB a table\n", N, dt, ch, dr, NR, total * 4.0 / 1e6); fflush(stdout);
    if (LIGHT) {
        if (total > RBASE) { fprintf(stderr, "turn tables too large for the light layout\n"); return 1; }
        long sz = RBASE + rmax; printf("light: turn tables %.0f MB each, river scratch %.1f MB each, nothing else kept but values at %d river starts\n", total * 4.0 / 1e6, rmax * 4.0 / 1e6, ch); fflush(stdout);
        float *R = calloc(sz, sizeof(float)), *SD = calloc(sz, sizeof(float)), *SPREV = 0; SCR = calloc(sz, sizeof(float)); SCS = calloc(sz, sizeof(float));
        CV = calloc((size_t)nn * MAXN, sizeof(float *)); CB = calloc((size_t)nn * MAXN, sizeof(float *)); DELTA = calloc((size_t)nn * MAXN, sizeof(float *)); OSTEPS = getenv("NT_OSTEPS") ? atoi(getenv("NT_OSTEPS")) : steps;
        int rounds = getenv("NT_ROUNDS") ? atoi(getenv("NT_ROUNDS")) : 0; if (getenv("NT_DAMP")) DAMP = atof(getenv("NT_DAMP")); double t00 = omp_get_wtime();
        if (getenv("NT_RECOUT")) { DUMPF = fopen(getenv("NT_RECOUT"), "ab"); for (int p = 0; p < N; p++) { ROOTMASS[p] = 0; for (int h = 0; h < nh[p]; h++) ROOTMASS[p] += hw[p][h]; } if (getenv("NT_THINMIN")) THINMIN = atof(getenv("NT_THINMIN")); if (getenv("NT_HMIN")) HMIN = atof(getenv("NT_HMIN")); }
        for (int rd_ = 0; rd_ <= rounds; rd_++) {
            memset(R, 0, total * sizeof(float)); memset(SD, 0, total * sizeof(float)); DL = 1; LEAFMODE = NET && !getenv("NT_NONET") ? 1 : 2; char buf[100]; snprintf(buf, 100, "round %d, turn alone", rd_); train(R, SD, steps, buf); DL = 0;
            if (getenv("NT_MIX")) { norm_turn(SD); if (rd_ > 0 && SPREV) { double mv = 0; for (long k = 0; k < total; k++) mv += fabs(SD[k] - SPREV[k]); printf("  turn strategy moved %.4f a hand-action on average before blending\n", mv / total); double mw = atof(getenv("NT_MIX")); if (mw < 0) mw = 1.0 / (rd_ + 1) > -mw ? 1.0 / (rd_ + 1) : -mw; mix_turn(SD, SPREV, mw); } if (!SPREV) SPREV = malloc(total * sizeof(float)); memcpy(SPREV, SD, total * sizeof(float)); }
            double **rT = fresh(), **rU = fresh(); double t0 = omp_get_wtime(); nsolved = 0; oracle(0, SD, rT, rU);
            double ev[MAXN], br[MAXN]; evaluate(SD, ev, br, 0); double g = 0, sum = 0; printf("  round %d: rivers solved one at a time (%ld solves, %.0f s) | values", rd_, nsolved, omp_get_wtime() - t0);
            for (int p = 0; p < N; p++) { printf(" %.2f", ev[p] / P0 * 100); sum += ev[p]; if (br[p] - ev[p] > g) g = br[p] - ev[p]; }
            printf(" (%% of pot, sum %.1f) | most one seat gains alone %.3f%% | per seat", sum / P0 * 100, g / P0 * 100); for (int p = 0; p < N; p++) printf(" %.3f", (br[p] - ev[p]) / P0 * 100); printf(" | %.0f s so far\n", omp_get_wtime() - t00); fflush(stdout); if (DUMPF) { fflush(DUMPF); printf("  records written so far %ld\n", ndump); }
            if (getenv("NT_WHERE") && rd_ == rounds) { int wp = 0; for (int p = 1; p < N; p++) if (br[p] - ev[p] > br[wp] - ev[wp]) wp = p;
                WG = calloc(nn, sizeof(double)); WS = calloc((size_t)nn * MAXA, sizeof(double)); WB = calloc((size_t)nn * MAXA, sizeof(double)); double **rc = fresh(); double b[nh[wp]], z[nh[wp]], w1[nh[wp]], w2[nh[wp]]; combos(wp, 0, rc, w1, w2, z); double zs = 0; for (int h = 0; h < nh[wp]; h++) zs += hw[wp][h] * z[h];
                walk(0, wp, rc, SD, SD, BR, 0, 0, b); printf("  where seat %d gains (turn decisions of that seat, largest first):\n", wp + 1);
                for (int k = 0; k < 6; k++) { int bi = -1; for (int i = 0; i < nn; i++) if (WG[i] > 0 && (bi < 0 || WG[i] > WG[bi])) bi = i; if (bi < 0) break; const Node *q = &nodes[bi]; double tot = 0; for (int a = 0; a < q->na; a++) tot += WS[bi * MAXA + a];
                    printf("    node %d: gain %.3f%% of pot | pot %.0f, put in so far", bi, WG[bi] / zs / P0 * 100, q->pot); for (int p = 0; p < N; p++) printf(" %.0f", q->inv[p]); printf(" | still in mask %d | plays now", q->inmask); for (int a = 0; a < q->na; a++) printf(" %.0f%%", tot > 0 ? WS[bi * MAXA + a] / tot * 100 : 0); printf(" | best reply"); for (int a = 0; a < q->na; a++) printf(" %.0f%%", tot > 0 ? WB[bi * MAXA + a] / tot * 100 : 0); printf("\n"); WG[bi] = 0; }
                WG = 0; } }
        return 0; }
    double evF[MAXN], evD[MAXN], evS[MAXN]; double *hvF[MAXN], *hvD[MAXN], *hvS[MAXN]; for (int p = 0; p < N; p++) { hvF[p] = malloc(nh[p] * sizeof(double)); hvD[p] = malloc(nh[p] * sizeof(double)); hvS[p] = malloc(nh[p] * sizeof(double)); }
    float *R = calloc(total, sizeof(float)), *SF = calloc(total, sizeof(float));
    train(R, SF, steps, "full solve, turn and river"); report("full solve", SF, evF, hvF); double frF[MAXA], fr[MAXA]; first_freq(SF, frF);
    if (getenv("NT_DUMP")) { DUMPF = fopen(getenv("NT_DUMP"), "ab"); double **rc = fresh(); for (int p = 0; p < N; p++) { ROOTMASS[p] = 0; for (int h = 0; h < nh[p]; h++) ROOTMASS[p] += hw[p][h]; }
        for (int p = 0; p < N; p++) { double v[nh[p]]; walk(0, p, rc, SF, SF, AVG, 0, 0, v); } fclose(DUMPF); printf("records written %ld\n", ndump); return 0; }
    if (getenv("NT_DIAG") && NET) { DIAG = 1; double **rc = fresh(); for (int p = 0; p < N; p++) { double v[nh[p]]; walk(0, p, rc, SF, SF, AVG, 0, 0, v); } DIAG = 0; return 0; }
    for (int mode = (NET ? 1 : 2); mode <= 2; mode++) { const char *nm = mode == 1 ? "network at the river" : "showdown share at the river"; double *ev = mode == 1 ? evD : evS, **hv = mode == 1 ? hvD : hvS;
        float *SD = calloc(total, sizeof(float)), *SG = calloc(total, sizeof(float)), *RG = 0, *SPREV = 0; int rounds = mode == 1 && getenv("NT_ROUNDS") ? atoi(getenv("NT_ROUNDS")) : 0; if (getenv("NT_DAMP")) DAMP = atof(getenv("NT_DAMP"));
      for (int rd_ = 0; rd_ <= rounds; rd_++) {
        if (rd_ > 0) { if (!DELTA) DELTA = calloc((size_t)nn * MAXN, sizeof(float *)); CAPTURE = 1; LEAFMODE = 1; double **rc = fresh(); for (int p = 0; p < N; p++) { double v[nh[p]]; walk(0, p, rc, SG, SG, AVG, 0, 0, v); } CAPTURE = 0; for (int j = 0; j < N; j++) free(rc[j]); free(rc);
            memset(SD, 0, total * sizeof(float)); memset(SG, 0, total * sizeof(float)); printf("-- correction round %d: river values measured behind the last turn strategy are added to the network\n", rd_); }
        memset(R, 0, total * sizeof(float));
        char buf[100]; if (getenv("NT_FULLTURN")) { copy_turn(SD, SF); printf("turn strategy taken from the full solve\n"); } else { DL = 1; LEAFMODE = mode; snprintf(buf, 100, "turn alone, %s", nm); train(R, SD, steps, buf); DL = 0; }
        if (getenv("NT_MIX")) { norm_turn(SD); if (rd_ > 0 && SPREV) mix_turn(SD, SPREV, atof(getenv("NT_MIX"))); if (!SPREV) SPREV = malloc(total * sizeof(float)); memcpy(SPREV, SD, total * sizeof(float)); }
        // grade: keep that turn strategy, solve the rivers behind it properly, then let each seat deviate anywhere
        if (!RG) RG = calloc(total, sizeof(float)); if (!getenv("NT_WARM")) memset(RG, 0, total * sizeof(float)); LOCK = SD; train(RG, SG, steps, "  rivers solved behind it"); LOCK = 0; copy_turn(SG, SD);
        snprintf(buf, 100, "  graded in the full game (%s)", nm); report(buf, SG, ev, hv); first_freq(SD, fr);
        if (getenv("NT_FRESHGRADE") && rd_ == rounds && rounds > 0) { float *R2 = calloc(total, sizeof(float)), *S2 = calloc(total, sizeof(float)); double e2[MAXN]; LOCK = SD; train(R2, S2, steps, "  rivers solved afresh behind it"); LOCK = 0; copy_turn(S2, SD); report("  graded with the rivers solved afresh", S2, e2, 0); free(R2); free(S2); }
        double hm = 0, fd = 0; for (int p = 0; p < N; p++) { double m = 0, w = 0; for (int h = 0; h < nh[p]; h++) { m += hw[p][h] * fabs(hv[p][h] - hvF[p][h]); w += hw[p][h]; } hm += m / w / N / P0 * 100; }
        for (int a = 0; a < nodes[0].na; a++) if (fabs(fr[a] - frF[a]) > fd) fd = fabs(fr[a] - frF[a]);
        { double worst = -1e9, mean = 0; printf("  following it against opponents who play the full solve, each seat gives up:");
          float *SC = malloc(total * sizeof(float));
          for (int p = 0; p < N; p++) { memcpy(SC, SF, total * sizeof(float));
              for (int i = 0; i < nn; i++) if (nodes[i].kind == 0 && nodes[i].player == p) memcpy(SC + nodes[i].off, SG + nodes[i].off, nodes[i].blk * (nodes[i].street == 1 ? NR : 1) * sizeof(float));
              double e2[MAXN], b2[MAXN]; evaluate(SC, e2, b2, 0); double loss = (evF[p] - e2[p]) / P0 * 100; printf(" %.3f", loss); if (loss > worst) worst = loss; mean += loss / N; }
          printf(" (%% of pot; average %.3f, worst %.3f)\n", mean, worst); free(SC); }
        printf("  against the full solve: a hand's value differs by %.3f%% of the pot on average; first decision frequencies differ by at most %.1f points\n", hm, fd); fflush(stdout);
      }
        free(SD); free(SG); }
    return 0;
}
