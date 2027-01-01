"""Train the any-number-of-players river value network on records (PyTorch, graphics card if present).
Usage: python train.py TAG STEPS INIT(none|file.bin) OUT.bin  [env: DIMS=E1,EE,C1,CC  HH=..  BATCH=..  LR=..  TRAIN=glob;glob  TEST=name:glob;glob,name:glob]
Same network layout and weight-file order as research/manyway/train3.py, so nturnc reads the result."""
import os, sys, glob, time, math, threading, queue, numpy as np, torch, torch.nn as nn
tag, steps, init_path, out_path = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
HERE = os.path.dirname(os.path.abspath(__file__)); K = 64; NF = int(os.environ.get("NF", "22")); SV = int(os.environ.get("SV", "43")); REC = 4 + 6 * SV + K * (NF + 2)
E1, EE, C1, CC = [int(x) for x in os.environ.get("DIMS", "256,128,512,256").split(",")]; HH = int(os.environ.get("HH", "256"))
BATCH = int(os.environ.get("BATCH", "1024")); LR = float(os.environ.get("LR", "1e-3")); EVERY = int(os.environ.get("EVERY", "5000"))
dev = "cuda" if torch.cuda.is_available() else "cpu"
LOG = open(os.path.join(HERE, f"train_{tag}.log"), "a")
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()
def files(spec): return sorted(f for g in spec.split(";") if g for f in glob.glob(os.path.join(HERE, g)))
def mm(f): return np.memmap(f, np.float32, mode="r", shape=(os.path.getsize(f) // (4 * REC), REC))
train_files = files(os.environ.get("TRAIN", "rec/A_w*.bin;rec/D_w2[0-6].bin")); maps = [mm(f) for f in train_files]; sizes = np.array([len(m) for m in maps]); cum = np.concatenate([[0], np.cumsum(sizes)]); NTR = int(cum[-1])
train2_files = files(os.environ.get("TRAIN2", "")); maps2 = [mm(f) for f in train2_files]; cum2 = np.concatenate([[0], np.cumsum([len(m) for m in maps2])]).astype(np.int64); NTR2 = int(cum2[-1]); P2 = float(os.environ.get("P2", "0.3")) if NTR2 else 0.0   # second set: share P2 of every batch
DMAX = float(os.environ.get("DMAX", "1e9"))   # hand entries whose label is further than this from showdown share are ignored (broken thin-line records)
tests = {}
for part in os.environ.get("TEST", "old:test/r22_*.bin,deep:rec/D_w27.bin").split(","):
    name, spec = part.split(":"); fs = files(spec)
    if fs: tests[name] = np.concatenate([np.asarray(mm(f)) for f in fs])
say(tag, "device", dev, torch.cuda.get_device_name(0) if dev == "cuda" else "", "| train records", NTR, "from", len(train_files), "files | tests", {k: len(v) for k, v in tests.items()}, "| dims", (E1, EE, C1, CC, HH), "batch", BATCH, "steps", steps, "| second set", NTR2, "records, share", P2, "| label limit", DMAX)
def split(a):
    a = torch.from_numpy(np.ascontiguousarray(a))
    ni = a[:, 0].long(); hi = a[:, 1].long(); spr = a[:, 2:3]; seat = a[:, 4:4 + 6 * SV].reshape(-1, 6, SV); h = a[:, 4 + 6 * SV:].reshape(-1, K, NF + 2)
    w = h[..., NF + 1] * (h[..., NF].abs() <= DMAX) * torch.isfinite(h[..., NF]); diff = torch.nan_to_num(h[..., NF], 0.0, 0.0, 0.0).clamp(-DMAX, DMAX)
    return dict(ni=ni, hi=hi, spr=spr, seat=seat, feat=h[..., :NF], diff=diff, w=w)
class Net(nn.Module):
    def __init__(s):
        super().__init__(); s.e1 = nn.Linear(SV, E1); s.e2 = nn.Linear(E1, EE); s.c1 = nn.Linear(3 * EE + 4, C1); s.c2 = nn.Linear(C1, CC); s.h1 = nn.Linear(NF + CC, HH); s.h2 = nn.Linear(HH, HH); s.h3 = nn.Linear(HH, 1)
        for l in (s.e1, s.e2, s.c1, s.c2, s.h1, s.h2, s.h3): nn.init.normal_(l.weight, std=math.sqrt(2.0 / l.in_features)); nn.init.zeros_(l.bias)
    def forward(s, d):
        seat, ni, hi = d["seat"], d["ni"], d["hi"]; B = seat.shape[0]; r = torch.relu
        e = r(s.e2(r(s.e1(seat))))                                               # B,6,EE
        idx = torch.arange(6, device=seat.device)[None]; other = (idx < ni[:, None]) & (idx != hi[:, None])
        sm = torch.where(other[..., None], e, torch.zeros_like(e)).sum(1); mx = torch.where(other[..., None], e, torch.full_like(e, -1e30)).max(1).values
        ar = torch.arange(B, device=seat.device); eh = e[ar, hi]; sh = seat[ar, hi]
        cx = torch.cat([eh, sm, mx, sh[:, SV - 3:SV - 1], d["spr"], ((ni - 1) / 5.0)[:, None]], -1)
        c = r(s.c2(r(s.c1(cx))))
        x = torch.cat([d["feat"], c[:, None].expand(-1, K, -1)], -1)
        return s.h3(r(s.h2(r(s.h1(x)))))[..., 0]
ORDER = ("e1", "e2", "c1", "c2", "h1", "h2", "h3")
def save(net, path):
    with open(path, "wb") as f:
        for k in ORDER: l = getattr(net, k); l.weight.detach().cpu().numpy().T.astype(np.float32).tofile(f); l.bias.detach().cpu().numpy().astype(np.float32).tofile(f)   # file order is (inputs, outputs)
def load(net, path):
    w = np.fromfile(path, np.float32); o = 0
    for k in ORDER:
        l = getattr(net, k); i, n = l.in_features, l.out_features
        l.weight.data = torch.from_numpy(w[o:o + i * n].reshape(i, n).T.copy()); o += i * n; l.bias.data = torch.from_numpy(w[o:o + n].copy()); o += n
    assert o == len(w), "weight file does not match DIMS/HH"
net = Net()
if init_path != "none": load(net, os.path.join(HERE, init_path))
net.to(dev)
@torch.no_grad()
def evaluate(a):
    net.eval(); errs, bases, nis = [], [], []
    for i in range(0, len(a), 4096):
        d = {k: v.to(dev) for k, v in split(a[i:i + 4096]).items()}; wt = d["w"] * (d["w"] > 0); den = wt.sum(-1).clamp_min(1e-9)
        errs.append((((net(d) - d["diff"]).abs() * wt).sum(-1) / den).cpu()); bases.append(((d["diff"].abs() * wt).sum(-1) / den).cpu()); nis.append(d["ni"].cpu())
    e, b, n = torch.cat(errs), torch.cat(bases), torch.cat(nis); net.train()
    return " ".join(f"{int(k)} left: {float(e[n == k].mean()) * 100:.2f}% (share alone {float(b[n == k].mean()) * 100:.2f}%)" for k in torch.unique(n))
def report(label):
    for name, a in tests.items(): say(tag, label, f"[{name}]", evaluate(a))
q = queue.Queue(maxsize=8)
def loader(seed):
    rs = np.random.RandomState(seed)
    while True:
        n2 = int(round(BATCH * P2)); idx = np.sort(rs.randint(0, NTR, BATCH - n2)); fi = np.searchsorted(cum, idx, side="right") - 1; parts = []
        for j in np.unique(fi): parts.append(np.asarray(maps[j][idx[fi == j] - cum[j]]))
        if n2:
            idx = np.sort(rs.randint(0, NTR2, n2)); fi = np.searchsorted(cum2, idx, side="right") - 1
            for j in np.unique(fi): parts.append(np.asarray(maps2[j][idx[fi == j] - cum2[j]]))
        q.put(split(np.concatenate(parts)))
for s in range(3): threading.Thread(target=loader, args=(s,), daemon=True).start()
opt = torch.optim.Adam(net.parameters(), lr=LR); warm = 200
def lr_at(t): return LR * t / warm if t < warm else 1e-5 + (LR - 1e-5) * 0.5 * (1 + math.cos(math.pi * (t - warm) / max(steps - warm, 1)))
huber = nn.HuberLoss(reduction="none", delta=0.05)
report("before training"); t0 = time.time(); run = 0.0
for t in range(1, steps + 1):
    d = {k: v.to(dev, non_blocking=True) for k, v in q.get().items()}
    for g in opt.param_groups: g["lr"] = lr_at(t)
    mask = (d["w"] > 0).float(); loss = (huber(net(d), d["diff"]) * mask).sum() / mask.sum()
    opt.zero_grad(set_to_none=True); loss.backward(); nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); run = 0.98 * run + 0.02 * loss.item()
    if t % EVERY == 0 or t == steps:
        report(f"step {t} ({time.time() - t0:.0f} s, {(time.time() - t0) / t * 1000:.0f} ms a step, loss {run:.6f})"); save(net, os.path.join(HERE, out_path))
sub = np.sort(np.random.RandomState(9).randint(0, NTR, 8192)); fi = np.searchsorted(cum, sub, side="right") - 1
say(tag, "on its own training records:", evaluate(np.concatenate([np.asarray(maps[j][sub[fi == j] - cum[j]]) for j in np.unique(fi)])))
say(tag, "done", time.ctime())
