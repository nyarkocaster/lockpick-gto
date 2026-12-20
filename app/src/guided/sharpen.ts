// An early look at a solve: the result opens once the solve is within 1% of the pot, and the solve is then taken on
// to its real accuracy while the page is already being read. Only one solve runs at a time, so anything that starts
// another (a new spot, the queue, the leak finder, a node lock in another tab) first stops the sharpening under way.
export { noteSharpening, sharpeningNow, stopSharpening } from "./api";

/** the accuracy at which a result is opened early, in percent of the pot */
export const EARLY_PCT = 1;
/** an early look is only taken when the target is well below it: there is little to wait for otherwise */
export const wantsEarly = (targetPct: number) => targetPct > 0 && targetPct <= 0.6;
