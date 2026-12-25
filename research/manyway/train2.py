#!/usr/bin/env python3
"""Value network for any number of players, hand by hand. Each hand's showdown share is computed
(no learning needed for that); the network learns only the difference between that and the solved value.
Each seat's range is described by how its weight is spread over hand strength on this board; the other
seats are pooled, so nothing in the network depends on how many players there are.
Usage: train2.py tag n2 n3 n4 epochs [first_train_shard] [n5]"""
import sys, glob, re, os, time, numpy as np, jax, jax.numpy as jnp, optax
tag, want, epochs = sys.argv[1], {2: int(sys.argv[2]), 3: int(sys.argv[3]), 4: int(sys.argv[4])}, int(sys.argv[5])
test_from = int(sys.argv[6]) if len(sys.argv) > 6 else 4
if len(sys.argv) > 7: want[5] = int(sys.argv[7])
D = "/home/claude/nway/data"; NB = 40; K = 96; HH = int(os.environ.get("HH", "192"))
def pack(pairs):
    n = int(pairs[0][0]["n"]); M = len(pairs)
    rg = np.stack([e["ranges"] for e, _ in pairs]).astype(np.float32); val = np.stack([e["values"] for e, _ in pairs]).astype(np.float32)
    ft = np.stack([f for _, f in pairs]).astype(np.float32)                                   # M,N,1326,5
    mx = np.maximum(rg.max(-1, keepdims=True), 1e-6)
    feat = np.concatenate([ft, (rg / mx)[..., None]], -1).astype(np.float16)                   # share, mean beat, least beat, tie, percentile, weight
    prof = np.zeros((M, n, NB), np.float32); b = np.minimum((ft[..., 4] * NB).astype(int), NB - 1)
    for m in range(M):
        for p in range(n): prof[m, p] = np.bincount(b[m, p], weights=rg[m, p], minlength=NB)
    tot = prof.sum(-1, keepdims=True); prof = prof / np.maximum(tot, 1e-6)
    pos = np.arange(n, dtype=np.float32)
    seat = np.concatenate([prof, np.broadcast_to(np.stack([pos / 5, (n - 1 - pos) / 5], -1), (M, n, 2)), np.log(tot / 300.0 + 1e-3)], -1)
    spr = np.log(np.array([e["spr"] for e, _ in pairs], np.float32))[:, None]
    return dict(n=n, rg=rg, diff=(val - ft[..., 0]).astype(np.float32), share=ft[..., 0], feat=feat, seat=seat.astype(np.float32), spr=spr)
tr, te = {n: [] for n in (2, 3, 4, 5, 6)}, {n: [] for n in (2, 3, 4, 5, 6)}
for f in sorted(glob.glob(D + "/w*_s*[0-9].npy")):
    if not os.path.exists(f.replace(".npy", ".feat.npy")): continue
    s = int(re.search(r"_s(\d+)", f).group(1)); ex = np.load(f, allow_pickle=True); fx = np.load(f.replace(".npy", ".feat.npy"), allow_pickle=True)
    for e, ft in zip(ex, fx): (te if s < test_from else tr)[int(e["n"])].append((e, ft))
rs = np.random.RandomState(0); train = {}
for n, k in want.items():
    if k > 0 and tr[n]: idx = rs.permutation(len(tr[n]))[:k]; train[n] = pack([tr[n][i] for i in idx])
test = {n: pack(te[n]) for n in te if te[n]}
del tr, te
print(tag, "train", {n: len(d["rg"]) for n, d in train.items()}, "test", {n: len(d["rg"]) for n, d in test.items()}, flush=True)
def init(key):
    def lin(k, i, o): return dict(w=jax.random.normal(k, (i, o)) * np.sqrt(2.0 / i), b=jnp.zeros(o))
    ks = jax.random.split(key, 8)
    return dict(e1=lin(ks[0], NB + 3, 96), e2=lin(ks[1], 96, 64), c1=lin(ks[2], 64 * 3 + 4, 128), c2=lin(ks[3], 128, 64), h1=lin(ks[4], 6 + 64, HH), h2=lin(ks[5], HH, HH), h3=lin(ks[6], HH, 1))
def ap(l, x): return x @ l["w"] + l["b"]
def forward(p, feat, seat, spr):
    B, N, Kh, _ = feat.shape
    e = jax.nn.relu(ap(p["e2"], jax.nn.relu(ap(p["e1"], seat))))                                # B,N,64
    s = jnp.sum(e, 1, keepdims=True) - e
    m = jnp.max(jnp.where(jnp.eye(N, dtype=bool)[None, :, :, None], -1e9, e[:, None].repeat(N, 1)), 2)
    g = jnp.concatenate([seat[..., NB:NB + 2], spr[:, None].repeat(N, 1), jnp.full((B, N, 1), (N - 1) / 5.0)], -1)
    c = jax.nn.relu(ap(p["c2"], jax.nn.relu(ap(p["c1"], jnp.concatenate([e, s, m, g], -1)))))  # B,N,64
    x = jnp.concatenate([feat, c[:, :, None].repeat(Kh, 2)], -1)
    return ap(p["h3"], jax.nn.relu(ap(p["h2"], jax.nn.relu(ap(p["h1"], x)))))[..., 0]           # B,N,K
def loss_fn(p, feat, seat, spr, diff, mask):
    return jnp.sum(optax.huber_loss(forward(p, feat, seat, spr), diff, delta=0.05) * mask) / jnp.sum(mask)
@jax.jit
def err_fn(p, feat, seat, spr, diff, rg):
    w = rg / jnp.maximum(jnp.sum(rg, -1, keepdims=True), 1e-6); pred = forward(p, feat, seat, spr)
    return jnp.sum(jnp.abs(pred - diff) * w, -1), jnp.sum(jnp.abs(diff) * w, -1)
def evaluate(p, d):
    a, b = [], []
    for i in range(0, len(d["rg"]), 24):
        sl = slice(i, i + 24); x, y = err_fn(p, d["feat"][sl].astype(np.float32), d["seat"][sl], d["spr"][sl], d["diff"][sl], d["rg"][sl]); a.append(np.asarray(x)); b.append(np.asarray(y))
    return float(np.concatenate(a).mean() * 100), float(np.concatenate(b).mean() * 100)
BS = 64; total = sum(len(d["rg"]) for d in train.values()); spe = max(total // BS, 20)
sched = optax.warmup_cosine_decay_schedule(0.0, 2e-3, 100, spe * epochs, 2e-5)
opt = optax.chain(optax.clip_by_global_norm(1.0), optax.adam(sched)); params = init(jax.random.PRNGKey(0)); state = opt.init(params)
@jax.jit
def step(p, st, feat, seat, spr, diff, mask):
    l, g = jax.value_and_grad(loss_fn)(p, feat, seat, spr, diff, mask); up, st = opt.update(g, st, p); return optax.apply_updates(p, up), st, l
ns = list(train); sizes = np.array([len(train[n]["rg"]) for n in ns], float); t0 = time.time()
for ep in range(epochs):
    for _ in range(spe):
        d = train[ns[rs.choice(len(ns), p=sizes / sizes.sum())]]; idx = np.sort(rs.randint(0, len(d["rg"]), BS)); rg = d["rg"][idx]
        pick = np.argpartition(np.where(rg > 0, rs.rand(*rg.shape), -1.0), -K, axis=-1)[..., -K:]   # K hands in range, at random
        take = lambda a: np.take_along_axis(a, pick, -1)
        feat = np.take_along_axis(d["feat"][idx], pick[..., None], 2).astype(np.float32)
        params, state, l = step(params, state, feat, d["seat"][idx], d["spr"][idx], take(d["diff"][idx]), (take(rg) > 0).astype(np.float32))
    if ep % 5 == 4 or ep == epochs - 1:
        print(tag, f"epoch {ep+1} " + " ".join(f"test{n} {evaluate(params, test[n])[0]:.2f}%" for n in test) + f" ({time.time()-t0:.0f}s)", flush=True)
r = {n: evaluate(params, test[n]) for n in test}
print(tag, "FINAL " + " ".join(f"test{n} {r[n][0]:.2f}%" for n in test) + " | showdown share alone: " + " ".join(f"{n}p {r[n][1]:.2f}%" for n in test), flush=True)

if os.environ.get("EXPORT"):
    with open(os.environ["EXPORT"], "wb") as f:
        for k in ("e1", "e2", "c1", "c2", "h1", "h2", "h3"):
            np.asarray(params[k]["w"], np.float32).tofile(f); np.asarray(params[k]["b"], np.float32).tofile(f)
    d = test[3]; sl = slice(0, 1); pred = np.asarray(forward(params, d["feat"][sl].astype(np.float32), d["seat"][sl], d["spr"][sl]))
    np.savez(os.environ["EXPORT"] + ".check.npz", feat=d["feat"][sl].astype(np.float32), seat=d["seat"][sl], spr=d["spr"][sl], pred=pred, rg=d["rg"][sl], diff=d["diff"][sl])
