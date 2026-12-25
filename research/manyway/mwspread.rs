//! Does a three-player solve depend on the run? Solves the same spot from different update orders
//! and different starting regrets, and reports how far the answers are apart: values, first-decision
//! frequencies, and what happens when seats take their strategies from different runs.
use multiway::game::*;
use multiway::study::*;

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 { self.0 ^= self.0 << 13; self.0 ^= self.0 >> 7; self.0 ^= self.0 << 17; self.0 }
    fn unit(&mut self) -> f64 { (self.next() >> 11) as f64 / (1u64 << 53) as f64 }
}

fn spec(board: &str, r: [&str; 3], pot: f64, stack: f64, hu: bool) -> Spec3 {
    Spec3 { folded: [false, false, hu], min_bet: 0.0, ranges: [r[0].into(), r[1].into(), r[2].into()], board: board.into(), pot, stack,
        bet_sizes: "33%, 75%".into(), raise_sizes: "60%".into(), max_raises: 3, allin_spr: 1.0, accuracy_pct: 0.0, max_iter: 0, leaks: vec![],
        flop_bet_sizes: String::new(), flop_max_raises: 0, turn_bet_sizes: String::new(), turn_max_raises: 0, threads: 0, turn_cards: 0, river_cards: 0,
        stacks: None, rake_rate: 0.0, rake_cap: 0.0, raise_mults: String::new(), max_seconds: 0.0, ..Default::default() }
}

#[derive(Clone)]
struct Snap { ev: [f64; 3], gain: [f64; 3], strat: Vec<Vec<f32>>, hv: [Vec<f32>; 3], hw: [Vec<f32>; 3] }

fn snap(g: &Game) -> Snap {
    let e = g.evaluate();
    let strat = (0..g.nodes.len()).map(|i| if g.nodes[i].kind == Kind::Decision { g.avg_strategy(i) } else { vec![] }).collect();
    let rg = &g.cfg.ranges;
    let mut hv: [Vec<f32>; 3] = Default::default(); let mut hw: [Vec<f32>; 3] = Default::default();
    for hero in 0..3 {
        if g.cfg.extra.folded[hero] { continue; }
        let z = g.reach_sum(hero, &rg[(hero + 1) % 3], &rg[(hero + 2) % 3]);
        let v = g.walk(0, hero, [&rg[0], &rg[1], &rg[2]], Mode::Average);
        hv[hero] = v.iter().zip(z.iter()).map(|(&a, &b)| if b > 0.0 { (a as f64 / b) as f32 } else { 0.0 }).collect();
        hw[hero] = g.hands[hero].iter().zip(z.iter()).map(|(&h, &b)| rg[hero][h as usize] * b as f32).collect();
    }
    Snap { ev: [e[0].0, e[1].0, e[2].0], gain: [e[0].1 - e[0].0, e[1].1 - e[1].0, e[2].1 - e[2].0], strat, hv, hw }
}

/// The profile where seat p plays the strategy of run pick[p]: values and each seat's gain from deviating alone.
fn mixed(sp: &Spec3, runs: &[&Snap; 2], pick: [usize; 3]) -> ([f64; 3], [f64; 3]) {
    let mut g = build_game(sp, false).unwrap();
    for i in 0..g.nodes.len() {
        if g.nodes[i].kind != Kind::Decision { continue; }
        let p = g.nodes[i].player;
        g.set_lock(i, runs[pick[p]].strat[i].clone());
    }
    g.br_ignores_locks = true;
    let e = g.evaluate();
    ([e[0].0, e[1].0, e[2].0], [e[0].1 - e[0].0, e[1].1 - e[1].0, e[2].1 - e[2].0])
}

fn main() {
    let wide = ["99-22,A9s-A2s,K9s-K2s,Q9s+,J9s+,T8s+,97s+,86s+,75s+,65s,54s,ATo-A8o,KTo+,QTo+,JTo", "TT-22,AJs-A2s,KTs+,QTs+,JTs,T9s,98s,87s,76s,AQo-ATo,KQo,KJo", "AA-22,AKs-A2s,K9s+,Q9s+,J9s+,T8s+,98s,87s,76s,65s,AKo-ATo,KJo+,QJo"];
    let narrow = ["99-66,A9s-A7s,KTs+,QTs+,JTs,T9s,98s,KQo", "TT-77,AJs-ATs,KQs,QJs,JTs,AQo", "AA-TT,AKs-ATs,KQs,KJs,QJs,AKo,AQo"];
    let checks: Vec<u32> = std::env::var("MWS_T").unwrap_or("300,1200,4800".into()).split(',').map(|x| x.parse().unwrap()).collect();
    let pull: f32 = std::env::var("MWS_PULL").ok().and_then(|x| x.parse().ok()).unwrap_or(0.0);
    PULL.store(pull.to_bits(), std::sync::atomic::Ordering::Relaxed);
    println!("pull {pull}");
    let only = std::env::args().nth(1).unwrap_or_default();
    let spots: Vec<(&str, &str, [&str; 3], f64, f64)> = vec![
        ("HU dry wide spr3", "Kh9s6d4c2s", wide, 30.0, 100.0),
        ("HU straight wide spr3", "Jh9h8s7c2d", wide, 30.0, 100.0),
        ("HU dry narrow spr3", "Kh9s6d4c2s", narrow, 30.0, 100.0),
        ("dry wide spr3", "Kh9s6d4c2s", wide, 30.0, 100.0),
        ("dry wide spr1", "Kh9s6d4c2s", wide, 30.0, 30.0),
        ("dry narrow spr3", "Kh9s6d4c2s", narrow, 30.0, 100.0),
        ("straight wide spr3", "Jh9h8s7c2d", wide, 30.0, 100.0),
        ("flush-pair wide spr3", "AhKd7h7s3h", wide, 30.0, 100.0),
        ("flush-pair narrow spr1", "AhKd7h7s3h", narrow, 30.0, 30.0),
    ];
    let turn = std::env::var("MWS_TURN").is_ok();
    let spots: Vec<(&str, &str, [&str; 3], f64, f64)> = if turn { vec![
        ("HU turn dry narrow", "Kh9s6d4c", narrow, 30.0, 100.0),
        ("turn dry narrow", "Kh9s6d4c", narrow, 30.0, 100.0),
        ("turn wet narrow", "Jh9h8s2c", narrow, 30.0, 100.0),
        ("turn dry wide", "Kh9s6d4c", wide, 30.0, 100.0),
    ] } else { spots };
    let variants = ["base", "reverse", "random-order", "start-1", "start-2", "start-3"];
    for (name, board, r, pot, stack) in spots {
        if !only.is_empty() && !name.starts_with(&only) { continue; }
        let mut sp = spec(board, r, pot, stack, name.starts_with("HU"));
        if turn { sp.bet_sizes = "66%".into(); sp.max_raises = 2; }
        // snaps[variant][checkpoint]
        let mut snaps: Vec<Vec<Snap>> = vec![];
        let mut root = 0usize; let mut labels: Vec<String> = vec![]; let mut w: Vec<f32> = vec![];
        for (vi, v) in variants.iter().enumerate() {
            let mut g = build_game(&sp, true).unwrap();
            if vi == 0 {
                root = (0..g.nodes.len()).find(|&i| g.nodes[i].kind == Kind::Decision).unwrap();
                labels = g.nodes[root].actions.iter().map(|a| a.label()).collect();
                let p = g.nodes[root].player;
                w = g.hands[p].iter().map(|&h| g.cfg.ranges[p][h as usize]).collect();
            }
            let mut rng = Rng(0x9E3779B97F4A7C15u64.wrapping_mul(vi as u64 + 1) | 1);
            if v.starts_with("start") {
                for i in 0..g.nodes.len() {
                    if g.nodes[i].kind != Kind::Decision { continue; }
                    let d = g.nodes[i].data.get_mut();
                    for x in d.regrets.iter_mut() { *x = ((rng.unit() * 2.0 - 1.0) * 32767.0) as i16; }
                    d.regret_scale = (pot * 0.5) as f32;
                }
            }
            let rg = g.cfg.ranges.clone();
            let mut out = vec![];
            let last = *checks.last().unwrap();
            for t in 1..=last {
                let order: [usize; 3] = match *v {
                    "reverse" => [2, 1, 0],
                    "random-order" => { let mut o = [0, 1, 2]; for i in (1..3).rev() { let j = (rng.unit() * (i + 1) as f64) as usize; o.swap(i, j); } o }
                    _ => [0, 1, 2],
                };
                for hero in order { if g.cfg.extra.folded[hero] { continue; } g.walk(0, hero, [&rg[0], &rg[1], &rg[2]], Mode::Train(t)); }
                if checks.contains(&t) { out.push(snap(&g)); }
            }
            snaps.push(out);
        }
        let nh = w.len(); let wsum: f32 = w.iter().sum();
        for (ci, &t) in checks.iter().enumerate() {
            let s: Vec<&Snap> = snaps.iter().map(|x| &x[ci]).collect();
            let maxgain = s.iter().map(|x| x.gain.iter().cloned().fold(0.0, f64::max)).fold(0.0, f64::max) / pot * 100.0;
            let mut evspread = [0f64; 3];
            for p in 0..3 { let (lo, hi) = s.iter().fold((f64::MAX, f64::MIN), |(l, h), x| (l.min(x.ev[p]), h.max(x.ev[p]))); evspread[p] = (hi - lo) / pot * 100.0; }
            // first decision: whole-range frequency of each action, and hand-by-hand distance from the base run
            let na = labels.len();
            let freq = |x: &Snap| -> Vec<f64> { (0..na).map(|a| (0..nh).map(|h| (w[h] * x.strat[root][a * nh + h]) as f64).sum::<f64>() / wsum as f64 * 100.0).collect() };
            let fr: Vec<Vec<f64>> = s.iter().map(|x| freq(x)).collect();
            let fspread = (0..na).map(|a| { let (lo, hi) = fr.iter().fold((f64::MAX, f64::MIN), |(l, h), f| (l.min(f[a]), h.max(f[a]))); hi - lo }).fold(0.0, f64::max);
            let handdist = s[1..].iter().map(|x| (0..nh).map(|h| w[h] as f64 * (0..na).map(|a| (x.strat[root][a * nh + h] - s[0].strat[root][a * nh + h]).abs() as f64).sum::<f64>() / 2.0).sum::<f64>() / wsum as f64 * 100.0).fold(0.0, f64::max);
            println!("RUNS|{name}|steps {t}|gain by run {}", s.iter().map(|x| format!("{:.3}", x.gain.iter().cloned().fold(0.0, f64::max) / pot * 100.0)).collect::<Vec<_>>().join(" "));
            println!("SPOT|{name}|steps {t}|max gain {maxgain:.3}%|value spread {:.3}/{:.3}/{:.3}%|first-decision freq spread {fspread:.2} pts|hand-by-hand {handdist:.2} pts|base freqs {}", evspread[0], evspread[1], evspread[2],
                labels.iter().zip(fr[0].iter()).map(|(l, f)| format!("{l} {f:.1}")).collect::<Vec<_>>().join(", "));
            // seats taking strategies from different runs: base against each other run
            // each hand's value at the start of the spot: distance of every other run from the base run
            let (mut hmean, mut hmax, mut hn) = (0f64, 0f64, 0f64);
            for x in &s[1..] { for p in 0..3 { let wt: f64 = s[0].hw[p].iter().map(|&v| v as f64).sum(); if wt <= 0.0 { continue; }
                let mut m = 0f64;
                for i in 0..x.hv[p].len() { let d = (x.hv[p][i] - s[0].hv[p][i]).abs() as f64 / pot * 100.0; m += d * s[0].hw[p][i] as f64 / wt; if s[0].hw[p][i] > 0.0 { hmax = hmax.max(d); } }
                hmean += m; hn += 1.0; } }
            println!("HAND|{name}|steps {t}|a hand's value, other runs against base: average {:.3}% of the pot, worst hand {:.3}%", hmean / hn, hmax);
            let (_, g0) = mixed(&sp, &[s[0], s[1]], [0, 0, 0]);
            println!("SANE|{name}|steps {t}|base replayed through locks: gain {:.3}%", g0.iter().cloned().fold(0.0, f64::max) / pot * 100.0);
            let (mut worst_gain, mut worst_shift) = (0f64, 0f64); let mut worst_who = String::new();
            for other in 1..s.len() {
                let runs = [s[0], s[other]];
                for m in 1..7usize {
                    let pick = [m & 1, (m >> 1) & 1, (m >> 2) & 1];
                    let (ev, gain) = mixed(&sp, &runs, pick);
                    for p in 0..3 { if gain[p] / pot * 100.0 > worst_gain { worst_gain = gain[p] / pot * 100.0; worst_who = format!("run {} seats-from {:?} gainer seat {}", variants[other], pick, p); } }
                    for p in 0..3 { worst_shift = worst_shift.max((ev[p] - runs[pick[p]].ev[p]).abs() / pot * 100.0); }
                }
            }
            println!("MIX |{name}|steps {t}|worst gain when seats mix runs {worst_gain:.3}%|worst value shift for a seat that kept its own run's play {worst_shift:.3}%|{worst_who}");
        }
    }
}
