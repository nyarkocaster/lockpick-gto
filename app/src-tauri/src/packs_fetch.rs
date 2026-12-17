//! Ready-made packs fetched by the program itself. Kept out of `study_core.rs` so the headless program, which shares
//! that file, does not carry a web client it never uses.
use crate::study_core::{library_dir, library_pack_add, pack_paths, Pack};
use serde::Serialize;
use std::io::Read;
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering};

// ---------- packs fetched by the program itself: the one place it goes online, and only when asked ----------

/// A ready-made pack that can be fetched: its file on the project's own pages, and whether it is on this computer.
#[derive(Serialize, Clone, Debug, Default)]
pub struct PackOffer { pub file: String, pub title: String, pub megabytes: f64, pub flops: u32, pub installed: bool }
/// (file, title, megabytes): the first library batch, 200 flops each. The list is fixed in the program: nothing is
/// looked up to show it.
const PACK_OFFERS: [(&str, &str, f64); 6] = [
    ("lockpick-library-hu-15bb-no-ante", "Heads-up, 15 bb, no ante", 10.5), ("lockpick-library-hu-15bb-ante", "Heads-up, 15 bb, with an ante", 10.2),
    ("lockpick-library-hu-20bb-no-ante", "Heads-up, 20 bb, no ante", 12.0), ("lockpick-library-hu-20bb-ante", "Heads-up, 20 bb, with an ante", 11.7),
    ("lockpick-library-hu-25bb-no-ante", "Heads-up, 25 bb, no ante", 13.5), ("lockpick-library-hu-25bb-ante", "Heads-up, 25 bb, with an ante", 13.1),
];
/// where the files are fetched from; `LOCKPICK_PACKS_URL` points the tests at a server of their own
fn packs_url() -> String { std::env::var("LOCKPICK_PACKS_URL").unwrap_or_else(|_| "https://raw.githubusercontent.com/nyarkocaster/lockpick-gto/library-1210/packs".into()) }
fn fetched_dir(file: &str) -> PathBuf { library_dir().join("packs").join(file) }
/// a fetched pack counts as installed when a folder under it holds `rows.jsonl` and that folder is on the list
fn fetched_roots(file: &str) -> Vec<PathBuf> {
    let dir = fetched_dir(file); let mut out = Vec::new();
    if dir.join("rows.jsonl").is_file() { out.push(dir.clone()); }
    for e in std::fs::read_dir(&dir).into_iter().flatten().flatten() { if e.path().join("rows.jsonl").is_file() { out.push(e.path()); } }
    out
}
pub fn library_pack_offers() -> Vec<PackOffer> {
    let listed = pack_paths();
    PACK_OFFERS.iter().map(|(file, title, mb)| PackOffer { file: file.to_string(), title: title.to_string(), megabytes: *mb, flops: 200,
        installed: fetched_roots(file).iter().any(|r| listed.contains(&r.to_string_lossy().to_string())) }).collect()
}
/// bytes fetched so far and bytes in all, for the pack being fetched; (0, 0) when none is
pub static FETCH_DONE: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
pub static FETCH_TOTAL: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
static FETCH_BUSY: AtomicBool = AtomicBool::new(false);
static FETCH_STOP: AtomicBool = AtomicBool::new(false);
pub fn library_pack_fetch_progress() -> [f64; 2] { [FETCH_DONE.load(Ordering::Relaxed) as f64, FETCH_TOTAL.load(Ordering::Relaxed) as f64] }
pub fn library_pack_fetch_cancel() { FETCH_STOP.store(true, Ordering::Relaxed); }
/// Fetches one of the offered packs, unpacks it into the library's own folder and puts it on the list. Only a name
/// from the fixed list is accepted, so nothing else can be fetched through this.
pub fn library_pack_fetch(file: &str) -> Result<Vec<Pack>, String> {
    if !PACK_OFFERS.iter().any(|(f, _, _)| *f == file) { return Err("That pack is not one of the packs on offer.".into()); }
    if FETCH_BUSY.swap(true, Ordering::SeqCst) { return Err("Another pack is being fetched. Wait for it to finish.".into()); }
    FETCH_STOP.store(false, Ordering::Relaxed); FETCH_DONE.store(0, Ordering::Relaxed); FETCH_TOTAL.store(0, Ordering::Relaxed);
    let out = fetch_pack(file);
    FETCH_BUSY.store(false, Ordering::SeqCst); FETCH_DONE.store(0, Ordering::Relaxed); FETCH_TOTAL.store(0, Ordering::Relaxed);
    out
}
fn fetch_pack(file: &str) -> Result<Vec<Pack>, String> {
    let url = format!("{}/{file}.zip", packs_url().trim_end_matches('/'));
    let offline = "The pack could not be fetched. Check the connection and try again, or download it in a browser from the Lockpick page on GitHub and add its folder here.";
    let resp = ureq::AgentBuilder::new().timeout_connect(std::time::Duration::from_secs(15)).timeout_read(std::time::Duration::from_secs(30)).build()
        .get(&url).call().map_err(|e| format!("{offline} ({e})"))?;
    let total: u64 = resp.header("Content-Length").and_then(|v| v.parse().ok()).unwrap_or(0);
    if total > 200 << 20 { return Err("The file on offer is far larger than a pack should be, so it was not fetched.".into()); }
    FETCH_TOTAL.store(total, Ordering::Relaxed);
    let mut bytes: Vec<u8> = Vec::with_capacity(total as usize); let mut reader = resp.into_reader(); let mut buf = vec![0u8; 64 << 10];
    loop {
        if FETCH_STOP.load(Ordering::Relaxed) { return Err("Stopped. Nothing was added.".into()); }
        let n = reader.read(&mut buf).map_err(|e| format!("{offline} ({e})"))?; if n == 0 { break; }
        bytes.extend_from_slice(&buf[..n]); FETCH_DONE.store(bytes.len() as u64, Ordering::Relaxed);
        if bytes.len() > 200 << 20 { return Err("The file on offer is far larger than a pack should be, so it was not fetched.".into()); }
    }
    if total > 0 && (bytes.len() as u64) < total { return Err(format!("{offline} (the download stopped part way)")); }
    // unpack beside the final place, then move it in whole: a pack is never left half there
    let dest = fetched_dir(file); let tmp = library_dir().join("packs").join(format!("{file}.part"));
    let _ = std::fs::remove_dir_all(&tmp); std::fs::create_dir_all(&tmp).map_err(|e| format!("Could not write to the library: {e}"))?;
    let unpack = (|| -> Result<(), String> {
        let mut zip = zip::ZipArchive::new(std::io::Cursor::new(&bytes)).map_err(|_| "The file fetched is not a pack: it could not be opened.".to_string())?;
        for i in 0..zip.len() {
            let mut f = zip.by_index(i).map_err(|e| format!("The pack could not be unpacked: {e}"))?;
            // only names that stay inside the folder
            let Some(rel) = f.enclosed_name().map(|p| p.to_path_buf()) else { continue };
            let to = tmp.join(rel);
            if f.is_dir() { std::fs::create_dir_all(&to).map_err(|e| e.to_string())?; continue; }
            if let Some(parent) = to.parent() { std::fs::create_dir_all(parent).map_err(|e| e.to_string())?; }
            let mut w = std::fs::File::create(&to).map_err(|e| format!("Could not write to the library: {e}"))?;
            std::io::copy(&mut f, &mut w).map_err(|e| format!("Could not write to the library: {e}"))?;
        }
        Ok(())
    })();
    if let Err(e) = unpack { let _ = std::fs::remove_dir_all(&tmp); return Err(e); }
    let has = tmp.join("rows.jsonl").is_file() || std::fs::read_dir(&tmp).into_iter().flatten().flatten().any(|e| e.path().join("rows.jsonl").is_file());
    if !has { let _ = std::fs::remove_dir_all(&tmp); return Err("The file fetched is not a pack: it has no table of flops.".into()); }
    let _ = std::fs::remove_dir_all(&dest);
    std::fs::rename(&tmp, &dest).map_err(|e| format!("Could not write to the library: {e}"))?;
    library_pack_add(&dest.to_string_lossy())
}

