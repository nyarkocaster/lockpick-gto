// "Report a problem": a ready-made report the user copies and pastes where reports go. Nothing is sent by the program;
// the text is shown first, so the user sees exactly what is shared.
import { ref } from "vue";
import { memory } from "./memory";
import { colourSet } from "./palette";

export const VERSION = "0.15.0";
export const DISCORD = "https://discord.gg/Fy643GuCgU";
/** where reports go, the usual place first */
export const REPORT_PLACES: { id: string; name: string; url: string; how: string }[] = [
  { id: "discord", name: "the Lockpick Discord", url: DISCORD, how: "Paste the report as a new post in the bug-reports channel." },
  { id: "github", name: "GitHub Issues", url: "https://github.com/nyarkocaster/pontiac-solver/issues/new", how: "Needs a free GitHub account. Paste the report into the box and add a title." },
];
export const reportOpen = ref(false);

// the last few errors the page raised, with the time, for the report
const errors: string[] = [];
export function noteError(what: unknown) {
  const text = String((what as { message?: string })?.message ?? what).replace(/\s+/g, " ").slice(0, 300);
  if (!text) return;
  errors.push(`${new Date().toTimeString().slice(0, 8)} ${text}`);
  if (errors.length > 5) errors.shift();
}
export function watchErrors() {
  window.addEventListener("error", (e) => noteError(e.error ?? e.message));
  window.addEventListener("unhandledrejection", (e) => noteError(e.reason));
}

function system(): string {
  const ua = navigator.userAgent;
  const m = ua.match(/Windows NT ([\d.]+)/);
  if (m) return `Windows (NT ${m[1]})`;
  if (/Mac OS X/.test(ua)) return `macOS ${(ua.match(/Mac OS X ([\d_]+)/)?.[1] ?? "").replace(/_/g, ".")}`.trim();
  if (/Linux/.test(ua)) return "Linux";
  return ua.slice(0, 80);
}
export interface ReportContext { page: string; results: { title: string; players: number; shown: boolean }[]; look: string; pro: boolean }
/** The report as text: two lines for the user to fill in, then what the program knows about itself. */
export function buildReport(c: ReportContext): string {
  const gb = (mb: number) => (mb > 0 ? `${(mb / 1024).toFixed(1)} GB` : "not known");
  const inApp = typeof window !== "undefined" && "__TAURI_IPC__" in window;
  return [
    `Lockpick GTO ${VERSION}: problem report`,
    "",
    "What happened:",
    "(write here)",
    "",
    "What I expected:",
    "(write here)",
    "",
    "Steps to make it happen again, if known:",
    "(write here)",
    "",
    "--- filled in by the program ---",
    `Version: ${VERSION} (${inApp ? "desktop app" : "browser"})`,
    `System: ${system()}, ${navigator.hardwareConcurrency || "?"} processor threads`,
    `Memory: ${gb(memory.totalMb)} installed, ${gb(memory.availMb)} free`,
    `Window: ${window.innerWidth} x ${window.innerHeight}, ${c.look} page, ${colourSet.value} colours, Pro view ${c.pro ? "on" : "off"}`,
    `Page: ${c.page}`,
    `Results open: ${c.results.length}${c.results.length ? " (" + c.results.map((r) => `${r.shown ? "on screen: " : ""}${r.title}, ${r.players} players`).join("; ").slice(0, 600) + ")" : ""}`,
    `Recent errors: ${errors.length ? "" : "none"}`,
    ...errors.map((e) => `  ${e}`),
  ].join("\n");
}
