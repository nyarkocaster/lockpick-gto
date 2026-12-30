// `pontiac mcp`: Lockpick as a connector for an AI assistant (Model Context Protocol, over
// standard input and output). The assistant asks; this program runs the same solver commands a
// person would type and hands back their JSON. Nothing here calls a network, and no AI runs
// inside it. Solves are kept in one folder; file names from the assistant cannot leave it.
//
// Each tool runs this same program as a child process, so a solve that fails or runs out of
// memory cannot take the connector down, and the solver's progress lines never reach the
// protocol stream.

use serde_json::{json, Map, Value};
use std::io::{BufRead, Write};
use std::path::PathBuf;
use std::process::{Command, Stdio};
use std::time::{Duration, Instant};

pub const GUIDE: &str = include_str!("../../docs/AI_TUTOR.md");
const VERSIONS: [&str; 4] = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"];
/// A spot that gives no time limit gets this one, so an assistant's first try cannot run for ten minutes.
const DEFAULT_SECONDS: f64 = 120.0;
const MOST_SECONDS: f64 = 900.0;
/// Results longer than this are cut, with a note saying how to read the rest.
const MOST_CHARS: usize = 120_000;
/// A tool call answers within this many seconds; a solve still running is handed back as a job to ask about again,
/// because assistants give up on a tool that stays silent for about a minute.
const WAIT_SECONDS: f64 = 40.0;

struct Job { child: std::process::Child, reader: Option<std::thread::JoinHandle<String>>, spot: PathBuf, kept: Option<String>, started: Instant, limit: f64 }
pub struct Jobs { next: u32, running: std::collections::HashMap<String, Job> }
impl Jobs {
    pub fn new() -> Self { Jobs { next: 1, running: Default::default() } }
    fn stop_all(&mut self) { for (_, mut j) in self.running.drain() { let _ = j.child.kill(); let _ = j.child.wait(); let _ = std::fs::remove_file(&j.spot); } }
}

fn read_answer(text: &str) -> Result<Value, String> {
    let v: Value = serde_json::from_str(text.trim()).map_err(|_| if text.trim().is_empty() { "the solver stopped without an answer; the spot may need more memory than this computer has (try estimate_solve)".to_string() } else { text.trim().chars().take(600).collect::<String>() })?;
    if v.get("ok") == Some(&json!(false)) { return Err(v.get("error").and_then(|e| e.as_str()).unwrap_or("the solver refused the request").to_string()); }
    Ok(v)
}

/// A solve's result as text, short enough to hand to an assistant.
fn solve_text(mut v: Value, kept: Option<String>) -> String {
    let s = |v: &Value| serde_json::to_string_pretty(v).unwrap();
    if let (Some(k), Some(o)) = (kept, v.as_object_mut()) { o.insert("saved_as".into(), json!(k)); }
    let text = s(&v);
    if text.len() <= MOST_CHARS { return text; }
    // too long to hand over whole: keep the summary and the node paths, drop each node's per-hand tables
    let strip = |nodes: Option<&mut Value>| {
        if let Some(nodes) = nodes.and_then(|n| n.as_object_mut()) {
            for (_, n) in nodes.iter_mut() { if let Some(o) = n.as_object_mut() { o.remove("by_combo"); o.remove("by_class"); } }
        }
    };
    strip(v.get_mut("nodes"));
    strip(v.get_mut("normal").and_then(|n| n.get_mut("nodes")));
    if let Some(o) = v.as_object_mut() { o.insert("shortened".into(), json!("The per-hand tables were left out because the result was too long. Solve again with save_as and read one node at a time with read_node, or put \"detail\": \"class\" and a smaller \"max_report_nodes\" in the spot.")); }
    s(&v)
}

/// Wait up to WAIT_SECONDS for a job. Finished: its result. Still going: a note saying to ask again.
fn wait_job(jobs: &mut Jobs, id: &str) -> Result<String, String> {
    let t0 = Instant::now();
    loop {
        let j = jobs.running.get_mut(id).ok_or(format!("there is no solve running under \"{id}\"; a finished solve is handed over once only"))?;
        match j.child.try_wait() {
            Ok(Some(_)) => {
                let mut j = jobs.running.remove(id).unwrap();
                let _ = std::fs::remove_file(&j.spot);
                let text = j.reader.take().map(|r| r.join().unwrap_or_default()).unwrap_or_default();
                return read_answer(&text).map(|v| solve_text(v, j.kept));
            }
            Ok(None) if j.started.elapsed().as_secs_f64() > j.limit => {
                let mut j = jobs.running.remove(id).unwrap();
                let _ = j.child.kill(); let _ = j.child.wait(); let _ = std::fs::remove_file(&j.spot);
                return Err(format!("stopped after {:.0} seconds without an answer: use a smaller spot (fewer bet sizes, narrower ranges, a later street)", j.limit));
            }
            Ok(None) if t0.elapsed().as_secs_f64() > WAIT_SECONDS => {
                return Ok(serde_json::to_string_pretty(&json!({"still_solving": true, "job": id, "seconds_so_far": j.started.elapsed().as_secs_f64().round(), "time_limit_seconds": j.limit.round(),
                    "next": "Call solve_status with this job to wait for the result. Tell the person the solve is still running."})).unwrap());
            }
            Ok(None) => std::thread::sleep(Duration::from_millis(50)),
            Err(e) => return Err(format!("lost the solver: {e}")),
        }
    }
}

/// Where solves made through the connector are kept.
pub fn default_dir() -> PathBuf {
    let home = std::env::var_os("USERPROFILE").or_else(|| std::env::var_os("HOME")).map(PathBuf::from).unwrap_or_else(|| PathBuf::from("."));
    let docs = home.join("Documents");
    (if docs.is_dir() { docs } else { home }).join("Lockpick AI")
}

/// A file name the assistant gave: letters, digits, space, dot, dash and underscore only.
fn safe_name(name: &str) -> Result<String, String> {
    let n = name.trim();
    let ok = !n.is_empty() && n.len() <= 80 && !n.starts_with('.') && !n.contains("..") && n.chars().all(|c| c.is_ascii_alphanumeric() || " ._-".contains(c));
    if ok { Ok(n.to_string()) } else { Err(format!("\"{name}\" cannot be used as a file name: use letters, digits, spaces, dots, dashes and underscores, at most 80")) }
}

fn saved_path(dir: &PathBuf, name: &str) -> Result<PathBuf, String> {
    let n = safe_name(name)?;
    let n = if n.ends_with(".pontiac") || n.ends_with(".plib") { n } else { format!("{n}.pontiac") };
    Ok(dir.join(n))
}

/// Run this program with `args`, wait at most `limit` seconds, and return what it printed.
fn run_self(args: &[String], limit: f64) -> Result<Value, String> {
    let exe = std::env::current_exe().map_err(|e| format!("cannot find the solver program: {e}"))?;
    let mut child = Command::new(exe).args(args).stdin(Stdio::null()).stdout(Stdio::piped()).stderr(Stdio::null()).spawn().map_err(|e| format!("cannot start the solver: {e}"))?;
    let mut out = child.stdout.take().unwrap();
    let reader = std::thread::spawn(move || { let mut s = String::new(); let _ = std::io::Read::read_to_string(&mut out, &mut s); s });
    let t0 = Instant::now();
    loop {
        match child.try_wait() {
            Ok(Some(_)) => break,
            Ok(None) if t0.elapsed().as_secs_f64() > limit => { let _ = child.kill(); let _ = child.wait(); return Err(format!("stopped after {limit:.0} seconds without an answer: use a smaller spot (fewer bet sizes, narrower ranges, a later street)")); }
            Ok(None) => std::thread::sleep(Duration::from_millis(50)),
            Err(e) => return Err(format!("lost the solver: {e}")),
        }
    }
    read_answer(&reader.join().unwrap_or_default())
}

fn write_spot(dir: &PathBuf, spot: &Value) -> Result<PathBuf, String> {
    std::fs::create_dir_all(dir).map_err(|e| format!("cannot make {}: {e}", dir.display()))?;
    static N: std::sync::atomic::AtomicU32 = std::sync::atomic::AtomicU32::new(0);
    let p = dir.join(format!("_spot_{}_{}.json", std::process::id(), N.fetch_add(1, std::sync::atomic::Ordering::Relaxed)));
    std::fs::write(&p, serde_json::to_string(spot).unwrap()).map_err(|e| format!("cannot write in {}: {e}", dir.display()))?;
    Ok(p)
}

fn spot_arg(args: &Value) -> Result<Value, String> {
    match args.get("spot") {
        Some(Value::Object(m)) => Ok(Value::Object(m.clone())),
        Some(Value::String(s)) => serde_json::from_str::<Value>(s).ok().filter(|v| v.is_object()).ok_or_else(|| "\"spot\" must be a JSON object (see the guide tool for its fields)".to_string()),
        _ => Err("give the spot as a JSON object in \"spot\" (see the guide tool for its fields)".into()),
    }
}

fn tools() -> Value {
    let spot = json!({"type": "object", "description": "The spot: players, effective_stack_bb (stack behind at the start of the spot), pot_bb, board (3, 4 or 5 cards), ranges per player, bet_tree per street; optional habits, node_locks, target_exploitability_pct, max_seconds. The guide tool gives the fields and an example."});
    json!([
        {"name": "guide", "description": "How to tutor with Lockpick: the rules (every figure from a tool call, study only), how to teach with a solver, the spot format, habits and node locks, how to read a result. Read this before the first solve.",
         "inputSchema": {"type": "object", "properties": {}}, "annotations": {"readOnlyHint": true}},
        {"name": "estimate_solve", "description": "How much memory a spot needs, without solving it. Use before a flop spot with wide ranges or deep stacks.",
         "inputSchema": {"type": "object", "properties": {"spot": spot}, "required": ["spot"]}, "annotations": {"readOnlyHint": true}},
        {"name": "solve_spot", "description": "Solve a poker spot on this computer and return the result: accuracy reached, each player's value, and every decision on the first street with each kind of hand's play. With a habit or a partial node lock the result also holds the balanced solve under \"normal\". Give save_as to keep the solve for read_node. A spot with no max_seconds gets 120. A solve that takes longer than about 40 seconds answers with a job name instead; pass it to solve_status.",
         "inputSchema": {"type": "object", "properties": {"spot": spot, "save_as": {"type": "string", "description": "A name to keep the solve under in Lockpick's AI folder, e.g. \"K63 turn check-through\". Two-player spots only."}}, "required": ["spot"]}},
        {"name": "solve_status", "description": "Wait for a solve that solve_spot said was still running, and return its result when it is finished.",
         "inputSchema": {"type": "object", "properties": {"job": {"type": "string", "description": "The job name solve_spot returned, e.g. solve-1"}}, "required": ["job"]}},
        {"name": "read_node", "description": "Read one decision from a saved solve without solving again: who acts, the actions and their frequencies, and each hand's play, value and equity. Take the path from an action's \"path\" in an earlier result.",
         "inputSchema": {"type": "object", "properties": {"file": {"type": "string", "description": "A name from saved_solves or the save_as you gave"}, "node": {"type": "string", "description": "e.g. flop/BB_check/SB_bet0.33/BB_call/turn=7h/BB_check"}, "hand": {"type": "string", "description": "Optional: one hand (AhKd) or one kind of hand (AKs)"}, "detail": {"type": "string", "enum": ["class", "combo"], "description": "class (default): by kind of hand. combo: every exact hand"}}, "required": ["file", "node"]}, "annotations": {"readOnlyHint": true}},
        {"name": "saved_solves", "description": "List the solves kept in Lockpick's AI folder, newest first.",
         "inputSchema": {"type": "object", "properties": {}}, "annotations": {"readOnlyHint": true}},
        {"name": "push_fold", "description": "All-in or fold play for two players at a stack depth: which hands the small blind shoves and the big blind calls.",
         "inputSchema": {"type": "object", "properties": {"stack_bb": {"type": "number"}, "small_blind": {"type": "number", "description": "default 0.5"}, "ante": {"type": "number", "description": "default 0"}}, "required": ["stack_bb"]}, "annotations": {"readOnlyHint": true}},
        {"name": "prize_money", "description": "What each stack is worth in prize money (ICM), from the stacks and the payouts.",
         "inputSchema": {"type": "object", "properties": {"stacks": {"type": "array", "items": {"type": "number"}}, "payouts": {"type": "array", "items": {"type": "number"}}}, "required": ["stacks", "payouts"]}, "annotations": {"readOnlyHint": true}}
    ])
}

fn nums(v: Option<&Value>, what: &str) -> Result<String, String> {
    let a = v.and_then(|x| x.as_array()).filter(|a| !a.is_empty()).ok_or(format!("give \"{what}\" as a list of numbers"))?;
    a.iter().map(|x| x.as_f64().map(|f| f.to_string()).ok_or(format!("\"{what}\" must hold numbers only"))).collect::<Result<Vec<_>, _>>().map(|v| v.join(","))
}

fn call(dir: &PathBuf, jobs: &mut Jobs, name: &str, args: &Value) -> Result<String, String> {
    let s = |v: &Value| serde_json::to_string_pretty(v).unwrap();
    match name {
        "guide" => Ok(GUIDE.to_string()),
        "estimate_solve" => {
            let p = write_spot(dir, &spot_arg(args)?)?;
            let r = run_self(&["estimate".into(), p.display().to_string()], 60.0);
            let _ = std::fs::remove_file(&p);
            r.map(|v| s(&v))
        }
        "solve_spot" => {
            let mut spot = spot_arg(args)?;
            let secs = spot.get("max_seconds").and_then(|x| x.as_f64()).unwrap_or(DEFAULT_SECONDS).clamp(1.0, MOST_SECONDS);
            spot["max_seconds"] = json!(secs);
            let mut kept = None;
            let mut save = None;
            if let Some(n) = args.get("save_as").and_then(|x| x.as_str()).filter(|x| !x.trim().is_empty()) {
                let f = saved_path(dir, n)?;
                kept = f.file_name().map(|x| x.to_string_lossy().to_string());
                save = Some(f);
            }
            let p = write_spot(dir, &spot)?;
            let mut a = vec!["solve".to_string(), p.display().to_string()];
            if let Some(f) = save { a.push("--save".into()); a.push(f.display().to_string()); }
            let exe = std::env::current_exe().map_err(|e| format!("cannot find the solver program: {e}"))?;
            let mut child = Command::new(exe).args(&a).stdin(Stdio::null()).stdout(Stdio::piped()).stderr(Stdio::null()).spawn().map_err(|e| format!("cannot start the solver: {e}"))?;
            let mut out = child.stdout.take().unwrap();
            let reader = std::thread::spawn(move || { let mut s = String::new(); let _ = std::io::Read::read_to_string(&mut out, &mut s); s });
            let id = format!("solve-{}", jobs.next); jobs.next += 1;
            // a spot with habits may solve twice within its limit; allow for the program starting and reporting
            jobs.running.insert(id.clone(), Job { child, reader: Some(reader), spot: p, kept, started: Instant::now(), limit: secs * 1.5 + 60.0 });
            wait_job(jobs, &id)
        }
        "solve_status" => wait_job(jobs, args.get("job").and_then(|x| x.as_str()).ok_or("give \"job\": the name solve_spot returned")?),
        "read_node" => {
            let f = saved_path(dir, args.get("file").and_then(|x| x.as_str()).ok_or("give \"file\": a name from saved_solves")?)?;
            if !f.is_file() { return Err(format!("no saved solve named {}: see saved_solves", f.file_name().unwrap().to_string_lossy())); }
            let node = args.get("node").and_then(|x| x.as_str()).ok_or("give \"node\": a path such as flop/BB_check")?;
            let mut a = vec!["query".to_string(), f.display().to_string(), "--node".into(), node.to_string()];
            if let Some(h) = args.get("hand").and_then(|x| x.as_str()).filter(|x| !x.is_empty()) { a.push("--hand".into()); a.push(h.to_string()); }
            match args.get("detail").and_then(|x| x.as_str()) { Some("combo") => { a.push("--detail".into()); a.push("combo".into()); } Some("class") | None => {} Some(_) => return Err("\"detail\" is class or combo".into()) }
            run_self(&a, 300.0).map(|v| s(&v))
        }
        "saved_solves" => {
            let mut rows: Vec<(std::time::SystemTime, Value)> = vec![];
            if let Ok(rd) = std::fs::read_dir(dir) {
                for e in rd.flatten() {
                    let n = e.file_name().to_string_lossy().to_string();
                    if !(n.ends_with(".pontiac") || n.ends_with(".plib")) { continue; }
                    if let Ok(m) = e.metadata() { rows.push((m.modified().unwrap_or(std::time::UNIX_EPOCH), json!({"file": n, "megabytes": (m.len() as f64 / 1048576.0 * 10.0).round() / 10.0}))); }
                }
            }
            rows.sort_by(|a, b| b.0.cmp(&a.0));
            Ok(s(&json!({"folder": dir.display().to_string(), "solves": rows.into_iter().map(|r| r.1).collect::<Vec<_>>()})))
        }
        "push_fold" => {
            let stack = args.get("stack_bb").and_then(|x| x.as_f64()).filter(|x| *x > 0.0).ok_or("give \"stack_bb\": the stack in big blinds")?;
            let mut a = vec!["pushfold".to_string(), "--stack".into(), stack.to_string()];
            if let Some(x) = args.get("small_blind").and_then(|x| x.as_f64()) { a.push("--sb".into()); a.push(x.to_string()); }
            if let Some(x) = args.get("ante").and_then(|x| x.as_f64()) { a.push("--ante".into()); a.push(x.to_string()); }
            run_self(&a, 120.0).map(|v| s(&v))
        }
        "prize_money" => run_self(&["icm".into(), "--stacks".into(), nums(args.get("stacks"), "stacks")?, "--payouts".into(), nums(args.get("payouts"), "payouts")?], 60.0).map(|v| s(&v)),
        other => Err(format!("there is no tool named {other}")),
    }
}

fn reply(id: &Value, result: Value) -> Value { json!({"jsonrpc": "2.0", "id": id, "result": result}) }
fn problem(id: &Value, code: i64, message: &str) -> Value { json!({"jsonrpc": "2.0", "id": id, "error": {"code": code, "message": message}}) }

/// Answer one message. `None` for a notification, which gets no answer.
pub fn answer(dir: &PathBuf, jobs: &mut Jobs, msg: &Value) -> Option<Value> {
    let id = msg.get("id").cloned();
    let method = msg.get("method").and_then(|m| m.as_str()).unwrap_or("");
    let id = match id { Some(i) if !i.is_null() => i, _ => return None };
    let params = msg.get("params").cloned().unwrap_or(json!({}));
    Some(match method {
        "initialize" => {
            let asked = params.get("protocolVersion").and_then(|v| v.as_str()).unwrap_or("");
            let version = if VERSIONS.contains(&asked) { asked } else { VERSIONS[0] };
            reply(&id, json!({"protocolVersion": version, "capabilities": {"tools": {}},
                "serverInfo": {"name": "lockpick-gto", "title": "Lockpick GTO", "version": crate::VERSION},
                "instructions": GUIDE}))
        }
        "ping" => reply(&id, json!({})),
        "tools/list" => reply(&id, json!({"tools": tools()})),
        "tools/call" => {
            let name = params.get("name").and_then(|n| n.as_str()).unwrap_or("");
            let args = params.get("arguments").cloned().unwrap_or(Value::Object(Map::new()));
            match call(dir, jobs, name, &args) {
                Ok(text) => reply(&id, json!({"content": [{"type": "text", "text": text}], "isError": false})),
                Err(e) => reply(&id, json!({"content": [{"type": "text", "text": e}], "isError": true})),
            }
        }
        _ => problem(&id, -32601, &format!("this connector does not answer {method}")),
    })
}

/// Read messages, one per line, until the assistant closes the stream.
pub fn serve(dir: PathBuf) -> Result<Value, String> {
    let stdin = std::io::stdin();
    let mut out = std::io::stdout();
    let mut jobs = Jobs::new();
    for line in stdin.lock().lines() {
        let line = match line { Ok(l) => l, Err(_) => break };
        if line.trim().is_empty() { continue; }
        let send = |out: &mut std::io::Stdout, v: &Value| { let _ = writeln!(out, "{}", serde_json::to_string(v).unwrap()); let _ = out.flush(); };
        match serde_json::from_str::<Value>(&line) {
            Err(_) => send(&mut out, &problem(&Value::Null, -32700, "that line is not JSON")),
            Ok(Value::Array(batch)) => { let answers: Vec<Value> = batch.iter().filter_map(|m| answer(&dir, &mut jobs, m)).collect(); if !answers.is_empty() { send(&mut out, &Value::Array(answers)); } }
            Ok(msg) => { if let Some(a) = answer(&dir, &mut jobs, &msg) { send(&mut out, &a); } }
        }
    }
    jobs.stop_all();
    std::process::exit(0);
}

/// What to paste into an assistant's settings so it starts this connector.
pub fn config(dir: &PathBuf) -> Value {
    let exe = std::env::current_exe().map(|p| p.display().to_string()).unwrap_or_else(|_| "pontiac".into());
    let entry = json!({"command": exe, "args": ["mcp"]});
    json!({
        "ok": true,
        "paste_this": {"mcpServers": {"lockpick": entry}},
        "claude_desktop": "Claude desktop app: Settings, Developer, Edit Config. Put the \"lockpick\" entry inside \"mcpServers\" in claude_desktop_config.json, save, and restart the app.",
        "claude_code": format!("Claude Code: claude mcp add lockpick -- \"{exe}\" mcp"),
        "other_assistants": "Any assistant that takes a local MCP server over standard input and output: the command is this program, the one argument is mcp.",
        "solves_are_kept_in": dir.display().to_string(),
        "guide": "docs/AI_TUTOR.md, also given to the assistant when it connects and by its guide tool",
    })
}

/// Where the Claude desktop app keeps its list of connectors on this computer.
fn claude_desktop_config() -> Option<PathBuf> {
    let env = |k: &str| std::env::var_os(k).map(PathBuf::from);
    if cfg!(windows) { env("APPDATA").map(|p| p.join("Claude").join("claude_desktop_config.json")) }
    else if cfg!(target_os = "macos") { env("HOME").map(|p| p.join("Library/Application Support/Claude/claude_desktop_config.json")) }
    else { env("XDG_CONFIG_HOME").or_else(|| env("HOME").map(|p| p.join(".config"))).map(|p| p.join("Claude/claude_desktop_config.json")) }
}

/// Add (or remove) Lockpick in the Claude desktop app's list of connectors. Everything else in the file is kept,
/// and the file as it was is copied beside it first.
pub fn install(file: Option<&str>, remove: bool) -> Result<Value, String> {
    let path = file.map(PathBuf::from).or_else(claude_desktop_config).ok_or("cannot tell where the Claude desktop app keeps its settings on this computer; use pontiac mcp --config and paste the entry by hand")?;
    let folder = path.parent().ok_or("that settings path has no folder")?;
    if file.is_none() && !folder.is_dir() { return Err(format!("the Claude desktop app does not seem to be installed here (no folder {}). Install it and open it once, then run this again; for another assistant use pontiac mcp --config", folder.display())); }
    let mut cfg: Value = match std::fs::read_to_string(&path) {
        Ok(t) if !t.trim().is_empty() => serde_json::from_str(&t).map_err(|e| format!("{} is not valid JSON ({e}); nothing was changed. Fix or delete that file, then run this again", path.display()))?,
        _ => json!({}),
    };
    if !cfg.is_object() { return Err(format!("{} does not hold a settings object; nothing was changed", path.display())); }
    let mut backup = Value::Null;
    if path.is_file() { let b = path.with_extension("json.before-lockpick"); std::fs::copy(&path, &b).map_err(|e| format!("could not copy the settings file before changing it: {e}"))?; backup = json!(b.display().to_string()); }
    let exe = std::env::current_exe().map_err(|e| format!("cannot find this program: {e}"))?.display().to_string();
    let servers = cfg.as_object_mut().unwrap().entry("mcpServers").or_insert(json!({}));
    let servers = servers.as_object_mut().ok_or("\"mcpServers\" in the settings file is not an object; nothing was changed")?;
    let was_there = servers.contains_key("lockpick");
    if remove { servers.remove("lockpick"); } else { servers.insert("lockpick".into(), json!({"command": exe, "args": ["mcp"]})); }
    std::fs::write(&path, serde_json::to_string_pretty(&cfg).unwrap()).map_err(|e| format!("could not write {}: {e}", path.display()))?;
    Ok(json!({
        "ok": true,
        "done": if remove { if was_there { "Lockpick was taken out of the Claude desktop app's connectors." } else { "Lockpick was not in the Claude desktop app's connectors; nothing to take out." } } else if was_there { "Lockpick was already linked; the entry now points at this program." } else { "Lockpick is linked to the Claude desktop app." },
        "next": "Close the Claude desktop app completely (from the tray icon near the clock, choose Quit) and open it again.",
        "settings_file": path.display().to_string(),
        "copy_of_the_file_as_it_was": backup,
        "keep_this_program_where_it_is": exe,
    }))
}
