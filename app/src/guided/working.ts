// Which result tabs have a solve under way right now, and of what kind. Another page that wants to read such a
// result (Difference, Adjust) can then say why it has to wait and for what, and carry on by itself afterwards.
import { reactive } from "vue";
export const working = reactive(new Map<number, string>());
/** Wraps a call that replaces or extends a tab's solve. Places from 9000 up are solves kept out of sight. */
export function whileWorking<T>(slot: number, what: string, r: T): T {
  if (slot > 0 && slot < 9000 && r instanceof Promise) { working.set(slot, what); void r.finally(() => { if (working.get(slot) === what) working.delete(slot); }).catch(() => undefined); }
  return r;
}
