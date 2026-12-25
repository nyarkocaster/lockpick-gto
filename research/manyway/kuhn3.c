// Three-player Kuhn poker (4 cards, ante 1, one bet of 1). CFR from random starting regrets,
// with an optional pull toward even mixing (tau). Reports how far apart the runs end up.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define NC 4
#define NH 729
#define NI (NC*NH)
static double regret[NI][2], ssum[NI][2], sig[NI][2];
static double tau = 0;
static int deals[24][3], nd = 0;

static int hid(const int *h, int len) { int id = 0; for (int i = 0; i < len; i++) id = id * 3 + h[i]; return id + (len ? (int)pow(3, len) : 0); }
// terminal? fills util
static int terminal(const int *c, const int *h, int len, double *u) {
    int bet = -1; for (int i = 0; i < len && i < 3; i++) if (h[i] == 2) { bet = i; break; }
    int in[3] = {0,0,0}; double put[3] = {1,1,1};
    if (bet < 0) { if (len < 3) return 0; in[0] = in[1] = in[2] = 1; }
    else { if (len < bet + 3) return 0; in[bet] = 1; put[bet] = 2;
        for (int k = 1; k <= 2; k++) { int p = (bet + k) % 3; if (h[bet + k] == 2) { in[p] = 1; put[p] = 2; } } }
    int w = -1; for (int p = 0; p < 3; p++) if (in[p] && (w < 0 || c[p] > c[w])) w = p;
    double pot = put[0] + put[1] + put[2];
    for (int p = 0; p < 3; p++) u[p] = (p == w ? pot : 0) - put[p];
    return 1;
}
static void cfr(const int *c, int *h, int len, const double *reach, double *u) {
    if (terminal(c, h, len, u)) return;
    int p = len % 3, I = c[p] * NH + hid(h, len);
    double ua[2][3], r2[3];
    for (int a = 0; a < 2; a++) { memcpy(r2, reach, sizeof r2); r2[p] *= sig[I][a]; h[len] = a + 1; cfr(c, h, len + 1, r2, ua[a]); }
    for (int q = 0; q < 3; q++) u[q] = sig[I][0] * ua[0][q] + sig[I][1] * ua[1][q];
    double opp = reach[(p + 1) % 3] * reach[(p + 2) % 3];
    double va[2]; for (int a = 0; a < 2; a++) va[a] = ua[a][p] - tau * (sig[I][a] - 0.5);
    double v = sig[I][0] * va[0] + sig[I][1] * va[1];
    for (int a = 0; a < 2; a++) { regret[I][a] += opp * (va[a] - v); ssum[I][a] += reach[p] * sig[I][a]; }
}
// value of a profile for every seat; s[p] = strategy table seat p uses
static void value(const int *c, int *h, int len, double (*s[3])[2], double *u) {
    if (terminal(c, h, len, u)) return;
    int p = len % 3, I = c[p] * NH + hid(h, len); double ua[2][3];
    for (int a = 0; a < 2; a++) { h[len] = a + 1; value(c, h, len + 1, s, ua[a]); }
    for (int q = 0; q < 3; q++) u[q] = s[p][I][0] * ua[0][q] + s[p][I][1] * ua[1][q];
}
static double reach_opp(const int *c, const int *h, int len, double (*s[3])[2], int hero) {
    double r = 1; for (int i = 0; i < len; i++) { int p = i % 3; if (p != hero) r *= s[p][c[p] * NH + hid(h, i)][h[i] - 1]; } return r;
}
static void profile_ev(double (*s[3])[2], double *ev) {
    ev[0] = ev[1] = ev[2] = 0; int h[8]; double u[3];
    for (int d = 0; d < nd; d++) { value(deals[d], h, 0, s, u); for (int p = 0; p < 3; p++) ev[p] += u[p] / nd; }
}
// best response value for hero against the others in s (true game, no tau)
static double best_response(double (*s[3])[2], int hero) {
    static double br[NI][2]; memcpy(br, s[hero], sizeof br);
    double (*t[3])[2] = { s[0], s[1], s[2] }; t[hero] = br;
    int h[8];
    for (int len = 5; len >= 0; len--) { if (len % 3 != hero) continue;
        int tot = 1; for (int i = 0; i < len; i++) tot *= 2;
        for (int m = 0; m < tot; m++) {
            for (int i = 0; i < len; i++) h[i] = ((m >> i) & 1) + 1;
            double u[3]; int ok = 1;
            for (int i = 0; i <= len && ok; i++) { int dummy[3] = {0,1,2}; if (i < len && terminal(dummy, h, i, u)) ok = 0; }
            { int dummy[3] = {0,1,2}; if (ok && terminal(dummy, h, len, u)) ok = 0; }
            if (!ok) continue;
            for (int card = 0; card < NC; card++) {
                double va[2] = {0, 0};
                for (int d = 0; d < nd; d++) { if (deals[d][hero] != card) continue;
                    double r = reach_opp(deals[d], h, len, t, hero);
                    for (int a = 0; a < 2; a++) { h[len] = a + 1; value(deals[d], h, len + 1, t, u); va[a] += r * u[hero]; } }
                int I = card * NH + hid(h, len); int b = va[1] > va[0];
                br[I][b] = 1; br[I][1 - b] = 0;
            }
        }
    }
    double ev[3]; profile_ev(t, ev); return ev[hero];
}
int main(int argc, char **argv) {
    int T = argc > 1 ? atoi(argv[1]) : 200000, S = argc > 2 ? atoi(argv[2]) : 12;
    for (int a = 0; a < NC; a++) for (int b = 0; b < NC; b++) for (int c = 0; c < NC; c++) if (a != b && b != c && a != c) { deals[nd][0] = a; deals[nd][1] = b; deals[nd][2] = c; nd++; }
    double taus[] = {0, 0.003, 0.01, 0.03, 0.1, 0.3};
    static double avg[16][NI][2];
    for (int ti = 0; ti < 6; ti++) { tau = taus[ti];
        double ev[16][3], gain[16];
        for (int s = 0; s < S; s++) {
            srand(1000 + s);
            for (int i = 0; i < NI; i++) for (int a = 0; a < 2; a++) { regret[i][a] = s == 0 ? 0 : (rand() / (double)RAND_MAX * 2 - 1) * 5; ssum[i][a] = 0; }
            for (int t = 1; t <= T; t++) {
                for (int i = 0; i < NI; i++) { double p0 = regret[i][0] > 0 ? regret[i][0] : 0, p1 = regret[i][1] > 0 ? regret[i][1] : 0;
                    if (p0 + p1 > 0) { sig[i][0] = p0 / (p0 + p1); sig[i][1] = p1 / (p0 + p1); } else sig[i][0] = sig[i][1] = 0.5; }
                if (t == T / 2) memset(ssum, 0, sizeof ssum); // average over the second half only
                int h[8]; double reach[3] = {1,1,1}, u[3];
                for (int d = 0; d < nd; d++) cfr(deals[d], h, 0, reach, u);
            }
            for (int i = 0; i < NI; i++) { double z = ssum[i][0] + ssum[i][1]; avg[s][i][0] = z > 0 ? ssum[i][0] / z : 0.5; avg[s][i][1] = z > 0 ? ssum[i][1] / z : 0.5; }
            double (*pr[3])[2] = { avg[s], avg[s], avg[s] };
            profile_ev(pr, ev[s]); gain[s] = 0;
            for (int p = 0; p < 3; p++) { double g = best_response(pr, p) - ev[s][p]; if (g > gain[s]) gain[s] = g; }
        }
        double mg = 0, sp[3] = {0,0,0}; for (int s = 0; s < S; s++) if (gain[s] > mg) mg = gain[s];
        for (int p = 0; p < 3; p++) { double lo = 1e9, hi = -1e9; for (int s = 0; s < S; s++) { if (ev[s][p] < lo) lo = ev[s][p]; if (ev[s][p] > hi) hi = ev[s][p]; } sp[p] = hi - lo; }
        // first seat's bet frequency with each card, spread across runs
        double fs = 0; for (int c = 0; c < NC; c++) { double lo = 1e9, hi = -1e9; for (int s = 0; s < S; s++) { double x = avg[s][c * NH][1]; if (x < lo) lo = x; if (x > hi) hi = x; } if (hi - lo > fs) fs = hi - lo; }
        // seats mixing runs: run 0 with each other run
        double wg = 0, wshift = 0;
        for (int o = 1; o < S; o++) for (int m = 1; m < 7; m++) {
            int pick[3] = { m & 1, (m >> 1) & 1, (m >> 2) & 1 };
            double (*pr[3])[2]; for (int p = 0; p < 3; p++) pr[p] = pick[p] ? avg[o] : avg[0];
            double e[3]; profile_ev(pr, e);
            for (int p = 0; p < 3; p++) { double g = best_response(pr, p) - e[p]; if (g > wg) wg = g;
                double own = pick[p] ? ev[o][p] : ev[0][p]; if (fabs(e[p] - own) > wshift) wshift = fabs(e[p] - own); }
        }
        printf("tau %.3f | worst gain of a run %.5f | value spread %.5f / %.5f / %.5f | seat-1 bet-frequency spread %.3f | mix: worst gain %.5f, worst value shift %.5f | values run0 %.5f %.5f %.5f\n",
            tau, mg, sp[0], sp[1], sp[2], fs, wg, wshift, ev[0][0], ev[0][1], ev[0][2]);
        fflush(stdout);
    }
    return 0;
}
