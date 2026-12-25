// Street starts from a three-player solve, as training examples for a value network.
//
// `pontiac solve spot.json --export-rivers <folder>` (a three-player spot starting on the flop or
// the turn) and `--export-turns <folder>` (a three-player spot starting on the flop) write, for
// every way the betting of the street before can end with a decision still to come, and for every
// card dealt there in the tree, one record: the three ranges as play arrives, and every hand's
// value from the finished solve for each player still in the hand. A seat that folded before the
// spot makes these two-player examples. See docs/STREET_EXPORT.md.

use multiway::game::{Game, Kind, Mode};
use multiway::cards::card_str;
use multiway::study::{action_names, Spec3};
use serde_json::{json, Value};
use std::io::Write;
use std::path::PathBuf;

use crate::{round, version_string, CHIPS};

pub const FORMAT: &str = "pontiac-street-export-1";
const NH: usize = 1326;
/// One record: three rows of weights, then three rows of values.
pub const ROWS: usize = 6;

/// What was asked for on the command line.
pub struct Ask { pub turns: Option<String>, pub rivers: Option<String>, pub keep: Option<usize>, pub seed: u64 }

impl Ask {
    pub fn parse(turns: Option<&str>, rivers: Option<&str>, keep: Option<&str>, seed: Option<&str>) -> Result<Option<Ask>, String> {
        if turns.is_none() && rivers.is_none() { return Ok(None); }
        let keep = match keep { None => None, Some(x) => Some(x.parse::<usize>().ok().filter(|n| *n > 0).ok_or("--export-keep takes the number of records to keep, e.g. 200")?) };
        let seed = match seed { None => 1, Some(x) => x.parse::<u64>().map_err(|_| "--export-seed takes a whole number")? };
        if let (Some(a), Some(b)) = (turns, rivers) { if a == b { return Err("--export-turns and --export-rivers need two different folders".into()); } }
        Ok(Some(Ask { turns: turns.map(String::from), rivers: rivers.map(String::from), keep, seed }))
    }
    /// Refuse before the solve what cannot be exported, so no time is spent on it.
    pub fn check(&self, spec: &Spec3, cards_on_board: usize) -> Result<(), String> {
        if self.turns.is_some() && cards_on_board != 3 { return Err("--export-turns is for spots that start on the flop (a 3-card board)".into()); }
        if self.rivers.is_some() && cards_on_board > 4 { return Err("--export-rivers is for spots that start on the flop or the turn".into()); }
        if !spec.leaks.is_empty() || !spec.node_locks.is_empty() { return Err("the export takes a normal solve: remove habits and node_locks".into()); }
        if !spec.icm_payouts.is_empty() { return Err("the export is for chip values: remove icm".into()); }
        if spec.rake_rate > 0.0 { return Err("the export is for solves without rake".into()); }
        for d in [&self.turns, &self.rivers].into_iter().flatten() {
            let p = PathBuf::from(d);
            if p.exists() && std::fs::read_dir(&p).map(|mut it| it.next().is_some()).unwrap_or(true) { return Err(format!("{d} is not empty: give an empty or a new folder")); }
        }
        Ok(())
    }
}

/// A small repeatable random number source (splitmix64), the same as the turn export's.
struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 { self.0 = self.0.wrapping_add(0x9E3779B97F4A7C15); let mut z = self.0; z = (z ^ (z >> 30)).wrapping_mul(0xBF58476D1CE4E5B9); z = (z ^ (z >> 27)).wrapping_mul(0x94D049BB133111EB); z ^ (z >> 31) }
    fn unit(&mut self) -> f64 { ((self.next() >> 11) as f64 + 1.0) / (1u64 << 53) as f64 }
}

/// The joint weight of the three ranges: the sum, over every three hands that share no card, of
/// the product of their weights. A player who has folded still holds cards, so still counts.
fn mass(game: &Game, r: &[Vec<f32>; 3]) -> f64 {
    let z = game.reach_sum(0, &r[1], &r[2]);
    game.hands[0].iter().enumerate().map(|(k, &h)| r[0][h as usize] as f64 * z[k]).sum()
}

/// A street start found in the tree.
struct Found { node: usize, hist: Vec<usize>, path: String, reach: f64, card_weight: f32 }

/// Walk the tree down to the starts of `street` (4 = turn, 5 = river: the board's length there).
/// `p` is how often play arrives at `id`.
fn find(game: &Game, names: &[String; 3], street: usize, id: usize, r: &[Vec<f32>; 3], m: f64, p: f64, path: &str, hist: &mut Vec<usize>, out: &mut Vec<Found>) {
    if p <= 1e-9 || m <= 0.0 { return; }
    let node = &game.nodes[id];
    match node.kind {
        Kind::Decision => {
            let nh = game.hands[node.player].len();
            let s = game.avg_strategy(id);
            let an = action_names(game, id);
            for a in 0..node.actions.len() {
                let mut r2 = r.clone();
                for (k, &h) in game.hands[node.player].iter().enumerate() { r2[node.player][h as usize] *= s[a * nh + k]; }
                let m2 = mass(game, &r2);
                hist.push(a);
                find(game, names, street, node.children[a], &r2, m2, p * m2 / m, &format!("{}/{}_{}", path, names[node.player], an[a]), hist, out);
                hist.pop();
            }
        }
        Kind::Chance => {
            let after = game.board_len(node) + 1;
            let kids: Vec<([Vec<f32>; 3], f64)> = node.cards.iter().map(|&c| { let r2 = game.without_card([&r[0], &r[1], &r[2]], c); let m2 = mass(game, &r2); (r2, m2) }).collect();
            let total: f64 = kids.iter().zip(&node.weights).map(|(k, &w)| k.1 * w as f64).sum();
            if total <= 0.0 { return; }
            let word = if after == 4 { "turn" } else { "river" };
            for (i, (r2, m2)) in kids.iter().enumerate() {
                let (c, w) = (node.cards[i], node.weights[i]);
                let p2 = p * m2 * w as f64 / total;
                let child = node.children[i];
                let path2 = format!("{}/{}={}", path, word, card_str(c));
                hist.push(c as usize);
                if after == street {
                    // a start only when somebody still has a decision to make: all-in lines have none
                    if game.nodes[child].kind == Kind::Decision && p2 > 1e-9 && *m2 > 0.0 { out.push(Found { node: child, hist: hist.clone(), path: path2, reach: p2, card_weight: w }); }
                } else {
                    find(game, names, street, child, r2, *m2, p2, &path2, hist, out);
                }
                hist.pop();
            }
        }
        _ => {}
    }
}

/// The three ranges as play arrives at the end of `hist` (action numbers, and card numbers at deals).
fn ranges_at(game: &Game, hist: &[usize]) -> [Vec<f32>; 3] {
    let mut r = game.cfg.ranges.clone();
    let mut id = 0usize;
    for &a in hist {
        let node = &game.nodes[id];
        if node.kind == Kind::Chance {
            let k = node.cards.iter().position(|&c| c as usize == a).unwrap();
            r = game.without_card([&r[0], &r[1], &r[2]], a as u8);
            id = node.children[k];
        } else {
            let p = node.player; let nh = game.hands[p].len();
            let s = game.avg_strategy(id);
            for (k, &h) in game.hands[p].iter().enumerate() { r[p][h as usize] *= s[a * nh + k]; }
            id = node.children[a];
        }
    }
    r
}

fn floats(w: &mut impl Write, v: &[f32]) -> Result<(), String> {
    let mut b = Vec::with_capacity(v.len() * 4);
    for x in v { b.extend_from_slice(&x.to_le_bytes()); }
    w.write_all(&b).map_err(|e| format!("cannot write the export: {e}"))
}

/// Write one folder. `street`: 4 for turn starts, 5 for river starts.
fn write(game: &Game, names: &[String; 3], raw: &Value, spec: &Spec3, solve: &Value, dir: &str, street: usize, keep: Option<usize>, seed: u64) -> Result<Value, String> {
    let t0 = std::time::Instant::now();
    let start_word = match game.start_len() { 3 => "flop", 4 => "turn", _ => "river" };
    let root = game.cfg.ranges.clone();
    let m0 = mass(game, &root);
    if m0 <= 0.0 { return Err("the three ranges cannot be held together on this board".into()); }
    let mut found = vec![];
    find(game, names, street, 0, &root, m0, 1.0, start_word, &mut vec![], &mut found);
    let all = found.len();
    let reach_all: f64 = found.iter().map(|f| f.reach).sum();
    // a sample: each start's chance in proportion to how often play arrives, never under a quarter of an even share
    let mut pick: Vec<f64> = vec![1.0; all];
    if let Some(n) = keep { if n < all {
        let mut rng = Rng(seed);
        let floor = 0.25 / all as f64;
        let w: Vec<f64> = found.iter().map(|f| (f.reach / reach_all.max(1e-300)).max(floor)).collect();
        let ws: f64 = w.iter().sum();
        let mut keyed: Vec<(f64, usize)> = w.iter().enumerate().map(|(i, &x)| (rng.unit().ln() / x, i)).collect();
        keyed.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap());
        let mut chosen: Vec<usize> = keyed.into_iter().take(n).map(|x| x.1).collect();
        chosen.sort();
        for (i, x) in w.iter().enumerate() { pick[i] = (x / ws * n as f64).min(1.0); }
        let mut k = 0; let mut j = 0;
        found.retain(|_| { let on = j < chosen.len() && chosen[j] == k; if on { j += 1; } k += 1; on });
        pick = chosen.iter().map(|&i| pick[i]).collect();
    } }
    std::fs::create_dir_all(dir).map_err(|e| format!("cannot make {dir}: {e}"))?;
    let d = PathBuf::from(dir);
    let mut bin = std::io::BufWriter::new(std::fs::File::create(d.join("starts.bin")).map_err(|e| format!("cannot write in {dir}: {e}"))?);
    let start_total: Vec<f64> = (0..3).map(|p| root[p].iter().map(|&x| x as f64).sum()).collect();
    let mut records = vec![];
    let (mut worst_sum, mut kept_reach) = (0f64, 0f64);
    for (n, f) in found.iter().enumerate() {
        let node = &game.nodes[f.node];
        let r = ranges_at(game, &f.hist);
        let board = game.board_at(node.dealt);
        let pot = game.cfg.pot + node.invested.iter().sum::<f64>();
        for p in 0..3 { floats(&mut bin, &r[p])?; }
        let mut range_value = [Value::Null, Value::Null, Value::Null];
        let mut sum_in = 0f64;
        for p in 0..3 {
            let mut row = vec![f32::NAN; NH];
            if !node.folded[p] {
                let z = game.reach_sum(p, &r[(p + 1) % 3], &r[(p + 2) % 3]);
                let cfv = game.walk(f.node, p, [&r[0], &r[1], &r[2]], Mode::Average);
                let (mut zs, mut es) = (0f64, 0f64);
                for (k, &h) in game.hands[p].iter().enumerate() {
                    let (a, b) = game.deck.cards[h as usize];
                    let w = r[p][h as usize] as f64;
                    zs += w * z[k]; es += w * cfv[k] as f64;
                    if z[k] > 0.0 && !board.contains(&a) && !board.contains(&b) { row[h as usize] = ((cfv[k] as f64 / z[k] + node.invested[p]) / CHIPS) as f32; }
                }
                if zs > 0.0 { let v = (es / zs + node.invested[p]) / CHIPS; sum_in += v; range_value[p] = json!(round(v, 4)); }
            }
            floats(&mut bin, &row)?;
        }
        worst_sum = worst_sum.max((sum_in - pot / CHIPS).abs() / (pot / CHIPS));
        kept_reach += f.reach;
        let left: Vec<f64> = (0..3).map(|p| if start_total[p] > 0.0 { round(r[p].iter().map(|&x| x as f64).sum::<f64>() / start_total[p], 5) } else { 0.0 }).collect();
        let mut rec = json!({
            "n": n, "kind": "finished", "street": if street == 4 { "turn" } else { "river" },
            "board": board.iter().map(|&c| card_str(c)).collect::<Vec<_>>(),
            "path": f.path,
            "in_hand": (0..3).map(|p| !node.folded[p]).collect::<Vec<_>>(),
            "pot_bb": round(pot / CHIPS, 4),
            "behind_bb": (0..3).map(|p| round((game.stacks[p] - node.invested[p]).max(0.0) / CHIPS, 4)).collect::<Vec<_>>(),
            "first_to_act": names[node.player],
            "line_reach": f.reach,
            "card_stands_for": f.card_weight,
            "range_left": left,
            "range_value_bb": range_value,
            "has_values": true,
        });
        if keep.is_some() { rec["pick_weight"] = json!(pick[n]); }
        records.push(rec);
    }
    bin.flush().map_err(|e| format!("cannot write in {dir}: {e}"))?;
    let mut sb = std::io::BufWriter::new(std::fs::File::create(d.join("start.bin")).map_err(|e| format!("cannot write in {dir}: {e}"))?);
    for p in 0..3 { floats(&mut sb, &root[p])?; }
    sb.flush().map_err(|e| format!("cannot write in {dir}: {e}"))?;
    let kept = records.len();
    let index = json!({
        "format": FORMAT, "version": version_string(), "street": if street == 4 { "turn" } else { "river" },
        "spot": raw, "players": names, "folded_before_the_spot": spec.folded,
        "solve": solve,
        "menu": {"flop_bet_sizes": spec.flop_bet_sizes, "turn_bet_sizes": spec.turn_bet_sizes, "river_bet_sizes": spec.bet_sizes, "raise_sizes": spec.raise_sizes, "raise_mults": spec.raise_mults,
            "max_raises": [spec.flop_max_raises, spec.turn_max_raises, spec.max_raises], "allin_spr": spec.allin_spr},
        "cards_dealt": {"turn_cards_per_rank": spec.turn_cards, "river_cards_per_rank": spec.river_cards, "note": "0 = every card; 1 or 2 = a sample, and card_stands_for says how many real cards a dealt card stands for"},
        "found": all, "kept": kept, "reach_found": reach_all, "reach_kept": kept_reach,
        "largest_miss_of_the_pot": worst_sum,
        "layout": {"file": "starts.bin", "floats": "little-endian 32-bit", "record_floats": ROWS * NH, "rows": ["weights of player 1", "weights of player 2", "weights of player 3", "values of player 1", "values of player 2", "values of player 3"], "players_in": "acting order, as in `players`"},
        "conventions": {
            "hands": "cards are numbered rank * 4 + suit (2c = 0 ... As = 51); the 1,326 hands are listed by their lower card, then their higher card",
            "weights": "not rescaled: a hand's starting weight times how often it takes the line. Zero for a hand that shares a card with the board. A player who has folded keeps the row they folded with: those cards are out of the deck",
            "values": "big blinds, counting the whole pot at the start of the street. NaN for a player who has folded, for a hand that shares a card with the board or was never in the starting range, and for a hand no pair of the others' hands can sit beside",
            "range_value_bb": "each player's value over their range, every hand weighted by its weight times the joint weight of the other two players' hands that share no card with it or with each other. Over the players still in, these add up to pot_bb",
            "line_reach": "how often play arrives here from the start of the spot, by the joint weight of the three ranges and the chance of each card",
            "range_left": "each player's share of their starting weight still in the range"
        },
        "seconds": round(t0.elapsed().as_secs_f64(), 2),
        "records": records,
    });
    std::fs::write(d.join("index.json"), serde_json::to_string(&index).unwrap()).map_err(|e| format!("cannot write in {dir}: {e}"))?;
    Ok(json!({"folder": dir, "street": if street == 4 { "turn" } else { "river" }, "found": all, "kept": kept, "reach_found": round(reach_all, 5), "largest_miss_of_the_pot": worst_sum, "seconds": round(t0.elapsed().as_secs_f64(), 2)}))
}

/// Write what was asked for from a finished solve.
pub fn export(game: &Game, names: &[String; 3], raw: &Value, spec: &Spec3, solve: &Value, ask: &Ask) -> Result<Value, String> {
    let mut out = vec![];
    if let Some(d) = &ask.turns { out.push(write(game, names, raw, spec, solve, d, 4, ask.keep, ask.seed)?); }
    if let Some(d) = &ask.rivers { out.push(write(game, names, raw, spec, solve, d, 5, ask.keep, ask.seed)?); }
    Ok(Value::Array(out))
}
