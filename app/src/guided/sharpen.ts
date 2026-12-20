// An early look at a solve: the result opens once the solve is within 1% of the pot, and the solve is then taken on
// to its real accuracy while the page is already being read. Only one solve runs at a time, so anything that starts
// another (a new spot, the queue, the leak finder, a node lock in another tab) first stops the sharpening under way.
export { noteSharpening, sharpeningNow, stopSharpening } from "./api";

/** the accuracy at which a result is opened early, in percent of the pot */
export const EARLY_PCT = 1;
/** an early look is only taken when the target is well below it: there is little to wait for otherwise */
export const wantsEarly = (targetPct: number) => targetPct > 0 && targetPct <= 0.6;

// The early look is a standing choice, kept on this computer; on unless switched off in Settings.
import { ref } from "vue";
const KEY = "lockpick.early";
export const earlyOn = ref((() => { try { return localStorage.getItem(KEY) !== "off"; } catch { return true; } })());
export function setEarly(on: boolean) { earlyOn.value = on; try { localStorage.setItem(KEY, on ? "on" : "off"); } catch { /* not remembered */ } }
