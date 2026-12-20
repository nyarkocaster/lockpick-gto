//! Where a plain two-player solve spends its time and how its accuracy falls step by step, on a few fixed spots.
//! Run in `checks/`: `cargo run --release --bin speedprobe <spot 0..4> [check_every] [max_steps]`
use postflop_solver::*;
use std::time::Instant;

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let spot: usize = args.get(1).and_then(|a| a.parse().ok()).unwrap_or(0);
    let every: u32 = args.get(2).and_then(|a| a.parse().ok()).unwrap_or(10);
    let max: u32 = args.get(3).and_then(|a| a.parse().ok()).unwrap_or(300);
    let wide_bb = "88-22,A9s-A2s,K2s+,Q2s+,J5s+,T6s+,96s+,85s+,75s+,64s+,54s,A9o-A2o,K6o+,Q8o+,J8o+,T8o+,97o+,87o";
    let wide_sb = "22+,A2s+,K2s+,Q2s+,J4s+,T6s+,96s+,85s+,75s+,64s+,54s,A2o+,K5o+,Q8o+,J8o+,T8o+,98o";
    let tight_oop = "66+,A8s+,A5s-A4s,AJo+,K9s+,KQo,QTs+,JTs,96s+,85s+,75s+,65s,54s";
    let tight_ip = "QQ-22,AQs-A2s,ATo+,K5s+,KJo+,Q8s+,J8s+,T7s+,96s+,86s+,75s+,64s+,53s+";
    // (name, ranges, flop, turn, river, pot, stack, flop sizes, later sizes)
    let (name, oop, ip, flop, turn, river, pot, stack, fs, ls) = match spot {
        0 => ("flop Qh8c3h, 18 bb behind, one size", wide_bb, wide_sb, "Qh8c3h", "", "", 400, 1800, "50%", "66%"),
        1 => ("flop Td9d6h, 22 bb behind, one size, raised pot", tight_oop, tight_ip, "Td9d6h", "", "", 500, 2200, "33%", "75%"),
        2 => ("turn Ks7d2c 9h, 45 bb behind, two sizes", tight_oop, tight_ip, "Ks7d2c", "9h", "", 550, 4500, "33%, 75%", "50%, 100%"),
        3 => ("turn Qh8c3h 5d, 18 bb behind, two sizes, wide", wide_bb, wide_sb, "Qh8c3h", "5d", "", 400, 1800, "33%, 75%", "50%, 100%"),
        5 => ("flop Ks7h2d, deep (pot 31, 185 behind), caller 33%, raiser 33% or 66%", "AA:0.25,KK:0.5,QQ-22,AKs:0.5,AQs-A2s,AKo:0.5,AQo-A7o,KQs-K5s,KQo-K9o,QJs-Q7s,QJo-Q9o,JTs-J7s,JTo-J9o,T9s-T7s,T9o,98s-96s,98o,87s-85s,76s-74s,65s-63s,54s-53s,43s", "22+,A2s+,A9o+,K8s+,KJo+,Q9s+,QJo,J9s+,T8s+,97s+,87s,76s", "Ks7h2d", "", "", 31, 185, "33%, 66%", "75%"),
        6 => ("turn As Kd 5h 9c, 60 bb behind, three sizes", tight_oop, tight_ip, "AsKd5h", "9c", "", 900, 6000, "33%", "33%, 75%, 125%"),
        7 => ("flop 7c6c5d, 12 bb behind, one size, wide", wide_bb, wide_sb, "7c6c5d", "", "", 400, 1200, "33%", "66%"),
        8 => ("flop Ks7d2c, 100 bb cash, raised pot, two sizes", tight_oop, tight_ip, "Ks7d2c", "", "", 550, 9725, "33%, 75%", "50%, 100%"),
        9 => ("flop Ks7d2c, 50 bb, raised pot, two sizes", tight_oop, tight_ip, "Ks7d2c", "", "", 550, 4725, "33%, 75%", "50%, 100%"),
        10 => ("flop Ks7d2c, 200 bb cash, raised pot, two sizes", tight_oop, tight_ip, "Ks7d2c", "", "", 550, 19725, "33%, 75%", "50%, 100%"),
        11 => ("flop Qh8c3h, 25 bb, wide ranges, two sizes", wide_bb, wide_sb, "Qh8c3h", "", "", 400, 2300, "33%, 75%", "50%, 100%"),
        _ => ("river Ks7d2c 9h 4s, 90 bb behind, three sizes", tight_oop, tight_ip, "Ks7d2c", "9h", "4s", 1000, 9000, "33%, 75%", "33%, 75%, 150%"),
    };
    let card_config = CardConfig { range: [oop.parse().unwrap(), ip.parse().unwrap()], flop: flop_from_str(flop).unwrap(),
        turn: if turn.is_empty() { NOT_DEALT } else { card_from_str(turn).unwrap() }, river: if river.is_empty() { NOT_DEALT } else { card_from_str(river).unwrap() } };
    let rz = if spot == 5 { "100%" } else { "2.5x" }; let f = BetSizeOptions::try_from((fs, rz)).unwrap(); let l = BetSizeOptions::try_from((ls, rz)).unwrap();
    // LP_RIVER_RAISE=a: river raises all-in only, to see what that saves
    let r = match std::env::var("LP_RIVER_RAISE") { Ok(v) => BetSizeOptions::try_from((ls, v.as_str())).unwrap(), Err(_) => l.clone() };
    let tree_config = TreeConfig { initial_state: if !river.is_empty() { BoardState::River } else if !turn.is_empty() { BoardState::Turn } else { BoardState::Flop }, starting_pot: pot, effective_stack: stack, rake_rate: 0.0, rake_cap: 0.0,
        flop_bet_sizes: [f.clone(), f.clone()], turn_bet_sizes: [l.clone(), l.clone()], river_bet_sizes: [r.clone(), r.clone()],
        turn_donk_sizes: None, river_donk_sizes: None, add_allin_threshold: if spot == 5 { 0.0 } else { 0.67 }, force_allin_threshold: 0.15, merging_threshold: 0.1 };
    let t0 = Instant::now();
    let mut game = PostFlopGame::with_config(card_config, ActionTree::new(tree_config).unwrap()).unwrap();
    let built = t0.elapsed().as_secs_f64();
    let (_, m16) = game.memory_usage();
    if std::env::var("LP_ONLY_SIZE").is_ok() { println!("{name}: {:.2} GB{}", m16 as f64 / (1u64 << 30) as f64, if std::env::var("LP_RIVER_RAISE").is_ok() { " with river raises all-in only" } else { "" }); return; }
    game.allocate_memory(true);
    let (mut steps, mut checks) = (0.0f64, 0.0f64); let t2 = Instant::now(); let mut done = 0;
    let marks = [1.0f32, 0.5, 0.3, 0.2, 0.1]; let mut hit = [0u32; 5]; let mut secs = [0.0f64; 5]; let stop_at: usize = std::env::var("LP_STOP").ok().and_then(|v| v.parse().ok()).unwrap_or(3); let mut trace = String::new(); let mut worst_rise = 0.0f32; let mut last = f32::MAX;
    for i in 0..max {
        let s = Instant::now(); solve_step(&game, i); steps += s.elapsed().as_secs_f64(); done = i + 1;
        if (i + 1) % every == 0 {
            let c = Instant::now(); let e = compute_exploitability(&game) / pot as f32 * 100.0; checks += c.elapsed().as_secs_f64();
            trace += &format!("{}:{:.2} ", i + 1, e);
            if last < 5.0 && e > last { worst_rise = worst_rise.max(e / last); } last = e;
            for (k, m) in marks.iter().enumerate() { if hit[k] == 0 && e <= *m { hit[k] = i + 1; secs[k] = steps; } }
            if hit[stop_at] > 0 { break; }
        }
    }
    let t3 = Instant::now(); finalize(&mut game); let fin = t3.elapsed().as_secs_f64();
    println!("{name} | LP_GAMMA={} | {:.2} GB, build {built:.2}s, {:.3}s a step, a check costs {:.2} steps, finalize {fin:.2}s", std::env::var("LP_GAMMA").unwrap_or("default".into()), m16 as f64 / 1e9, steps / done as f64, checks / (done / every) as f64 / (steps / done as f64));
    println!("  steps to reach 1% / 0.5% / 0.3% / 0.2% / 0.1%: {} / {} / {} / {} / {}   (seconds of stepping: {:.0} / {:.0} / {:.0} / {:.0} / {:.0})   worst rise between checks x{:.2}   wall {:.0}s", hit[0], hit[1], hit[2], hit[3], hit[4], secs[0], secs[1], secs[2], secs[3], secs[4], worst_rise, t2.elapsed().as_secs_f64());
    println!("  trace {trace}");
}
