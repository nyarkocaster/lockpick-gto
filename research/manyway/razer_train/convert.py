"""Turn kept river starts (harvest text files) into training records with nturn22.exe.
Usage: python convert.py PROCESSES
Reads ..\\manyway_harvest\\harvest_w0..7.txt (first run, finished) and ..\\manyway_harvest_deep\\harvest_w20..27.txt
(deep run, still growing: only whole spots present now are taken; run again later to add the rest).
Writes rec\\A_w<k>.bin and rec\\D_w<k>.bin plus a .json beside each with how far it got, so it can be stopped and resumed."""
import os, sys, json, subprocess, time, multiprocessing as mp
HERE = os.path.dirname(os.path.abspath(__file__)); REC = os.path.join(HERE, os.environ.get("MW_REC", "rec")); EXE = os.path.join(HERE, os.environ.get("MW_EXE", "nturn22.exe"))
JOBS = [(os.path.join(HERE, "..", "manyway_harvest", f"harvest_w{k}.txt"), os.path.join(REC, f"A_w{k}.bin")) for k in range(8)] + \
       [(os.path.join(HERE, "..", "manyway_harvest_deep", f"harvest_w{k}.txt"), os.path.join(REC, f"D_w{k}.bin")) for k in range(20, 28)]
def run(job):
    src, out = job; st = out + ".json"; tmp = out + ".tmp"; name = os.path.basename(out)
    if not os.path.exists(src): return name, 0, "no source"
    s = {"starts": 0, "out_bytes": 0, "in_offset": 0}
    if os.path.exists(st): s = json.load(open(st))
    if os.path.exists(out):
        with open(out, "r+b") as f: f.truncate(s["out_bytes"])     # drop anything written after the last saved point
    elif s["out_bytes"]: s = {"starts": 0, "out_bytes": 0, "in_offset": 0}
    env = dict(os.environ, NT_REC=out); n0 = s["starts"]; t0 = time.time()
    with open(src, "rb") as f:
        f.seek(s["in_offset"]); chunk = []
        while True:
            pos = f.tell(); line = f.readline()
            if not line: break
            if line.strip() == b"#END":
                with open(tmp, "wb") as g: g.writelines(chunk)
                subprocess.run([EXE, tmp, "0"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000)
                chunk = []; s["starts"] += 1; s["in_offset"] = f.tell()
                if s["starts"] % 500 == 0:
                    s["out_bytes"] = os.path.getsize(out) if os.path.exists(out) else 0; json.dump(s, open(st, "w"))
                    with open(os.path.join(REC, "progress_" + name + ".txt"), "w") as p: p.write(f"{s['starts']} starts, {s['out_bytes']} bytes, {(s['starts']-n0)/(time.time()-t0):.1f} starts a second\n")
            else: chunk.append(line)
    s["out_bytes"] = os.path.getsize(out) if os.path.exists(out) else 0; json.dump(s, open(st, "w"))
    if os.path.exists(tmp): os.remove(tmp)
    return name, s["starts"], f"{s['out_bytes']} bytes"
if __name__ == "__main__":
    import shutil
    need = float(os.environ.get("MW_NEED_GB", "0")); free = shutil.disk_usage(HERE).free / 1e9
    if free < need:
        open(os.path.join(HERE, "convert_log.txt"), "a").write(f"NOT STARTED {time.ctime()}: {free:.0f} GB free on this drive, {need:.0f} GB wanted\n"); sys.exit(1)
    os.makedirs(REC, exist_ok=True); n = int(sys.argv[1]) if len(sys.argv) > 1 else 3; t0 = time.time()
    with open(os.path.join(HERE, "convert_log.txt"), "a") as log:
        log.write(f"started {time.ctime()} with {n} processes, {os.path.basename(EXE)} into {os.path.basename(REC)}, {free:.0f} GB free\n"); log.flush()
        with mp.Pool(n) as pool:
            for name, starts, note in pool.imap_unordered(run, JOBS): log.write(f"{name}: {starts} starts, {note} ({time.time()-t0:.0f} s)\n"); log.flush()
        log.write(f"finished {time.ctime()}\n")
