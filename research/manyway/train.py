#!/usr/bin/env python3
"""One value network for any number of players: each seat's range goes through the same reader,
the other seats are pooled by sum and max, and a head gives the hero's value for every hand.
Usage: train.py tag n2 n3 n4 epochs [test_from_shard]"""
import sys, glob, re, time, numpy as np, jax, jax.numpy as jnp, optax
tag, n2, n3, n4, epochs = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
test_from = int(sys.argv[6]) if len(sys.argv) > 6 else 4
D = "/home/claude/nway/data"
def load():
    tr, te = {2: [], 3: [], 4: [], 5: []}, {2: [], 3: [], 4: [], 5: []}
    for f in sorted(glob.glob(D + "/w*_s*.npy")):
        s = int(re.search(r"_s(\d+)", f).group(1))
        for e in np.load(f, allow_pickle=True): (te if s < test_from else tr)[int(e["n"])].append(e)
    return tr, te
def pack(ex):
    if not ex: return None
    n = int(ex[0]["n"]); B = len(ex)
    rg = np.stack([e["ranges"] for e in ex]); val = np.stack([e["values"] for e in ex])
    board = np.zeros((B, 52), np.float32)
    for i, e in enumerate(ex): board[i, e["board"].astype(int)] = 1
    spr = np.log(np.array([e["spr"] for e in ex], np.float32))[:, None]
    return dict(n=n, rg=rg, val=val, board=board, spr=spr)
tr, te = load()
rs = np.random.RandomState(0)
train = {}
for n, k in ((2, n2), (3, n3), (4, n4)):
    if k > 0:
        ex = tr[n]; idx = rs.permutation(len(ex))[:k]; train[n] = pack([ex[i] for i in idx])
test = {n: pack(te[n]) for n in (2, 3, 4, 5) if te[n]}
print(tag, "train", {n: len(d["rg"]) for n, d in train.items()}, "test", {n: len(d["rg"]) for n, d in test.items()}, flush=True)

H = 384
def init(key):
    def lin(k, i, o): return dict(w=jax.random.normal(k, (i, o)) * np.sqrt(2.0 / i), b=jnp.zeros(o))
    ks = jax.random.split(key, 6); fin = 1326 + 1326 + 52 + 4
    return dict(e1=lin(ks[0], fin, 512), e2=lin(ks[1], 512, H), h1=lin(ks[2], 3 * H + 52 + 5, 640), h2=lin(ks[3], 640, 640), h3=lin(ks[4], 640, 1326))
def ap(l, x): return x @ l["w"] + l["b"]
def forward(p, rg, board, spr):
    B, N, _ = rg.shape
    tot = jnp.sum(rg, -1, keepdims=True); rn = rg / jnp.maximum(tot, 1e-6) * 100.0
    pos = jnp.arange(N, dtype=jnp.float32)
    feats = jnp.stack([pos / 5.0, (N - 1 - pos) / 5.0], -1)[None].repeat(B, 0)            # seats before / after
    x = jnp.concatenate([rn, (rg > 0).astype(jnp.float32), board[:, None].repeat(N, 1), feats, spr[:, None].repeat(N, 1), jnp.log(tot / 100.0 + 1e-3)], -1)
    e = jax.nn.relu(ap(p["e2"], jax.nn.relu(ap(p["e1"], x))))                                  # B,N,H
    s = jnp.sum(e, 1, keepdims=True) - e
    big = jnp.where(jnp.eye(N, dtype=bool)[None, :, :, None], -1e9, e[:, None].repeat(N, 1))  # B,hero,other,H
    m = jnp.max(big, 2)
    hx = jnp.concatenate([e, s, m, board[:, None].repeat(N, 1), feats, spr[:, None].repeat(N, 1), jnp.full((B, N, 2), 0.0).at[:, :, 0].set((N - 1) / 5.0)], -1)
    return ap(p["h3"], jax.nn.relu(ap(p["h2"], jax.nn.relu(ap(p["h1"], hx)))))                 # B,N,1326
def loss_fn(p, rg, val, board, spr):
    pred = forward(p, rg, board, spr); mask = (rg > 0).astype(jnp.float32)
    return jnp.sum(optax.huber_loss(pred, val, delta=0.1) * mask) / jnp.sum(mask)
@jax.jit
def err_fn(p, rg, val, board, spr):
    pred = forward(p, rg, board, spr); w = rg / jnp.maximum(jnp.sum(rg, -1, keepdims=True), 1e-6)
    return jnp.sum(jnp.abs(pred - val) * w, -1)                                                # B,N
def evaluate(p, d):
    out = []
    for i in range(0, len(d["rg"]), 256):
        sl = slice(i, i + 256); out.append(np.asarray(err_fn(p, d["rg"][sl], d["val"][sl], d["board"][sl], d["spr"][sl])))
    return float(np.concatenate(out).mean() * 100)
BS = 96
steps_per_epoch = sum(len(d["rg"]) for d in train.values()) // BS
sched = optax.warmup_cosine_decay_schedule(0.0, 1e-3, 200, max(steps_per_epoch * epochs, 400), 1e-5)
opt = optax.chain(optax.clip_by_global_norm(1.0), optax.adamw(sched, weight_decay=1e-5))
params = init(jax.random.PRNGKey(0)); state = opt.init(params)
@jax.jit
def step(p, st, rg, val, board, spr):
    l, g = jax.value_and_grad(loss_fn)(p, rg, val, board, spr); up, st = opt.update(g, st, p); return optax.apply_updates(p, up), st, l
sizes = np.array([len(train[n]["rg"]) for n in train], float); ns = list(train)
t0 = time.time()
for ep in range(epochs):
    for _ in range(steps_per_epoch):
        n = ns[rs.choice(len(ns), p=sizes / sizes.sum())]; d = train[n]; idx = rs.randint(0, len(d["rg"]), BS)
        params, state, l = step(params, state, d["rg"][idx], d["val"][idx], d["board"][idx], d["spr"][idx])
    if ep % 5 == 4 or ep == epochs - 1:
        print(tag, f"epoch {ep+1} loss {float(l):.5f} " + " ".join(f"test{n} {evaluate(params, test[n]):.2f}%" for n in test) + f" ({time.time()-t0:.0f}s)", flush=True)
base = {n: float((np.abs(d["val"] - (np.sum(d["val"] * d["rg"], -1, keepdims=True) / np.maximum(np.sum(d["rg"], -1, keepdims=True), 1e-6))) * d["rg"] / np.maximum(np.sum(d["rg"], -1, keepdims=True), 1e-6)).sum(-1).mean() * 100) for n, d in test.items()}
print(tag, "FINAL " + " ".join(f"test{n} {evaluate(params, test[n]):.2f}%" for n in test) + " | no network, every hand given its range's true average: " + " ".join(f"{n}p {b:.2f}%" for n, b in base.items()), flush=True)
