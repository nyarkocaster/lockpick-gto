// How far along a solve is, shown so that it moves evenly with the clock.
//
// A solve stops when a measurement says it is close enough to balanced play. That measurement is only taken every
// ten steps, it does not fall smoothly (it can rise for a while before falling again), and on a large tree ten steps
// are minutes. A bar drawn straight from it stands still, jumps, and stalls. So the bar here is driven by time: from
// the steps done, the pace of the steps and the readings so far it keeps an estimate of when the solve will end, and
// it always moves at the speed that would bring it to the end at that moment. A better estimate changes its speed,
// never its position, so it does not jump and never goes back.

export interface Reading { step: number; gap: number }
/** the solver measures its accuracy every this many steps */
const CHECK_EVERY = 10;
/** the steps at which the solver starts its average afresh (engine/src/solver.rs) */
const FRESH = [64, 256, 1024];
export interface PaceNow { /** 0 to 100 */ pct: number; /** seconds still to go, or null while that cannot be told */ left: number | null; /** steps the solve is expected to take */ steps: number }

/** Steps a two-player solve usually takes to come within `target` percent of the pot, before anything is measured.
 *  From timed solves (checks/src/speedprobe.rs): at 0.5% a flop with stacks of 1.5, 4.5 and 6 times the pot took 40,
 *  90 to 110 and 130 steps, so about 20 + 19 for each pot in the stack; a turn about three quarters of that and a
 *  river about four tenths. A tighter target takes more: about 1.35 times for 0.3%, 1.75 times for 0.2%.
 *  `stackToPot` is the stack behind over the pot (0: not known, taken as 4.5). */
export function usualSteps(target: number, boardCards = 3, stackToPot = 0): number {
  const spr = stackToPot > 0 ? Math.min(12, stackToPot) : 4.5;
  const street = boardCards >= 5 ? 0.42 : boardCards === 4 ? 0.75 : 1;
  return Math.max(25, Math.min(600, street * (20 + 19 * spr) * Math.pow(0.5 / Math.max(0.02, target), 0.6)));
}

/** The step at which the target should be reached, from the readings so far. The gap closes roughly as a power of the
 *  step count; the power is read from the last few readings and kept within what solves really do, so one reading
 *  that went the wrong way (they do, for a while) cannot send the estimate to the moon. */
export function expectedSteps(readings: Reading[], step: number, target: number, maxSteps: number, boardCards = 3, stackToPot = 0): number {
  const prior = Math.min(maxSteps, usualSteps(target, boardCards, stackToPot));
  if (!(target > 0)) return maxSteps;
  // The solver starts its running average afresh at steps 64, 256 and 1024 (that is what lets hard spots finish
  // sooner). For a while after each fresh start the measured gap is thrown up, often two- or threefold, before it
  // comes back down below where it was. Readings from that stretch say nothing about the pace, so they are left out;
  // and a solve that has not finished by the fresh start will not finish in the stretch right after it.
  const upset = (st: number) => FRESH.some((f) => st > f && st <= f * 1.45);
  const all = readings.filter((r) => r.gap > 0);
  const rs = all.filter((r) => !upset(r.step) || r.gap <= target);
  const fresh = FRESH.find((f) => step <= f * 1.45 && (all.length ? all[all.length - 1].step : 0) > f * 0.6);
  const floor = fresh && !(all.length && all[all.length - 1].gap <= target) ? fresh * 1.3 : 0;
  const nextCheck = Math.ceil((step + 1) / CHECK_EVERY) * CHECK_EVERY;
  if (!rs.length) return Math.max(nextCheck, step * 1.25, Math.min(maxSteps, Math.max(floor, prior * 1.1)));
  const last = rs[rs.length - 1];
  if (last.gap <= target) return last.step;
  // the early readings fall much faster than the later ones; from step 20 on the pace is the lasting one
  const late = rs.filter((r) => r.step >= 20); const use = (late.length >= 2 ? late : rs).slice(-5);
  let pace = -1.3;
  if (use.length >= 2) {
    const xs = use.map((r) => Math.log(r.step)), ys = use.map((r) => Math.log(r.gap)); const mx = xs.reduce((t, x) => t + x, 0) / xs.length, my = ys.reduce((t, y) => t + y, 0) / ys.length;
    const den = xs.reduce((t, x) => t + (x - mx) * (x - mx), 0); const slope = den > 0 ? xs.reduce((t, x, i) => t + (x - mx) * (ys[i] - my), 0) / den : pace;
    pace = slope > -0.7 ? -1.3 : Math.max(-3, slope); // flat or rising for now: assume the usual pace from here
  }
  // a reading that has gone up is measured from the best one so far: the fall resumes from about there
  const best = rs.reduce((b, r) => (r.gap < b.gap ? r : b), last);
  const from = last.gap > best.gap * 1.05 ? { step: last.step, gap: Math.sqrt(last.gap * best.gap) } : last;
  const fit = from.step * Math.pow(target / from.gap, 1 / pace);
  const w = Math.min(1, (rs.length - 1) / 2); // one reading says little; three say most of it
  // A solve can only stop at a measurement, and those come every tenth step. And a solve that looks a step or two
  // from done often needs a fair few more (the last stretch is the slow one), so the estimate leans long: an end
  // that comes early is a pleasant surprise, a bar that sits at the end waiting is not.
  const lean = (1.1 + 0.1 * w) * ((1 - w) * Math.max(prior, step + 1) + w * fit);
  // however close the last reading, three tenths again of the steps so far are kept in hand
  return Math.max(nextCheck, Math.min(maxSteps, Math.max(lean, step * 1.3, floor)));
}

export class SolvePace {
  private began = 0; private last = 0; private shown = 0; private firstStepAt = 0; private firstStep = 0; private readings: Reading[] = []; private steps = 0; private done = false;
  /** `boardCards`: 3 for a flop, 4 a turn, 5 a river; rivers need fewer steps than flops */
  constructor(private target: number, private maxSteps: number, private boardCards = 3, private stackToPot = 0) {}
  /** Call a few times a second with the clock, the step count and the latest reading (gap 0: none yet). */
  tick(now: number, step: number, reading: Reading | null, maxSteps?: number): PaceNow {
    if (maxSteps && maxSteps > 1) this.maxSteps = maxSteps; // the solver's own limit, once it has said it
    if (!this.began) { this.began = now; this.last = now; }
    const dt = Math.max(0, (now - this.last) / 1000); this.last = now;
    if (reading && reading.gap > 0 && reading.step > 0 && (!this.readings.length || this.readings[this.readings.length - 1].step !== reading.step || this.readings[this.readings.length - 1].gap !== reading.gap)) this.readings.push({ ...reading });
    if (step > 0 && !this.firstStepAt) { this.firstStepAt = now; this.firstStep = step; }
    const lastR = this.readings[this.readings.length - 1];
    if (this.target > 0 && lastR && lastR.gap <= this.target) this.done = true;
    if (this.done) { this.shown = 1; return { pct: 100, left: 0, steps: step }; }
    const want = expectedSteps(this.readings, step, this.target, this.maxSteps, this.boardCards, this.stackToPot);
    this.steps = this.steps ? this.steps + (want - this.steps) * Math.min(1, dt / 2) : want; // the estimate itself turns gently
    const CAP = 0.985;
    if (step === 0 || now - this.began < 1) {
      // the tree is being built, or the first step is under way: no pace yet, so a slow start that never passes 4%
      this.shown = Math.max(this.shown, 0.04 * (1 - Math.exp(-(now - this.began) / 15000)));
      return { pct: this.shown * 100, left: null, steps: this.steps };
    }
    // seconds a step takes: from the steps seen after the first (the first carries the building of the tree)
    const perStep = step > this.firstStep ? (now - this.firstStepAt) / 1000 / (step - this.firstStep) : (this.firstStepAt - this.began) / 1000 / Math.max(1, this.firstStep);
    const left = Math.max(0.3, (this.steps - step) * perStep);
    this.shown = Math.min(CAP, this.shown + ((CAP - this.shown) * dt) / Math.max(left, dt));
    const sure = step >= 5 && (this.readings.length >= 1 || !(this.target > 0));
    return { pct: this.shown * 100, left: sure ? left : null, steps: this.steps };
  }
}
/** "about 40 s left", "about 3 min left" */
export function leftWords(sec: number | null): string {
  if (sec === null || !(sec >= 0)) return "";
  if (sec < 8) return "a few seconds left";
  if (sec < 50) return `about ${Math.round(sec / 5) * 5} s left`;
  if (sec < 3300) return `about ${Math.max(1, Math.round(sec / 60))} min left`;
  return `about ${(sec / 3600).toFixed(1)} h left`;
}
