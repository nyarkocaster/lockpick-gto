import { reactive } from "vue";
import sampleUrl from "../assets/sample-k97.plib?url";
import * as api from "./api";

/** The first-run card and the three pointers that follow the sample solve. Nothing here goes online: the sample is
    a small solved file that ships inside the program. */
const KEY = "lockpick.welcomed";
const seen = () => { try { return localStorage.getItem(KEY) === "1"; } catch { return true; } };
export const SAMPLE_NAME = "Sample: K 9 7 flop, heads-up, 15 bb, re-raised pot";
export const welcome = reactive({ card: !seen(), tour: 0, busy: false, error: "" });
export function dismissWelcome() { welcome.card = false; try { localStorage.setItem(KEY, "1"); } catch { /* not kept: the card comes back next time */ } }

type Outcome = { ok: boolean; error: string };
let opener: ((e: api.LibraryEntry) => Promise<Outcome>) | null = null; let shower: (() => void) | null = null;
/** the app hands over how a library entry is opened and how the result page is shown */
export function setSampleOpener(open: (e: api.LibraryEntry) => Promise<Outcome>, show: () => void) { opener = open; shower = show; }

/** Puts the sample in the library (once), opens it as a result and starts the pointers. */
export async function openSample() {
  if (welcome.busy || !opener) return;
  welcome.busy = true; welcome.error = "";
  try {
    let entry = (await api.libraryEntries()).find((e) => e.name === SAMPLE_NAME);
    if (!entry) {
      const bytes = new Uint8Array(await (await fetch(sampleUrl)).arrayBuffer());
      entry = await api.libraryImportFile(Array.from(bytes), `${SAMPLE_NAME}.plib`);
    }
    const r = await opener(entry);
    if (!r.ok) throw new Error(r.error || "The sample could not be opened.");
    shower?.(); dismissWelcome(); welcome.tour = 1;
  } catch (e) { welcome.error = String((e as Error).message ?? e).replace(/^Error: /, "").replace(/^"(.*)"$/s, "$1"); }
  welcome.busy = false;
}
