//! Harvest of river starts for the many-way network (theory chat, experiment).
//! Makes random three-player turn spots, solves each with `pontiac solve --export-rivers`,
//! and keeps the river starts that pass the filters as plain text in one file.
//! Usage: harvest PONTIAC_EXE WORKER COUNT [KEEP] [deep] [SECONDS]
//! Files written beside the current folder: harvest_w<WORKER>.txt (starts), harvest_w<WORKER>.log (one line a spot).
use std::fs; use std::io::Write; use std::process::Command;
const R: &str = "23456789TJQKA"; const S: &str = "cdhs";
struct Rng(u64);
impl Rng { fn next(&mut self) -> u64 { self.0 ^= self.0 << 13; self.0 ^= self.0 >> 7; self.0 ^= self.0 << 17; self.0 }
    fn unit(&mut self) -> f64 { (self.next() >> 11) as f64 / (1u64 << 53) as f64 }
    fn range(&mut self, a: f64, b: f64) -> f64 { a + (b - a) * self.unit() } }
fn chen(a: usize, b: usize, suited: bool) -> f64 {
    let (hi, lo) = (a.max(b), a.min(b));
    let mut s = match hi { 12 => 10.0, 11 => 8.0, 10 => 7.0, 9 => 6.0, _ => (hi as f64 + 2.0) / 2.0 };
    if a == b { return (2.0 * s).max(5.0); }
    if suited { s += 2.0; }
    let gap = hi - lo - 1; s -= match gap { 0 => 0.0, 1 => 1.0, 2 => 2.0, 3 => 4.0, _ => 5.0 };
    if gap <= 1 && hi < 10 { s += 1.0; }
    s
}
fn classes() -> Vec<(String, usize)> {
    let r: Vec<char> = R.chars().collect(); let mut v: Vec<(f64, String, usize)> = vec![];
    for a in 0..13 { for b in 0..=a {
        if a == b { v.push((chen(a, b, false), format!("{}{}", r[a], r[a]), 6)); }
        else { v.push((chen(a, b, true), format!("{}{}s", r[a], r[b]), 4)); v.push((chen(a, b, false), format!("{}{}o", r[a], r[b]), 12)); } } }
    v.sort_by(|x, y| y.0.partial_cmp(&x.0).unwrap()); v.into_iter().map(|(_, n, c)| (n, c)).collect()
}
// wide ranges with soft edges, as in real limped and single-raised pots: full weight for the core, then a ramp down past the edge
fn make_range_wide(rng: &mut Rng, cl: &[(String, usize)]) -> String {
    loop {
        let top = rng.range(0.12, 0.60); let edge = rng.range(0.03, 0.15); let cut = if rng.unit() < 0.35 { rng.range(0.0, 0.06) } else { 0.0 };
        let (mut out, mut seen) = (vec![], 0usize);
        for (name, n) in cl { let frac = seen as f64 / 1326.0; seen += n;
            let mut wt = if frac < cut { rng.range(0.0, 0.5) } else if frac <= top - edge { 1.0 } else if frac <= top + edge { 1.0 - 0.9 * (frac - (top - edge)) / (2.0 * edge) } else { 0.0 };
            wt *= rng.range(0.6, 1.0); if rng.unit() < 0.05 { wt = 0.0; }
            if wt >= 0.05 { out.push(format!("{}:{:.2}", name, wt)); } }
        if out.len() >= 10 { return out.join(","); }
    }
}
fn make_range(rng: &mut Rng, cl: &[(String, usize)]) -> String {
    loop {
        let top = rng.range(0.05, 0.20); let cut = if rng.unit() < 0.3 { rng.range(0.0, 0.03) } else { 0.0 };
        let (mut out, mut seen) = (vec![], 0usize);
        for (name, n) in cl { let frac = seen as f64 / 1326.0; seen += n; if frac >= cut && frac <= top && rng.unit() >= 0.08 { out.push(name.clone()); } }
        if out.len() >= 6 { return out.join(","); }
    }
}
fn card(s: &str) -> usize { let c: Vec<char> = s.chars().collect(); R.find(c[0]).unwrap() * 4 + S.find(c[1]).unwrap() }
fn main() {
    let a: Vec<String> = std::env::args().collect();
    if a.len() < 4 { eprintln!("harvest PONTIAC_EXE WORKER COUNT [KEEP]"); std::process::exit(1); }
    let (exe, w, count) = (a[1].clone(), a[2].parse::<u64>().unwrap(), a[3].parse::<u64>().unwrap()); let keep = a.get(4).cloned().unwrap_or("300".into());
    let (raw, log, spot, out, exdir) = (format!("harvest_w{w}.txt"), format!("harvest_w{w}.log"), format!("harvest_w{w}_spot.json"), format!("harvest_w{w}_out.json"), format!("harvest_w{w}_ex"));
    let done = fs::read_to_string(&log).map(|t| t.lines().count() as u64).unwrap_or(0);
    let cl = classes(); let rch: Vec<char> = R.chars().collect(); let sch: Vec<char> = S.chars().collect();
    let pairs: Vec<(usize, usize)> = (0..52).flat_map(|x| ((x + 1)..52).map(move |y| (x, y))).collect();
    for i in done..count {
        if std::path::Path::new("harvest_stop").exists() { break; }   // make an empty file of this name to stop cleanly after the spot in hand
        let t0 = std::time::Instant::now();
        let mut rng = Rng((w + 1).wrapping_mul(0x9E3779B97F4A7C15) ^ (i + 1).wrapping_mul(0xD1B54A32D192ED03) | 1); for _ in 0..8 { rng.next(); }
        let mut cards: Vec<usize> = vec![]; while cards.len() < 4 { let c = (rng.unit() * 52.0) as usize; if !cards.contains(&c) { cards.push(c); } }
        let board: String = cards.iter().map(|&c| format!("{}{}", rch[c / 4], sch[c % 4])).collect();
        let deep_ = a.get(5).map(|x| x == "deep").unwrap_or(false); let mk = |r: &mut Rng| if deep_ { make_range_wide(r, &cl) } else { make_range(r, &cl) };
        let deep = a.get(5).map(|x| x == "deep").unwrap_or(false);
        let spr = (rng.range(1f64.ln(), if deep { 35f64 } else { 10f64 }.ln())).exp(); let stack = (10.0 * spr * 100.0).round() / 100.0;
        let names = ["SB", "BB", "BTN"];
        let mut sp = serde_json::json!({"players": names, "stacks_bb": {"SB": stack, "BB": stack, "BTN": stack}, "pot_bb": 10.0, "board": board,
            "ranges": {"SB": mk(&mut rng), "BB": mk(&mut rng), "BTN": mk(&mut rng)},
            "bet_tree": {"turn": {"bet": [0.33, 0.75], "raise": ["60%"]}, "river": {"bet": [0.33, 0.75], "raise": ["60%"]}, "max_raises": 2, "allin_spr": 1.0},
            "target_exploitability_pct": 0.2, "max_seconds": a.get(6).and_then(|x| x.parse::<u64>().ok()).unwrap_or(if deep { 700 } else { 400 }), "threads": 1});
        let two = rng.unit() < 0.25; if two { sp["folded"] = serde_json::json!([names[(rng.unit() * 3.0) as usize % 3]]); }
        fs::write(&spot, sp.to_string()).unwrap(); let _ = fs::remove_dir_all(&exdir);
        let st = Command::new(&exe).args(["solve", &spot, "-o", &out, "--export-rivers", &exdir, "--export-keep", &keep, "--export-seed", &i.to_string()]).output();
        let mut kept = 0usize; let mut found = 0usize; let mut acc = String::from("?");
        if let (Ok(o), Ok(idx)) = (st, fs::read_to_string(format!("{exdir}/index.json"))) {
            let _ = o; let idx: serde_json::Value = serde_json::from_str(&idx).unwrap(); let bin = fs::read(format!("{exdir}/starts.bin")).unwrap();
            let f = |n: usize, row: usize, h: usize| -> f32 { let o = ((n * 6 + row) * 1326 + h) * 4; f32::from_le_bytes([bin[o], bin[o + 1], bin[o + 2], bin[o + 3]]) };
            if let Ok(s) = fs::read_to_string(&out) { if let Ok(v) = serde_json::from_str::<serde_json::Value>(&s) { acc = v["exploitability_pct"].to_string(); } }
            let mut fh = fs::OpenOptions::new().create(true).append(true).open(&raw).unwrap(); let recs = idx["records"].as_array().unwrap(); found = recs.len();
            for r in recs {
                let ins: Vec<usize> = (0..3).filter(|&p| r["in_hand"][p].as_bool().unwrap()).collect(); if ins.len() < 2 { continue; }
                let beh: Vec<f64> = ins.iter().map(|&p| r["behind_bb"][p].as_f64().unwrap()).collect();
                let (mx, mn) = (beh.iter().cloned().fold(f64::MIN, f64::max), beh.iter().cloned().fold(f64::MAX, f64::min));
                if mx - mn > 1e-6 || mn <= 1e-6 { continue; }
                if ins.iter().any(|&p| r["range_left"][p].as_f64().unwrap_or(0.0) < 0.02) { continue; }
                let n = r["n"].as_u64().unwrap() as usize; let bd: Vec<usize> = r["board"].as_array().unwrap().iter().map(|c| card(c.as_str().unwrap())).collect();
                let mut t = format!("{} {} {}\n{} {} {} {}\n", ins.len(), r["pot_bb"], beh[0], bd[0], bd[1], bd[2], bd[3]); let mut vals = String::new();
                for &p in &ins {
                    let hs: Vec<usize> = (0..1326).filter(|&h| f(n, p, h) > 0.0).collect(); t.push_str(&format!("{}\n", hs.len()));
                    for &h in &hs { t.push_str(&format!("{} {} {:.6}\n", pairs[h].0, pairs[h].1, f(n, p, h))); let v = f(n, 3 + p, h); if v.is_nan() { vals.push_str("-1e9 "); } else { vals.push_str(&format!("{:.6} ", v)); } }
                    vals.push('\n');
                }
                t.push_str(&format!("{}\n{}#END\n", bd[4], vals)); fh.write_all(t.as_bytes()).unwrap(); kept += 1;
            }
        }
        let _ = fs::remove_dir_all(&exdir);
        let mut lf = fs::OpenOptions::new().create(true).append(true).open(&log).unwrap();
        writeln!(lf, "spot {i} board {board} stack {spr:.1} pots {} players accuracy {acc}% {:.0}s starts kept {kept} of {found}", if two { "two" } else { "three" }, t0.elapsed().as_secs_f64()).unwrap();
    }
}
