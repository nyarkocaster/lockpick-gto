#!/usr/bin/env python3
"""Train the any-player hand-by-hand network on records written by nturn (river starts from full turn solves).
Usage: train3.py tag epochs init.bin out.bin file1.bin [file2.bin ...]  (last 8% of each file is held back)"""
import sys, os, time, numpy as np, jax, jax.numpy as jnp, optax
tag, epochs, init_path, out_path, files = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5:]
K = 64; NF = int(os.environ.get("NF", "11")); SV = int(os.environ.get("SV", "43")); REC = 4 + 6 * SV + K * (NF + 2); HH = int(os.environ.get("HH", "64")); MASK = [int(x) for x in os.environ.get("MASKF", "").split(",") if x]; E1, EE, C1, CC = [int(x) for x in os.environ.get("DIMS", "96,64,128,64").split(",")]
if os.environ.get("TESTFILES"):
    STRIDE = int(os.environ.get("STRIDE", "1")); OFF = int(os.environ.get("STRIDE_OFF", "0"))
    full = [os.path.getsize(f) // (4 * REC) for f in files]; pre = float(os.environ.get("PREFIX", "1")); sizes = [len(range(OFF, int(n * pre), STRIDE)) for n in full]
    tr = np.empty((sum(sizes), REC), np.float32); o = 0
    for f, n, nf in zip(files, sizes, full): tr[o:o + n] = np.memmap(f, np.float32, mode="r", shape=(nf, REC))[OFF:int(nf * pre):STRIDE]; o += n
    te = np.concatenate([np.fromfile(f, np.float32).reshape(-1, REC) for f in os.environ["TESTFILES"].split(",")])
else:
    tr, te = [], []
    for f in files:
        a = np.fromfile(f, np.float32); a = a[: len(a) // REC * REC].reshape(-1, REC); a = a[: int(len(a) * float(os.environ.get('PREFIX', '1')))]; cut = int(len(a) * 0.92); tr.append(a[:cut]); te.append(a[cut:])
    tr = np.concatenate(tr); te = np.concatenate(te)
if os.environ.get("LIMIT"):
    tr = tr[np.sort(np.random.RandomState(1).permutation(len(tr))[: int(os.environ["LIMIT"])])]
def split(a):
    ni = a[:, 0].astype(np.int32); hi = a[:, 1].astype(np.int32); spr = a[:, 2:3]; npl = a[:, 3].astype(np.int32)
    seat = a[:, 4:4 + 6 * SV].reshape(-1, 6, SV); hands = a[:, 4 + 6 * SV:].reshape(-1, K, NF + 2)
    if MASK:
        hands = hands.copy()
        for m in MASK: hands[..., m] = 0
    return dict(ni=ni, hi=hi, spr=spr, npl=npl, seat=seat, feat=hands[..., :NF], diff=hands[..., NF], w=hands[..., NF + 1])
TR, TE = split(tr), split(te)
print(tag, "records: train", len(tr), "held back", len(te), "| by players left:", {int(k): int((TR["ni"] == k).sum()) for k in np.unique(TR["ni"])}, flush=True)
def load(path):
    w = np.fromfile(path, np.float32); o = 0; p = {}
    for k, (i, n) in (("e1", (SV, E1)), ("e2", (E1, EE)), ("c1", (3 * EE + 4, C1)), ("c2", (C1, CC)), ("h1", (NF + CC, HH)), ("h2", (HH, HH)), ("h3", (HH, 1))):
        p[k] = dict(w=jnp.array(w[o:o + i * n].reshape(i, n)), b=jnp.array(w[o + i * n:o + i * n + n])); o += i * n + n
    return p
def fresh(key):
    def lin(k, i, o): return dict(w=jax.random.normal(k, (i, o)) * np.sqrt(2.0 / i), b=jnp.zeros(o))
    ks = jax.random.split(key, 8)
    return dict(e1=lin(ks[0], SV, E1), e2=lin(ks[1], E1, EE), c1=lin(ks[2], 3 * EE + 4, C1), c2=lin(ks[3], C1, CC), h1=lin(ks[4], NF + CC, HH), h2=lin(ks[5], HH, HH), h3=lin(ks[6], HH, 1))
params = load(init_path) if init_path != "none" else fresh(jax.random.PRNGKey(0))
def ap(l, x): return x @ l["w"] + l["b"]
def forward(p, feat, seat, spr, ni, hi):
    B = feat.shape[0]; e = jax.nn.relu(ap(p["e2"], jax.nn.relu(ap(p["e1"], seat))))                 # B,6,64
    idx = jnp.arange(6)[None]; other = (idx < ni[:, None]) & (idx != hi[:, None])
    s = jnp.sum(jnp.where(other[..., None], e, 0.0), 1); m = jnp.max(jnp.where(other[..., None], e, -1e30), 1)
    eh = jnp.take_along_axis(e, hi[:, None, None].repeat(EE, 2), 1)[:, 0]; sh = jnp.take_along_axis(seat, hi[:, None, None].repeat(SV, 2), 1)[:, 0]
    cx = jnp.concatenate([eh, s, m, sh[:, SV - 3:SV - 1], spr, ((ni - 1) / 5.0)[:, None]], -1)
    c = jax.nn.relu(ap(p["c2"], jax.nn.relu(ap(p["c1"], cx))))
    x = jnp.concatenate([feat, c[:, None].repeat(K, 1)], -1)
    return ap(p["h3"], jax.nn.relu(ap(p["h2"], jax.nn.relu(ap(p["h1"], x)))))[..., 0]
SW = float(os.environ.get("SW", "0")); RW = float(os.environ.get("RW", "0"))
def loss_fn(p, d):
    mask = (d["w"] > 0).astype(jnp.float32) * (1.0 + SW * d["feat"][..., 17] ** 2)
    if RW: mask = mask * (d["w"] / jnp.maximum(jnp.mean(d["w"], -1, keepdims=True), 1e-9)) ** RW
    return jnp.sum(optax.huber_loss(forward(p, d["feat"], d["seat"], d["spr"], d["ni"], d["hi"]), d["diff"], delta=0.05) * mask) / jnp.sum(mask)
@jax.jit
def err_fn(p, d):
    mask = (d["w"] > 0).astype(jnp.float32); pred = forward(p, d["feat"], d["seat"], d["spr"], d["ni"], d["hi"]); wt = d["w"] * mask
    return jnp.sum(jnp.abs(pred - d["diff"]) * wt, -1) / jnp.maximum(jnp.sum(wt, -1), 1e-9), jnp.sum(jnp.abs(d["diff"]) * wt, -1) / jnp.maximum(jnp.sum(wt, -1), 1e-9)
def take(d, sl): return {k: v[sl] for k, v in d.items() if k != "npl"}
def evaluate(p, d):
    a, b = [], []
    for i in range(0, len(d["ni"]), 2048): x, y = err_fn(p, take(d, slice(i, i + 2048))); a.append(np.asarray(x)); b.append(np.asarray(y))
    a, b = np.concatenate(a), np.concatenate(b)
    return {int(k): (float(a[d["ni"] == k].mean() * 100), float(b[d["ni"] == k].mean() * 100)) for k in np.unique(d["ni"])}
BS = 256; spe = max(len(tr) // BS, 50); sched = optax.warmup_cosine_decay_schedule(0.0, 1e-3, 100, max(spe * epochs, 300), 1e-5)
opt = optax.chain(optax.clip_by_global_norm(1.0), optax.adam(sched)); state = opt.init(params)
@jax.jit
def step(p, st, d):
    l, g = jax.value_and_grad(loss_fn)(p, d); up, st = opt.update(g, st, p); return optax.apply_updates(p, up), st, l
fmt = lambda r: " ".join(f"{k} left: {v[0]:.2f}% (share alone {v[1]:.2f}%)" for k, v in r.items())
print(tag, "before training:", fmt(evaluate(params, TE)), flush=True)
rs = np.random.RandomState(0); t0 = time.time()
for ep in range(epochs):
    for _ in range(spe): params, state, l = step(params, state, take(TR, np.sort(rs.randint(0, len(tr), BS))))
    if ep % 5 == 4 or ep == epochs - 1: print(tag, f"epoch {ep+1}:", fmt(evaluate(params, TE)), f"({time.time()-t0:.0f}s)", flush=True)
sub = np.sort(rs.permutation(len(tr))[:5000]); print(tag, "on its own training records:", fmt(evaluate(params, {k: v[sub] for k, v in TR.items()})), flush=True)
with open(out_path, "wb") as f:
    for k in ("e1", "e2", "c1", "c2", "h1", "h2", "h3"): np.asarray(params[k]["w"], np.float32).tofile(f); np.asarray(params[k]["b"], np.float32).tofile(f)
