<template>
  <!-- The difference between the decision on screen and the same decision in another solve: another result tab, or this result with its locks. -->
  <div class="flex-1 min-h-0 flex flex-col gap-2" data-diff>
    <div class="shrink-0 flex flex-wrap items-center gap-x-4 gap-y-1 rounded-lg border border-rule bg-surface px-3 py-1.5 text-sm">
      <b class="font-display text-base">Difference</b>
      <label v-if="choices.length" class="flex items-center gap-1.5">This decision, compared with
        <select v-model="pick" class="d-input max-w-[26rem]" aria-label="What to compare this decision with">
          <option v-for="c in choices" :key="c.key" :value="c.key">{{ c.label }}{{ c.busy ? " (" + c.busy + " now)" : "" }}</option>
        </select>
      </label>
      <span class="ml-auto flex items-center gap-2">
        <span v-if="choices.length" class="seg" role="group" aria-label="How much this page shows" title="Simple: what changed, why, and which hands. Full: every number, the hands that change most, and one hand at a time.">
          <button :class="full ? '' : 'seg-on'" data-diff-simple @click="setFull(false)">Simple</button>
          <button :class="full ? 'seg-on' : ''" data-diff-full @click="setFull(true)">Full</button>
        </span>
        <button v-if="canBeside" class="d-btn" :aria-pressed="beside" title="Shows the result next to this page. Walk through the hand there and the difference follows it." data-beside @click="$emit('beside')">{{ beside ? "Hide the result" : "Show the result beside" }}</button>
        <button class="d-btn" @click="$emit('close')">Back to the result</button>
      </span>
    </div>

    <!-- nothing to compare with: say how to get something -->
    <div v-if="!choices.length" class="flex-1 min-h-0 overflow-y-auto rounded-xl border border-rule bg-surface p-6 flex items-center justify-center">
      <div class="max-w-[44rem]">
        <h2 class="font-display font-extrabold text-xl">Nothing to compare with yet</h2>
        <p class="mt-1 text-sm">Difference puts one decision from two solves next to each other and shows what moved: how often the range bets, what it is worth, and which hands changed. It needs a second solve. There are two ways to get one.</p>
        <div class="mt-4 grid gap-3" :class="narrow ? 'grid-cols-1' : 'grid-cols-2'">
          <div class="d-way"><span class="d-num">1</span><div><b>Solve the spot again with one thing changed.</b><p>Press New spot, change a bet size, a stack, a range or a board card, and solve. Both results stay open as tabs. Come back to either one and press Difference.</p></div></div>
          <div class="d-way"><span class="d-num">2</span><div><b>Change how a player plays in this result.</b><p>At any decision, open “Change how … plays here (node lock)”, set what the player does, and solve again. Difference then compares this result with and without the lock.</p></div></div>
        </div>
        <p class="mt-4 text-sm text-muted">Good first comparisons: a small bet against a big one on the flop; the same flop with a different turn card; an opponent who never bluffs the river.</p>
      </div>
    </div>
    <!-- a result that is being solved again cannot be read: say which, why, and that this page carries on by itself -->
    <div v-else-if="waiting" class="flex-1 rounded-xl border border-rule bg-surface p-6 flex items-center justify-center" role="status" data-diff-waiting>
      <div class="max-w-[40rem] text-sm"><p class="font-bold"><span class="thinking mr-2 align-middle" aria-hidden="true"><i></i><i></i><i></i></span>{{ waiting }}</p><p class="mt-1 text-muted">Nothing needs doing. The comparison appears here by itself when that solve has finished. Its progress is in the bar at the top.</p></div>
    </div>
    <div v-else-if="busy && !here" class="flex-1 rounded-xl border border-rule bg-surface p-6 text-sm text-muted flex items-center justify-center" role="status">Working out the difference…</div>
    <div v-else-if="error" class="flex-1 rounded-xl border border-rule bg-surface p-6 flex items-center justify-center" data-diff-error>
      <div class="max-w-[40rem] text-sm"><p class="font-bold">This decision cannot be compared with {{ pickedTitle }}.</p><p class="mt-1 text-danger font-bold" role="alert">{{ error }}</p><p v-if="choices.length > 1" class="mt-2 text-muted">Another result can be picked at the top.</p></div>
    </div>

    <template v-else-if="here && there">
    <!-- in short: the whole page in three lines, in the order the panels under it go -->
    <div class="shrink-0 rounded-lg border border-rule bg-surface px-3 py-2" data-diff-short>
      <p class="text-xs text-muted" data-diff-where><b class="text-ink">Both solves at the same point:</b> {{ where }}. <span class="ml-1">It does not matter where the other tab is showing.</span></p>
      <p class="mt-1 text-[15px] font-bold leading-snug" data-short-what>{{ inShort.what }}</p>
      <p v-if="inShort.why" class="mt-0.5 text-sm leading-snug" data-short-why><b>Why:</b> {{ inShort.why }}</p>
      <p v-if="inShort.hands" class="mt-0.5 text-sm leading-snug" data-short-hands><b>Shows most in:</b> {{ inShort.hands }}</p>
      <p class="mt-1 text-xs text-muted"><i class="d-tag d-tag-a"></i><b>Here</b> / this solve = the result you came from<span class="mx-2">·</span><i class="d-tag d-tag-b"></i><b>There</b> / the other = {{ pickedTitle }}</p>
    </div>
    <div class="flex-1 min-h-0 grid gap-2" :class="narrow ? 'grid-cols-1 overflow-y-auto content-start' : 'grid-cols-[minmax(0,1fr)_minmax(0,0.9fr)_minmax(0,1.1fr)]'">
      <!-- 3. the chart, hand by hand -->
      <section class="d-panel order-3" :class="narrow ? '' : 'min-h-0 overflow-y-auto'">
        <div class="flex flex-wrap items-center gap-x-3 gap-y-1.5">
          <h2 class="d-title"><span class="d-ord">3</span>Hand by hand</h2>
          <div class="seg" role="group" aria-label="What the chart shows">
            <button :class="view === 'change' ? 'seg-on' : ''" data-view="change" @click="view = 'change'">Change</button>
            <button :class="view === 'here' ? 'seg-on' : ''" data-view="here" @click="view = 'here'">This solve</button>
            <button :class="view === 'there' ? 'seg-on' : ''" data-view="there" @click="view = 'there'">The other</button>
          </div>
          <label v-show="view === 'change'" class="flex items-center gap-1 text-sm">Change in
            <select v-model="measure" class="d-input" aria-label="Which play the chart shows the change in">
              <option value="raise">betting and raising</option>
              <option value="call">checking and calling</option>
              <option value="fold">folding</option>
            </select>
          </label>
        </div>
        <div class="mt-2 grid grid-cols-13 gap-[2px] mx-auto w-full" style="max-width: min(100%, calc(100vh - 17rem))" role="group" :aria-label="view === 'change' ? `Change in ${GROUPS.find((g) => g.id === measure)!.word.toLowerCase()} for each kind of hand` : 'How each kind of hand plays'" data-diffgrid>
          <button v-for="(c, i) in cells" :key="i" class="d-cell" :class="sel === i ? 'd-cell-on' : ''" :style="{ background: c.bg, color: c.fg }" :title="c.tip" @click="sel = sel === i ? -1 : i">{{ label(i) }}</button>
        </div>
        <div class="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs">
          <template v-if="view === 'change'">
            <span class="flex items-center gap-1.5"><i class="d-swatch d-sw-more"></i>More often in the other solve</span>
            <span class="flex items-center gap-1.5"><i class="d-swatch d-sw-less"></i>Less often</span>
            <span class="flex items-center gap-1.5"><i class="d-swatch" style="background: rgb(var(--paper)); border: 1px solid rgb(var(--rule))"></i>The same</span>
          </template>
          <template v-else>
            <span v-for="(a, k) in (view === 'here' ? here : there).actions" :key="k" class="flex items-center gap-1.5"><i class="d-swatch" :style="{ background: (view === 'here' ? hereColors : thereColors)[k] }"></i>{{ actName(view === 'here' ? here : there, k) }}</span>
          </template>
          <span class="flex items-center gap-1.5 text-muted"><i class="d-swatch" style="background: rgb(var(--rule))"></i>Not in the range here</span>
        </div>
        <p v-show="full" class="explain mt-2 text-xs text-muted">“Change” colours each kind of hand by how much more or less often it makes the chosen play in the other solve. “This solve” and “The other” show the two strategies themselves. Click a square to see that hand's numbers.</p>
      </section>

      <!-- 1. the whole range, and one hand -->
      <section class="d-panel order-1" :class="narrow ? '' : 'min-h-0 overflow-y-auto'">
        <div class="flex items-baseline justify-between gap-2"><h2 class="d-title"><span class="d-ord">1</span>What changed</h2><span class="text-sm text-muted">{{ names[here.player] }} to act · pot {{ fmt(here.pot) }}</span></div>
        <p class="mt-1 text-sm" data-headline>{{ headline }}</p>
        <div class="mt-3 space-y-2" data-bars>
          <div v-for="side in sides" :key="side.id">
            <div class="flex items-baseline justify-between text-xs"><span class="font-bold"><i class="d-tag" :class="side.id === 'here' ? 'd-tag-a' : 'd-tag-b'"></i>{{ side.name }}</span><span class="text-muted truncate ml-2">{{ side.title }}</span></div>
            <div class="mt-0.5 flex h-7 rounded-md overflow-hidden border border-rule">
              <div v-for="(a, k) in side.v.actions" v-show="side.v.action_freqs[k] > 0.004" :key="k" class="d-seg" :style="{ width: `${side.v.action_freqs[k] * 100}%`, background: side.colors[k] }" :title="`${actName(side.v, k)}: ${pc(side.v.action_freqs[k])}`"><span v-if="side.v.action_freqs[k] > 0.12">{{ actName(side.v, k) }} {{ pc(side.v.action_freqs[k]) }}</span></div>
            </div>
          </div>
        </div>
        <table class="mt-3 w-full text-sm tabular-nums" data-totals>
          <thead><tr class="text-xs text-muted text-left"><th class="font-normal">Whole range</th><th class="font-normal text-right">This solve</th><th class="font-normal text-right">The other</th><th class="font-normal text-right">Change</th></tr></thead>
          <tbody>
            <tr v-for="g in GROUPS" :key="g.id" :class="g.id === measure && view === 'change' ? 'font-bold' : ''">
              <td>{{ g.word }}</td><td class="text-right">{{ pc(total(here, g.id)) }}</td><td class="text-right">{{ pc(total(there, g.id)) }}</td>
              <td class="text-right" :class="tone(total(there, g.id) - total(here, g.id))">{{ signed(total(there, g.id) - total(here, g.id)) }}</td>
            </tr>
            <tr class="border-t border-rule"><td>Worth to {{ names[here.player] }}</td><td class="text-right">{{ fmt(r1(here.ev[here.player])) }}</td><td class="text-right">{{ fmt(r1(there.ev[here.player])) }}</td><td class="text-right" :class="tone((there.ev[here.player] - here.ev[here.player]) / Math.max(1e-9, here.pot))">{{ (there.ev[here.player] - here.ev[here.player] >= 0 ? "+" : "−") + fmt(r1(Math.abs(there.ev[here.player] - here.ev[here.player]))) }}</td></tr>
            <tr><td>Pot</td><td class="text-right">{{ fmt(here.pot) }}</td><td class="text-right">{{ fmt(there.pot) }}</td><td></td></tr>
          </tbody>
        </table>
        <p v-if="approx.length" class="mt-2 text-xs text-muted">The other solve does not have this exact line: {{ approx.join("; ") }}. The nearest line it has is shown.</p>
        <p v-if="rangesDiffer" class="mt-2 text-xs text-muted">The two solves bring different ranges to this decision, so part of the change is who is still here, not how the same hand is played.</p>

        <div v-show="full || one" class="mt-3 rounded-lg border border-rule p-2.5" data-onehand>
          <template v-if="one">
            <div class="flex items-baseline justify-between"><h3 class="font-bold">{{ one.name }}</h3><button class="underline text-xs" @click="sel = -1">clear</button></div>
            <table class="mt-1 w-full text-sm tabular-nums">
              <thead><tr class="text-xs text-muted text-left"><th class="font-normal">Play</th><th class="font-normal text-right">This solve</th><th class="font-normal text-right">The other</th><th class="font-normal text-right">Change</th></tr></thead>
              <tbody>
                <tr v-for="g in GROUPS" :key="g.id"><td>{{ g.word }}</td><td class="text-right">{{ one.a[g.id] === null ? "–" : pc(one.a[g.id]!) }}</td><td class="text-right">{{ one.b[g.id] === null ? "–" : pc(one.b[g.id]!) }}</td><td class="text-right" :class="one.a[g.id] === null || one.b[g.id] === null ? 'text-muted' : tone(one.b[g.id]! - one.a[g.id]!)">{{ one.a[g.id] === null || one.b[g.id] === null ? "" : signed(one.b[g.id]! - one.a[g.id]!) }}</td></tr>
                <tr class="border-t border-rule"><td>Worth</td><td class="text-right">{{ one.evA === null ? "–" : fmt(r1(one.evA)) }}</td><td class="text-right">{{ one.evB === null ? "–" : fmt(r1(one.evB)) }}</td><td></td></tr>
              </tbody>
            </table>
            <p v-if="one.evA === null || one.evB === null" class="mt-1 text-xs text-muted">“–”: the hand is not in the range at this decision in that solve.</p>
          </template>
          <p v-else class="text-sm text-muted">Click a square in the chart, or a hand in the list, to see that hand in both solves.</p>
        </div>
      </section>

      <!-- 3. how to read it, and the hands that move most -->
      <section class="flex flex-col gap-2 order-2" :class="narrow ? '' : 'min-h-0 overflow-y-auto'">
        <!-- why the two differ: measured differences between the two spots, each with what usually follows from it -->
        <div v-if="why || whyBusy || whyNot" class="d-panel" :class="narrow ? 'basis-full' : ''" data-why>
          <div class="flex items-baseline justify-between gap-2"><h2 class="d-title"><span class="d-ord">2</span>Why they differ</h2><span class="text-xs text-muted">“Here”: this solve · “There”: the other</span></div>
          <p v-if="!why && !whyBusy && whyNot" class="mt-1 text-sm text-muted" data-why-not>{{ whyNot }}</p>
          <p v-else-if="!why" class="text-sm text-muted mt-1">Measuring the two spots…</p>
          <template v-else>
            <p v-for="(c, k) in why.changed" :key="'c' + k" class="text-sm" :class="k ? '' : 'mt-1'" data-why-changed>{{ c }}</p>
            <p v-if="why.setup" class="mt-1.5 text-[13px] border-l-2 pl-2" :class="why.single ? 'border-accent font-bold' : 'border-rule'" data-why-setup>{{ why.setup }}</p>
            <!-- several things set up differently: each can be measured alone, by solving this spot with only that one changed -->
            <div v-if="measurable.length > 1 && aside" class="mt-2 rounded-md border border-rule p-2 text-[13px]" data-why-measure>
              <template v-if="measuring">
                <div class="flex items-center gap-2"><span class="flex-1">Solving {{ measuring.k }} of {{ measuring.n }}: this spot with only {{ measuring.word }} changed…</span><button class="d-btn" @click="stopMeasure">Stop</button></div>
                <div class="mt-1.5 h-1.5 bg-rule"><div class="h-full bg-accent" :style="{ width: `${Math.round(measuring.pct * 100)}%` }"></div></div>
              </template>
              <template v-else-if="measured">
                <p><b>Measured.</b> {{ measured.word }}: {{ measured.show(measured.a) }} here, {{ measured.show(measured.b) }} there (<span :class="tone(measured.b - measured.a)">{{ measured.delta(measured.b - measured.a) }}</span>).</p>
                <table class="mt-1 w-full tabular-nums" data-why-measured>
                  <tbody>
                    <tr v-for="r in measured.rows" :key="r.word" class="border-t border-rule">
                      <td class="py-0.5">Only {{ r.word }} changed</td>
                      <template v-if="r.v !== null"><td class="pl-2 text-right whitespace-nowrap">{{ measured.show(measured.a) }} → {{ measured.show(r.v) }}</td><td class="pl-3 text-right whitespace-nowrap font-bold" :class="tone(r.v - measured.a)">{{ measured.delta(r.v - measured.a) }}</td></template>
                      <td v-else colspan="2" class="text-right text-muted">{{ r.error }}</td>
                    </tr>
                    <tr v-if="measured.left !== null" class="border-t border-rule"><td class="py-0.5">The rest: the changes acting on each other</td><td></td><td class="text-right whitespace-nowrap font-bold" :class="tone(measured.left)">{{ measured.delta(measured.left) }}</td></tr>
                  </tbody>
                </table>
                <p class="explain mt-1 text-xs text-muted">Each row is this solve with that one thing taken from the other solve, solved again on its own. The rows need not add up to the whole change: one change can matter more or less once another is made.{{ kept ? " Walk the hand and the rows follow." : " Move to another decision and it has to be measured again." }}</p>
              </template>
              <template v-else>
                <div class="flex items-start gap-2">
                  <span class="flex-1">How much of the change comes from each can be measured: this spot is solved again {{ measurable.length }} times, each with one thing changed.<template v-if="aside.secs"> About {{ aboutTime(aside.secs * measurable.length) }}.</template></span>
                  <button class="d-btn shrink-0" :disabled="!!activity.solve" :title="activity.solve ? 'Another solve is running. Measure when it has finished.' : ''" data-why-measure-go @click="runMeasure">Measure each one</button>
                </div>
                <p v-if="measureError" class="mt-1 text-xs font-bold text-danger" role="alert">{{ measureError }}</p>
              </template>
            </div>
            <p v-else-if="measureNot && full" class="mt-2 text-xs text-muted" data-why-measure-not>{{ measureNot }}</p>
            <template v-if="why.reasons.length">
              <h3 class="mt-2.5 text-xs font-bold uppercase tracking-wide text-muted">What is different between the two spots</h3>
              <ol class="mt-1 space-y-2">
                <li v-for="r in why.reasons" :key="r.id + r.fact" class="d-step" data-why-reason>
                  <span class="d-num">{{ why.reasons.indexOf(r) + 1 }}</span>
                  <span class="text-[13px] leading-snug">
                    <b>{{ r.fact }}</b>
                    <span class="block text-muted">{{ r.follows }}</span>
                    <span v-if="r.fits" class="d-fit" :class="r.fits === 'fits' ? 'd-fit-yes' : 'd-fit-no'">{{ r.fits === "fits" ? "The change in play goes this way" : "The change in play goes the other way, so something else outweighs this" }}</span>
                  </span>
                </li>
              </ol>
            </template>
            <p v-else-if="!why.quiet" class="mt-2 text-sm text-muted" data-why-none>Nothing measured here differs by much: the ranges, the board, the money behind and the other player's replies are all close. The change is likely a near-tie tipping from one play to the other; check what each solve says the plays are worth.</p>
            <template v-if="why.hands.length">
              <h3 class="mt-2.5 text-xs font-bold uppercase tracking-wide text-muted">Which hands the change comes from</h3>
              <ul class="mt-1 text-[13px] tabular-nums" data-why-hands>
                <li v-for="h in why.hands" :key="h.name" class="flex justify-between gap-2 border-t border-rule py-0.5 first:border-t-0"><span>{{ h.name }} <span class="text-muted">({{ pc(h.share) }} of the range)</span></span><span>{{ h.what }} {{ pc(h.a) }} → <b :class="tone(h.b - h.a)">{{ pc(h.b) }}</b></span></li>
              </ul>
              <p v-if="why.from" class="mt-1 text-[13px]">{{ why.from }}</p>
            </template>
            <p v-if="why.single" v-show="full" class="explain mt-2 text-xs text-muted">With one thing set up differently the cause is certain. How it works its way through the ranges is read from the numbers, line by line, biggest first: that part is a reading, not a proof.</p>
            <p v-else v-show="full" class="explain mt-2 text-xs text-muted">Each line is a measured difference and what usually follows from it, biggest first. A solve balances every hand against every other at once, so these are the forces at work, not a proof that one of them caused the change.</p>
          </template>
        </div>
        <div v-if="!introGone" v-show="full" class="d-panel explain" :class="narrow ? 'flex-1' : ''" data-walk>
          <div class="flex items-start gap-3">
            <h2 class="d-title">How to read this</h2>
            <button class="d-btn ml-auto shrink-0" @click="hideIntro">Got it</button>
          </div>
          <ol class="mt-1.5 space-y-1.5 text-[13px] leading-snug">
            <li class="d-step"><span class="d-num">1</span><span><b>Two solves, one decision.</b> “This solve” is the result you came from. “The other” is what you picked at the top. Both are at the same point in the hand.</span></li>
            <li class="d-step"><span class="d-num">2</span><span><b>Start with the lines at the top, then panel 1.</b> The two bars show how the whole range splits its plays in each solve. The table under them gives the change in points, and what the spot is worth to the player.</span></li>
            <li class="d-step"><span class="d-num">3</span><span><b>Ask why (panel 2).</b> “Why they differ” lists what is measurably different between the two spots and what usually follows from each. If strong hands move, the change is about value. If weak hands move, it is about bluffs. If the middle moves, it is about protection or pot control.</span></li>
            <li class="d-step"><span class="d-num">4</span><span><b>Then the chart (panel 3).</b> Green squares do the chosen play more in the other solve, red ones less. That tells you which hands the change comes from.</span></li>
            <li v-if="canBeside" class="d-step"><span class="d-num">5</span><span><b>Walk the hand.</b> “Show the result beside” keeps the result open next to this page; every step you take there is compared here.</span></li>
          </ol>
          <p class="mt-2 text-xs text-muted">Pro mode hides this box.</p>
        </div>
        <div v-show="full" class="d-panel flex-1">
          <h2 class="d-title">Hands that change most</h2>
          <p class="text-xs text-muted">in {{ GROUPS.find((g) => g.id === measure)!.word.toLowerCase() }}</p>
          <ul class="mt-1.5 space-y-1" data-movers>
            <li v-for="m in movers" :key="m.name">
              <button class="d-mover" :class="sel === m.i ? 'd-mover-on' : ''" @click="sel = m.i">
                <b class="w-9 text-left">{{ m.name }}</b>
                <span class="flex-1 flex flex-col gap-[3px]">
                  <span class="d-track"><span :style="{ width: `${m.a * 100}%`, background: 'rgb(var(--muted))' }"></span></span>
                  <span class="d-track"><span :style="{ width: `${m.b * 100}%`, background: m.b >= m.a ? '#2e9e6a' : '#d0523f' }"></span></span>
                </span>
                <span class="w-[5.5rem] text-right tabular-nums text-xs">{{ pc(m.a) }} → {{ pc(m.b) }}</span>
                <span class="w-[5.75rem] text-right tabular-nums whitespace-nowrap" :class="tone(m.b - m.a)">{{ signed(m.b - m.a) }}</span>
              </button>
            </li>
            <li v-if="!movers.length" class="text-sm text-muted">No hand changes by more than 5 points.</li>
          </ul>
          <p v-if="movers.length" class="mt-2 text-xs text-muted">Grey bar: this solve. Coloured bar: the other.</p>
        </div>
      </section>
    </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { activity, report } from "../../guided/activity";
import { working } from "../../guided/working";
import { SUIT_SYMBOL, asYou, showBoard } from "../../guided/data";
const showCard = (c: string) => (c[0] === "T" ? "10" : c[0]) + (SUIT_SYMBOL[c[1]] ?? c[1]);
import * as api from "../../guided/api";
import { actionColors } from "../../guided/coach";
import { explain, type Why, type WhyPart, type WhyPlay, type WhyReply, type WhySide } from "../../guided/why";
import { PART_WORD, boardsDiffer, setupParts, specOf, withPart } from "../../guided/specs";

const props = defineProps<{
  /** this result's own functions: reads a decision of either of its solves */
  api: NodeApi;
  /** this result's tab, to look up what it was solved from */
  slot?: number;
  /** solves a spot out of sight, for measuring what one change does alone */
  aside?: Aside;
  /** the other results of the same kind that are open */
  others: { id: number; title: string }[];
  /** reads a decision of another open result (left out: the two-player results) */
  otherApi?: (id: number) => NodeApi;
  /** whether this result has a solve with locks, and what it is called */
  lockedName: string;
  /** which of this result's solves is on screen */
  which: "base" | "locked";
  history: number[];
  names: string[];
  fmt: (chips: number) => string;
  narrow?: boolean;
  /** whether the result is shown beside this page, and whether that can be asked for */
  beside?: boolean;
  canBeside?: boolean;
}>();
defineEmits<{ (e: "close"): void; (e: "beside"): void }>();
/** `light`: the strategy is enough, what each hand is worth can be left out (three-player results answer faster) */
type NodeApi = { studyNode: (which: "base" | "locked", history: number[], light?: boolean) => Promise<api.NodeView> };
/** Solves kept out of sight in numbered places: `solve` puts one in place `k` and gives the way to read it. */
export interface Aside { solve: (spec: Record<string, unknown>, k: number) => Promise<NodeApi>; /** how far the solve under way has come, 0 to 1 */ progress: () => Promise<number>; cancel: () => void; drop: (k: number) => void; /** how long this result's own solve took */ secs?: number }
/** a decision of a three-player result, where it holds more than the two-player one */
type Wide = api.NodeView & { invested?: number[]; stacks?: number[]; folded?: boolean[]; other_grids?: { player: number; grid: api.Cell[] }[] };

const GROUPS = [
  { id: "raise", word: "Bets and raises", verb: "bets or raises" },
  { id: "call", word: "Checks and calls", verb: "checks or calls" },
  { id: "fold", word: "Folds", verb: "folds" },
] as const;
type Group = (typeof GROUPS)[number]["id"];
const groupOf = (label: string): Group => (/^Fold/.test(label) ? "fold" : /^(Check|Call)/.test(label) ? "call" : "raise");

const choices = computed(() => [
  ...(props.lockedName ? [{ key: "own", label: props.which === "locked" ? "this result without the locks" : `this result with ${props.lockedName}`, busy: "" }] : []),
  ...props.others.map((o) => ({ key: `tab:${o.id}`, label: `the result “${o.title}”`, busy: working.get(o.id) ?? "" })),
]);
/** Simple shows what changed, why and which hands; Full adds every number. Kept between visits. */
const FULL_KEY = "pontiac.diff.full";
const full = ref((() => { try { return localStorage.getItem(FULL_KEY) === "1"; } catch { return false; } })());
function setFull(on: boolean) { full.value = on; try { localStorage.setItem(FULL_KEY, on ? "1" : "0"); } catch { /* asked again next time */ } }
/** set while a result this page needs is being solved again: which one and what is being done to it */
const waiting = ref("");
/** the decision both solves are at, in words */
const where = ref("");
/** why there is no explanation, or no offer to measure, when there is none */
const whyNot = ref(""); const measureNot = ref("");
const pick = ref("");
const measure = ref<Group>("raise");
const here = ref<api.NodeView | null>(null);
const there = ref<api.NodeView | null>(null);
const approx = ref<string[]>([]);
const busy = ref(false);
const error = ref("");

const pc = (x: number) => `${Math.round(x * 100)}%`;
const signed = (x: number) => `${x >= 0.005 ? "+" : x <= -0.005 ? "−" : ""}${Math.round(Math.abs(x) * 100)} points`.replace(/^0 points$/, "no change");
const tone = (x: number) => (x >= 0.02 ? "d-up" : x <= -0.02 ? "d-down" : "text-muted");
const r1 = (x: number) => Math.round(x * 10) / 10;
const R = "AKQJT98765432";
const label = (i: number) => { const r = Math.floor(i / 13), c = i % 13; return r === c ? R[r] + R[r] : r < c ? R[r] + R[c] + "s" : R[c] + R[r] + "o"; };
const total = (v: api.NodeView, g: Group) => v.actions.reduce((s, a, i) => s + (groupOf(a) === g ? v.action_freqs[i] : 0), 0);
const cellShare = (v: api.NodeView, i: number, g: Group) => { const c = v.grid[i]; return !c || c.weight <= 0 ? null : v.actions.reduce((s, a, k) => s + (groupOf(a) === g ? c.freqs[k] ?? 0 : 0), 0); };
const sizes = (v: api.NodeView) => v.actions.map((a, i) => `${a.replace(/\s*-?\d+(\.\d+)?$/, "")}${v.action_amounts[i] ? " " + props.fmt(v.action_amounts[i]) : ""} ${pc(v.action_freqs[i])}`).join(", ");
const sameUnits = computed(() => !!here.value && !!there.value);
const rangesDiffer = computed(() => {
  // each range as shares of itself; the two differ when more than 8% of one would have to move to make the other
  const a = here.value, b = there.value; if (!a || !b) return false;
  const sa = a.grid.reduce((s, c) => s + Math.max(0, c?.weight ?? 0), 0), sb = b.grid.reduce((s, c) => s + Math.max(0, c?.weight ?? 0), 0);
  if (!(sa > 0) || !(sb > 0)) return false;
  let d = 0;
  for (let i = 0; i < 169; i++) d += Math.abs(Math.max(0, a.grid[i]?.weight ?? 0) / sa - Math.max(0, b.grid[i]?.weight ?? 0) / sb);
  return d / 2 > 0.08;
});
const headline = computed(() => {
  const a = here.value, b = there.value; if (!a || !b) return "";
  // told in betting when betting moved, as the line at the top of the page has it; else in whichever play moved most
  const parts = GROUPS.map((g) => ({ g, d: total(b, g.id) - total(a, g.id) }));
  const top = Math.abs(parts[0].d) >= 0.03 ? parts[0] : [...parts].sort((x, y) => Math.abs(y.d) - Math.abs(x.d))[0];
  if (Math.abs(top.d) < 0.02) return "The whole range plays this decision the same way in both, to within 2 points.";
  return `In the other solve the range ${top.g.verb} ${top.d > 0 ? "more" : "less"}: ${pc(total(b, top.g.id))} against ${pc(total(a, top.g.id))} here.`;
});
/** The page in three lines: what changed, the main reason, the hands it shows in. */
const inShort = computed(() => {
  const a = here.value, b = there.value; if (!a || !b) return { what: "", why: "", hands: "" };
  const who = props.names[a.player]; const you = /^You\b/.test(who);
  const moves = GROUPS.map((g) => ({ g, d: total(b, g.id) - total(a, g.id) })); const top = Math.abs(moves[0].d) >= 0.03 ? moves[0] : [...moves].sort((x, y) => Math.abs(y.d) - Math.abs(x.d))[0];
  const verb = you ? { raise: "bet or raise", call: "check or call", fold: "fold" }[top.g.id] : top.g.verb;
  const what = Math.abs(top.d) < 0.02 ? `${who} ${you ? "play" : "plays"} this decision the same way in both solves, to within 2 points.`
    : `${who} ${verb} ${top.d > 0 ? "more" : "less"} often in ${pickedTitle.value} than here: ${pc(total(b, top.g.id))} against ${pc(total(a, top.g.id))}.`;
  const w = why.value; const h = w?.hands[0];
  return { what, why: !w ? (whyBusy.value ? "being worked out…" : "") : w.single ? w.setup.replace(/\. The (lines below|starting ranges).*$/, ".") : w.reasons[0]?.fact ?? (w.quiet ? "" : "nothing measured differs by much; a near-tie may have tipped from one play to the other."),
    hands: h ? `${h.name} (${pc(h.share)} of the range): ${h.what} ${pc(h.a)} here, ${pc(h.b)} there.` : "" };
});
/** what the chart shows: the change in one play, or one of the two strategies as it is */
const view = ref<"change" | "here" | "there">("change");
/** the square picked in the chart (-1: none) */
const sel = ref(-1);
const hereColors = computed(() => (here.value ? actionColors(here.value.actions) : []));
const thereColors = computed(() => (there.value ? actionColors(there.value.actions) : []));
const actName = (v: api.NodeView, k: number) => `${v.actions[k].replace(/\s*-?\d+(\.\d+)?$/, "")}${v.action_amounts[k] ? " " + props.fmt(v.action_amounts[k]) : ""}`;
const pickedTitle = computed(() => choices.value.find((c) => c.key === pick.value)?.label ?? "");
const sides = computed(() => (here.value && there.value ? [
  { id: "here", name: "This solve", title: props.which === "locked" && props.lockedName ? `with ${props.lockedName}` : "", v: here.value, colors: hereColors.value },
  { id: "there", name: "The other", title: pickedTitle.value, v: there.value, colors: thereColors.value },
] : []));
/** a square coloured by how the hand plays: one band a play, as wide as the play is often made */
function strategyCell(v: api.NodeView, colors: string[], i: number) {
  const c = v.grid[i];
  if (!c || c.weight <= 0) return { bg: "rgb(var(--rule))", fg: "rgb(var(--muted))", tip: `${label(i)}: not in the range here` };
  let at = 0; const stops: string[] = [];
  c.freqs.forEach((f, k) => { const to = at + f * 100; if (f > 0.001) stops.push(`${colors[k]} ${at.toFixed(1)}% ${to.toFixed(1)}%`); at = to; });
  return { bg: `linear-gradient(90deg, ${stops.join(", ")})`, fg: "#111", tip: `${label(i)}: ` + v.actions.map((_a, k) => `${actName(v, k)} ${pc(c.freqs[k] ?? 0)}`).join(", ") };
}
const one = computed(() => {
  const a = here.value, b = there.value, i = sel.value; if (!a || !b || i < 0) return null;
  const share = (v: api.NodeView) => Object.fromEntries(GROUPS.map((g) => [g.id, cellShare(v, i, g.id)])) as Record<Group, number | null>;
  const ev = (v: api.NodeView) => { const c = v.grid[i]; return !c || c.weight <= 0 ? null : c.ev; };
  return { name: label(i), a: share(a), b: share(b), evA: ev(a), evB: ev(b) };
});
const INTRO_KEY = "pontiac-diff-intro";
const introGone = ref((() => { try { return localStorage.getItem(INTRO_KEY) === "1"; } catch { return false; } })());
function hideIntro() { introGone.value = true; try { localStorage.setItem(INTRO_KEY, "1"); } catch { /* shown again next time */ } }

const MORE = "147,166,127", LESS = "176,74,50";
const cells = computed(() => Array.from({ length: 169 }, (_x, i) => {
  if (view.value === "here" && here.value) return strategyCell(here.value, hereColors.value, i);
  if (view.value === "there" && there.value) return strategyCell(there.value, thereColors.value, i);
  const a = here.value ? cellShare(here.value, i, measure.value) : null, b = there.value ? cellShare(there.value, i, measure.value) : null;
  if (a === null && b === null) return { bg: "rgb(var(--rule))", fg: "rgb(var(--muted))", tip: `${label(i)}: in neither range here` };
  const d = (b ?? 0) - (a ?? 0); const k = Math.min(1, Math.abs(d));
  // the app's own tones: the sage of a check for "more", the rust of a big bet for "less", stronger with the change
  const bg = Math.abs(d) < 0.02 ? "rgb(var(--paper))" : d > 0 ? `rgba(${MORE},${0.22 + 0.78 * k})` : `rgba(${LESS},${0.22 + 0.78 * k})`;
  return { bg, fg: Math.abs(d) < 0.02 || k <= 0.45 ? "rgb(var(--ink))" : d > 0 ? "#1e1d1b" : "#f0eee6", tip: `${label(i)}: ${a === null ? "not in range" : pc(a)} here, ${b === null ? "not in range" : pc(b)} there` };
}));
const movers = computed(() => {
  const a = here.value, b = there.value; if (!a || !b) return [];
  const out: { name: string; i: number; a: number; b: number }[] = [];
  for (let i = 0; i < 169; i++) { const x = cellShare(a, i, measure.value), y = cellShare(b, i, measure.value); if (x !== null && y !== null && Math.abs(y - x) >= 0.05) out.push({ name: label(i), i, a: x, b: y }); }
  return out.sort((p, q) => Math.abs(q.b - q.a) - Math.abs(p.b - p.a)).slice(0, 10);
});

/** The same line in another tree: cards by the card, plays by their kind and then by the nearest size against the pot. */
const STREET = ["flop", "turn", "river"]; const streetOf = (cards: number) => STREET[Math.min(2, Math.max(0, cards - 3))];
const boardWords = (b: string[]) => showBoard(b).map(showCard).join(" ");
const shortName = (i: number) => (props.names[i] ?? "A player");
/** The line of play to the decision on screen, in words: the street it began on, each play, each card. */
async function describeLine(at: api.NodeView): Promise<string> {
  const said: string[] = []; const root = await props.api.studyNode(props.which, [], true);
  for (let k = 0; k < props.history.length; k++) {
    const m = await props.api.studyNode(props.which, props.history.slice(0, k), true); const step = props.history[k];
    if (m.kind === "chance") { const c = m.cards.find((x) => x[1] === step)?.[0] ?? ""; said.push(`${streetOf(m.board.length + 1)} ${/^[2-9TJQKA][shdc]$/.test(c) ? showCard(c) : c || "card"}`); }
    else if (m.kind === "player") { const w = m.actions[step] ?? ""; const g = groupOf(w); said.push(`${shortName(m.player)} ${/^Check/.test(w) ? "checks" : /^Call/.test(w) ? "calls" : g === "fold" ? "folds" : /^All-in/.test(w) ? "goes all-in" : /^Raise/.test(w) ? `raises to ${props.fmt(m.action_amounts[step])}` : `bets ${props.fmt(m.action_amounts[step])}`}`); }
  }
  const start = `${streetOf(root.board.length)[0].toUpperCase() + streetOf(root.board.length).slice(1)} ${boardWords(root.board)}`;
  return asYou(`${start} · ${said.length ? said.join(", ") + " · " : ""}${shortName(at.player)} to act${at.board.length > root.board.length ? ` on the ${streetOf(at.board.length)}` : ""}`);
}
/** The same line in the other solve. The two may start on different streets: a solve that starts later is joined at
 *  its first decision, when this line's board is that solve's board there. */
async function sameLine(theirs: NodeApi, which: "base" | "locked", at: api.NodeView): Promise<{ history: number[]; notes: string[] }> {
  const out: number[] = []; const notes: string[] = [];
  const myRoot = await props.api.studyNode(props.which, [], true), otherRoot = await theirs.studyNode(which, [], true);
  const mineN = myRoot.board.length, otherN = otherRoot.board.length; let from = 0;
  if (otherN < mineN) throw new Error(`The other solve starts on the ${streetOf(otherN)} and this one on the ${streetOf(mineN)}. In the other solve this decision comes after play on the ${streetOf(otherN)}, and this result does not say which play. Open Difference from the other tab instead: walk that result to this ${streetOf(mineN)} (${boardWords(myRoot.board)}) and press Difference there.`);
  if (otherN > mineN) {
    let boardAt: string[] | null = null;
    for (let k = 1; k <= props.history.length && !boardAt; k++) { const m = await props.api.studyNode(props.which, props.history.slice(0, k), true); if (m.board.length === otherN) { boardAt = m.board; from = k; } }
    if (!boardAt) throw new Error(`The other solve starts on the ${streetOf(otherN)} (${boardWords(otherRoot.board)}). The decision on screen is on the ${streetOf(at.board.length)}, which that solve does not hold. Walk this result on to the ${streetOf(otherN)} and the comparison appears.`);
    if ([...boardAt].sort().join() !== [...otherRoot.board].sort().join()) throw new Error(`The other solve starts on the ${streetOf(otherN)} with ${boardWords(otherRoot.board)}, and this line has ${boardWords(boardAt)} there. Those are different boards, so there is no same decision in the two. Deal the other solve's ${streetOf(otherN)} card in this result to compare them.`);
    notes.push(`the other solve starts on the ${streetOf(otherN)}, so the play before it is this result's alone`);
  }
  for (let k = from; k < props.history.length; k++) {
    const mine = await props.api.studyNode(props.which, props.history.slice(0, k));
    const other = await theirs.studyNode(which, out);
    const step = props.history[k];
    if (mine.kind !== other.kind) throw new Error(other.kind === "terminal" || other.kind === "chance" ? "In the other solve the betting has already ended at this point (a player is all-in or the street is over), so the decision on screen does not exist in it." : "The other solve's line ends before this decision: one of them has no more play where the other goes on.");
    if (mine.kind === "chance") {
      if (!other.cards.some((c) => c[1] === step)) throw new Error(`The other solve cannot deal the ${mine.cards.find((c) => c[1] === step)?.[0] ?? "same"} here (it is in its starting board or was left out).`);
      out.push(step); continue;
    }
    const word = mine.actions[step]; const g = groupOf(word);
    const frac = mine.pot > 0 ? mine.action_amounts[step] / mine.pot : 0;
    const same = other.actions.map((a, i) => ({ a, i })).filter((x) => groupOf(x.a) === g && (g !== "call" || /^Check/.test(x.a) === /^Check/.test(word)));
    if (!same.length) throw new Error(asYou(`In the other solve ${shortName(mine.player)} has no ${g === "raise" ? (/^Raise/.test(word) ? "raise" : "bet") : word.toLowerCase()} at this point of the line (${other.actions.map((x) => x.replace(/\s*-?\d+(\.\d+)?$/, "").toLowerCase()).join(", ")} are its plays there), so the decision on screen does not exist in it. Go back one step in this result to a point both have.`));
    const best = same.sort((p, q) => Math.abs((other.pot > 0 ? other.action_amounts[p.i] / other.pot : 0) - frac) - Math.abs((other.pot > 0 ? other.action_amounts[q.i] / other.pot : 0) - frac))[0];
    const ofrac = other.pot > 0 ? other.action_amounts[best.i] / other.pot : 0;
    if (g === "raise" && Math.abs(ofrac - frac) > 0.03) notes.push(`${props.names[mine.player]}'s ${word.replace(/\s*-?\d+(\.\d+)?$/, "").toLowerCase()} is ${Math.round(frac * 100)}% of the pot here and ${Math.round(ofrac * 100)}% there`);
    out.push(best.i);
  }
  return { history: out, notes };
}

// "Why they differ": each decision as the measures the explanation needs. The reply to a play is read from the next
// decision of that solve, so a few more decisions are loaded after the two on screen.
const why = ref<Why | null>(null); const whyBusy = ref(false);
async function sideOf(v0: api.NodeView, src: NodeApi, which: "base" | "locked", history: number[]): Promise<WhySide> {
  const v = v0 as Wide; const many = props.names.length > 2; const short = (i: number) => (props.names[i] ?? "the next player").replace(/^You \((.+)\)$/, "$1");
  const plays: WhyPlay[] = [];
  for (let i = 0; i < v.actions.length; i++) {
    const kind = groupOf(v.actions[i]); const p: WhyPlay = { label: v.actions[i], kind: kind === "raise" ? "aggressive" : kind === "call" ? "passive" : "fold", allIn: /^All-in/.test(v.actions[i]), size: kind === "raise" && v.pot > 0 ? v.action_amounts[i] / v.pot : 0, freq: v.action_freqs[i] };
    if (kind !== "fold") {
      // each other player's reply in turn: to a bet, given that the ones before folded; to a check, given that they checked
      const replies: WhyReply[] = []; let line = [...history, i]; let all = 1; const checked = /^Check/.test(v.actions[i]);
      for (let k = 0; k < props.names.length - 1; k++) {
        const next = await src.studyNode(which, line, true).catch(() => null);
        if (!next || next.kind !== "player" || next.player === v.player) break;
        const r: WhyReply = { player: next.player, fold: total(next, "fold"), passive: total(next, "call"), aggressive: total(next, "raise") };
        if (replies.length) r.after = replies.map((x) => `a ${checked ? "check" : "fold"} from ${short(x.player)}`).join(" and ");
        replies.push(r); all *= r.fold;
        const on = next.actions.findIndex((a) => (checked ? /^Check/.test(a) : /^Fold/.test(a))); if (on < 0 || !many) break;
        line = [...line, on];
      }
      if (replies.length) { p.reply = replies[0]; if (many) { p.replies = replies; if (kind === "raise" && replies.length === props.names.length - 1 - (v.folded?.filter(Boolean).length ?? 0)) p.takes = all; } }
    }
    plays.push(p);
  }
  const put = v.invested ?? v.bets ?? [0, 0]; const top = Math.max(...put.filter((_x, i) => !v.folded?.[i]));
  const behind = v.stacks ? v.stacks[v.player] : Math.max(0, (v.stack ?? 0) - put[v.player]);
  const others = v.other_grids ? v.other_grids.map((g) => ({ player: g.player, cells: g.grid })) : v.other_grid ? [{ player: 1 - v.player, cells: v.other_grid }] : [];
  // a two-player decision's pot counts matched chips only: with a bet to call, the rest of that bet is added, so that
  // the price of the call is worked out on what is really in the middle
  const owed = Math.max(0, top - put[v.player]);
  return { pot: v.invested ? v.pot : v.pot + owed, board: v.board, player: v.player, names: props.names, behind, toCall: owed, plays, own: { player: v.player, combos: v.combos }, others, equity: v.equity, ev: v.ev };
}
/** What was set up differently: from what the two tabs were solved from, else read from the start of the two results. */
async function partsOf(theirs: NodeApi, which: "base" | "locked", otherSlot: number, sameBoard: boolean): Promise<{ parts: WhyPart[]; from: "setup" | "read" }> {
  const lock: WhyPart[] = props.which === "locked" && props.lockedName ? [{ id: "lock", word: PART_WORD.lock }] : [];
  const mine = specOf(props.slot ?? -1), other = specOf(otherSlot);
  // the same board at this decision from two different starting boards: one solve starts on an earlier street
  const start: WhyPart[] = mine && other && boardsDiffer(mine, other) && sameBoard ? [{ id: "start", word: PART_WORD.start }] : [];
  if (mine && other) return { parts: [...start, ...setupParts(mine, other), ...lock], from: "setup" };
  const a = (await props.api.studyNode("base", [], true)) as Wide, b = (await theirs.studyNode(which, [], true)) as Wide; const parts: WhyPart[] = [];
  const far = (x: number, y: number) => Math.abs(x - y) > 0.01 * Math.max(1, Math.abs(x), Math.abs(y));
  const stacks = (v: Wide) => v.stacks ?? [v.stack ?? 0];
  if (far(a.pot, b.pot) || stacks(a).some((x, i) => far(x, stacks(b)[i] ?? 0))) parts.push({ id: "money", word: PART_WORD.money });
  const share = (g: api.Cell[]) => { const t = g.reduce((s, c) => s + Math.max(0, c?.weight ?? 0), 0); return g.map((c) => (t > 0 ? Math.max(0, c?.weight ?? 0) / t : 0)); };
  const gap = (x?: api.Cell[], y?: api.Cell[]) => { if (!x || !y) return 0; const p = share(x), q = share(y); return p.reduce((s, w, i) => s + Math.abs(w - (q[i] ?? 0)), 0) / 2; };
  const ranges = (v: Wide) => [{ player: v.player, grid: v.grid }, ...(v.other_grids ?? (v.other_grid ? [{ player: 1 - v.player, grid: v.other_grid }] : []))];
  // a board card takes hands out of a range, so the same starting range reads a little differently on another board
  const loose = a.board.join() === b.board.join() ? 0.01 : 0.06;
  if (a.kind === "player" && b.kind === "player" && ranges(a).some((r) => gap(r.grid, ranges(b).find((x) => x.player === r.player)?.grid) > loose)) parts.push({ id: "ranges", word: PART_WORD.ranges });
  const offer = (v: api.NodeView) => v.actions.map((x, i) => `${groupOf(x)}${v.pot > 0 ? Math.round((v.action_amounts[i] / v.pot) * 20) : 0}`).join();
  if ((a.kind === "player" && b.kind === "player" && offer(a) !== offer(b)) || approx.value.length) parts.push({ id: "sizes", word: PART_WORD.sizes });
  return { parts: [...parts, ...lock], from: "read" };
}
// ---- measuring what each difference in the setup does alone
/** the parts of the setup that differ and can each be put into this result's setup on its own */
const measurable = ref<WhyPart[]>([]);
const measuring = ref<{ k: number; n: number; word: string; pct: number } | null>(null);
interface Measured { word: string; a: number; b: number; rows: { word: string; v: number | null; error: string }[]; left: number | null; show: (x: number) => string; delta: (x: number) => string }
const measured = ref<Measured | null>(null); const measureError = ref("");
/** the solves with one thing changed, by the part changed; kept while the two results stay the same and are small */
let hybrids = new Map<string, { api: NodeApi; k: number }>(); let hybridsFor = ""; let hybridFail = new Map<string, string>();
const kept = ref(false); let stopAsked = false;
const aboutTime = (secs: number) => (secs < 50 ? `${Math.max(5, Math.round(secs / 5) * 5)} seconds` : secs < 5400 ? `${Math.max(1, Math.round(secs / 60))} minute${Math.round(secs / 60) > 1 ? "s" : ""}` : `${(secs / 3600).toFixed(1)} hours`);
function dropHybrids() { hybrids.forEach((h) => props.aside?.drop(h.k)); hybrids = new Map(); hybridFail = new Map(); hybridsFor = ""; kept.value = false; }
const usual = (v: api.NodeView) => { let f = 0, t = 0; v.actions.forEach((a, i) => { if (groupOf(a) === "raise" && v.pot > 0) { f += v.action_freqs[i]; t += (v.action_freqs[i] * v.action_amounts[i]) / v.pot; } }); return f >= 0.03 ? t / f : null; };
/** Reads the decision on screen in each solve made for measuring, and sets the rows. */
async function readMeasure(mine: number) {
  const a = here.value, b = there.value; if (!a || !b || !hybrids.size) { measured.value = null; return; }
  // the play the change is told in: betting when it moved (as the sentence at the top has it), else whichever moved most
  const moves = GROUPS.map((g) => ({ g, d: total(b, g.id) - total(a, g.id) })); const top = Math.abs(moves[0].d) >= 0.03 ? moves[0] : [...moves].sort((x, y) => Math.abs(y.d) - Math.abs(x.d))[0];
  const ua = usual(a), ub = usual(b); const bySize = Math.abs(top.d) < 0.03 && ua !== null && ub !== null && Math.abs(ub - ua) >= 0.06;
  const of = (v: api.NodeView) => (bySize ? usual(v) : total(v, top.g.id));
  const rows: Measured["rows"] = [];
  for (const part of measurable.value) {
    const h = hybrids.get(part.id); if (!h) { rows.push({ word: part.word, v: null, error: hybridFail.get(part.id) ?? "not solved" }); continue; }
    try {
      const ln = await sameLine(h.api, "base", a); const v = await h.api.studyNode("base", ln.history, true);
      if (v.kind !== "player" || v.player !== a.player) throw new Error("this line does not lead to the same decision there");
      const x = of(v); if (x === null) throw new Error("no bet is made there"); rows.push({ word: part.word, v: x, error: "" });
    } catch (e) { rows.push({ word: part.word, v: null, error: String((e as Error).message ?? e).replace(/^Error: /, "").replace(/^The other solve/, "That solve") }); }
  }
  if (mine !== run) return;
  const va = of(a) ?? 0, vb = of(b) ?? 0; const all = rows.every((r) => r.v !== null);
  const left = all ? vb - va - rows.reduce((s, r) => s + (r.v! - va), 0) : null;
  const pts = (x: number) => `${x >= 0.005 ? "+" : x <= -0.005 ? "−" : ""}${Math.round(Math.abs(x) * 100)} point${Math.round(Math.abs(x) * 100) === 1 ? "" : "s"}`;
  measured.value = { word: bySize ? "The usual bet, as a share of the pot" : top.g.word, a: va, b: vb, rows, left: left !== null && Math.abs(left) >= 0.005 ? left : null, show: pc, delta: pts };
}
async function runMeasure() {
  const as = props.aside, mineSpec = specOf(props.slot ?? -1), otherSpec = specOf(Number(pick.value.slice(4)));
  if (!as || !mineSpec || !otherSpec || measuring.value) return;
  const at = run; const key = pick.value + JSON.stringify([mineSpec, otherSpec]);
  if (hybridsFor !== key) { dropHybrids(); hybridsFor = key; }
  measureError.value = ""; stopAsked = false; const n = measurable.value.length;
  const timer = window.setInterval(async () => { try { const p = await as.progress(); if (measuring.value) { measuring.value.pct = p; report("measure", { label: "Measuring", pct: Math.round((100 * (measuring.value.k - 1 + p)) / n), clock: "", detail: `Solving the spot with only ${measuring.value.word} changed.` }); } } catch { /* the next reading will do */ } }, 400);
  try {
    for (let k = 0; k < n && !stopAsked; k++) {
      const part = measurable.value[k]; if (hybrids.has(part.id)) continue;
      measuring.value = { k: k + 1, n, word: part.word, pct: 0 };
      // the normal solve is what is compared: habits and locks are left out
      try { hybrids.set(part.id, { api: await as.solve({ ...withPart(mineSpec, otherSpec, part.id), leaks: [], low_memory: false }, k), k }); hybridFail.delete(part.id); }
      catch (e) { as.drop(k); if (!stopAsked) hybridFail.set(part.id, "could not be solved on its own: " + String((e as Error).message ?? e).replace(/^Error: /, "").replace(/^"|"$/g, "")); }
    }
  } finally { window.clearInterval(timer); measuring.value = null; report("measure", null); }
  if (stopAsked) { dropHybrids(); measured.value = null; measureError.value = "Stopped. Nothing was measured."; return; }
  if (at === run) await readMeasure(at);
  // a solve from the flop is large: it is read once and let go; turn and river solves stay, so walking the hand keeps its rows
  kept.value = String(mineSpec.board ?? "").replace(/[^A-Za-z0-9]/g, "").length >= 8 && hybrids.size > 0;
  if (!kept.value) { const rows = measured.value; dropHybrids(); measured.value = rows; }
}
function stopMeasure() { stopAsked = true; props.aside?.cancel(); }
onBeforeUnmount(() => { if (measuring.value) stopMeasure(); dropHybrids(); });

let run = 0;
async function load() {
  const mine = ++run;
  error.value = ""; approx.value = []; why.value = null; whyBusy.value = false; measurable.value = []; measured.value = null; waiting.value = ""; whyNot.value = ""; measureNot.value = "";
  if (!pick.value) { here.value = null; there.value = null; return; }
  const own = pick.value === "own";
  // a result in the middle of a solve cannot be read: wait for it, and say so
  const mineBusy = working.get(props.slot ?? -1), otherBusy = own ? undefined : working.get(Number(pick.value.slice(4)));
  if (mineBusy || otherBusy) { here.value = null; there.value = null; busy.value = false; waiting.value = mineBusy ? `This result is ${mineBusy} right now, so its numbers cannot be read yet.` : `${pickedTitle.value[0].toUpperCase() + pickedTitle.value.slice(1)} is ${otherBusy} right now, so its numbers cannot be read yet.`; return; }
  busy.value = true;
  try {
    const theirs: NodeApi = own ? props.api : (props.otherApi ?? api.apiFor)(Number(pick.value.slice(4)));
    const which: "base" | "locked" = own ? (props.which === "locked" ? "base" : "locked") : "base";
    const a = await props.api.studyNode(props.which, props.history);
    if (a.kind !== "player") throw new Error("Go to a decision first: there is nothing to compare at a card or at the end of a hand.");
    const line = own ? { history: [...props.history], notes: [] as string[] } : await sameLine(theirs, which, a);
    const told = await describeLine(a).catch(() => "");
    const b = await theirs.studyNode(which, line.history);
    if (mine !== run) return;
    if (b.kind !== "player" || b.player !== a.player) throw new Error("In the other solve this line does not lead to the same player's decision.");
    here.value = a; there.value = b; approx.value = line.notes; where.value = told;
    if (a.board.length >= 3) {
      whyBusy.value = true; busy.value = false;
      try {
        const sa = await sideOf(a, props.api, props.which, props.history), sb = await sideOf(b, theirs, which, line.history);
        const setup = own ? null : await partsOf(theirs, which, Number(pick.value.slice(4)), a.board.join() === b.board.join()).catch(() => null);
        if (mine === run) why.value = explain(sa, sb, { lockedName: own ? props.lockedName : "", parts: setup?.parts, partsFrom: setup?.from });
        // each difference can be measured alone when both results were solved here, and neither side is a locked solve
        const ms = specOf(props.slot ?? -1), os = own ? null : specOf(Number(pick.value.slice(4)));
        if (mine === run && ms && os && setup?.from === "setup" && !setup.parts.some((x) => x.id === "lock" || x.id === "start")) {
          measurable.value = [...(boardsDiffer(ms, os) ? [{ id: "board", word: PART_WORD.board }] : []), ...setup.parts];
          if (hybridsFor === pick.value + JSON.stringify([ms, os]) && hybrids.size) await readMeasure(mine); else if (hybrids.size && !measuring.value) dropHybrids();
        }
        // several differences but no offer to measure each: say what stands in the way
        const n = (why.value && !why.value.single && setup ? setup.parts.length + (a.board.join() !== b.board.join() && !setup.parts.some((x) => x.id === "board") ? 1 : 0) : 0);
        if (mine === run && n > 1 && measurable.value.length < 2) measureNot.value = setup?.parts.some((x) => x.id === "start") ? "What each difference does alone cannot be measured between two solves that start on different streets." : setup?.parts.some((x) => x.id === "lock") ? "What each difference does alone cannot be measured against a solve with locks. Compare with this result's solve without the locks to measure." : !ms || !os ? `What each difference does alone cannot be measured here: ${!ms ? "this result" : "the other result"} was opened from a file or an earlier session, so what it was solved from is not known. Solve it again in this session to measure.` : !props.aside ? "" : "";
      } catch (e) { if (mine === run) whyNot.value = `The explanation could not be worked out at this decision (${String((e as Error).message ?? e).replace(/^Error: /, "").slice(0, 140)}). The comparison beside it still stands.`; }
      if (mine === run) whyBusy.value = false;
    }
  } catch (e) {
    if (mine === run) {
      here.value = null; there.value = null; const msg = String((e as Error).message ?? e).replace(/^Error: /, "").replace(/^"|"$/g, "");
      // a result whose solve started in the meantime: wait for it instead of showing its half-made state as a fault
      const nowBusy = working.get(props.slot ?? -1) || (own ? "" : working.get(Number(pick.value.slice(4))));
      if (nowBusy) waiting.value = `A result this page needs is ${nowBusy} right now, so its numbers cannot be read yet.`;
      else error.value = /[.!?]$/.test(msg) && / /.test(msg) ? msg : `The other result could not be read (${msg || "no reason was given"}). If it was closed or solved again, pick it again at the top or go back to the result and open Difference once more.`;
    }
  }
  if (mine === run) busy.value = false;
}
watch(pick, load);
// when the solve this page was waiting for has finished, carry on
watch(() => [working.get(props.slot ?? -1) ?? "", pick.value.startsWith("tab:") ? working.get(Number(pick.value.slice(4))) ?? "" : ""].join("|"), (now, was) => { if (now !== was) void load(); });
// with the result beside this page, every step taken there is compared here
watch(() => [props.history.join("."), props.which], load);
watch(choices, (c) => { if (!c.some((x) => x.key === pick.value)) pick.value = c[0]?.key ?? ""; });
onMounted(() => { pick.value = choices.value[0]?.key ?? ""; });
</script>
<style scoped>
.d-input { @apply rounded-md border border-rule bg-surface px-1.5 py-0.5 text-sm font-bold; }
.d-btn { @apply px-3 py-1 rounded-md border border-rule bg-surface text-sm font-bold hover:border-felt; }
.d-panel { @apply rounded-xl border border-rule bg-surface p-3; }
.d-ord { @apply inline-flex items-center justify-center w-6 h-6 mr-2 align-[2px] bg-ink text-paper text-sm font-bold; font-family: inherit; }
.d-tag { @apply inline-block w-2.5 h-2.5 mr-1 align-baseline; }
.d-tag-a { background: rgb(var(--ink)); }
.d-tag-b { background: rgb(var(--gold)); }
.d-title { @apply font-display font-extrabold text-lg leading-tight; }
.seg { @apply inline-flex rounded-lg border border-ink overflow-hidden; }
.seg button { @apply px-2.5 py-1 text-sm font-bold bg-surface; }
.seg .seg-on { @apply bg-felt text-onfelt; }
.d-cell { @apply aspect-square flex items-center justify-center leading-none rounded-[3px] font-bold; font-size: clamp(9px, 0.85vw, 13px); }
.d-cell:hover { outline: 2px solid rgb(var(--ink) / 0.6); outline-offset: -2px; }
.d-cell-on { outline: 3px solid rgb(var(--mine)); outline-offset: -3px; }
.d-swatch { @apply inline-block w-3 h-3 rounded-sm; }
.d-seg { @apply h-full flex items-center justify-center overflow-hidden whitespace-nowrap text-xs font-bold; color: #111; }
.d-up { color: #5d7748; font-weight: 700; }
.d-down { color: #a8432c; font-weight: 700; }
:global(.dark) .d-up { color: #a9bd92; }
:global(.dark) .d-down { color: #e09272; }
.d-sw-more { background: rgb(147 166 127); }
.d-sw-less { background: rgb(176 74 50); }
.d-num { @apply inline-flex items-center justify-center shrink-0 w-5 h-5 rounded-full bg-felt text-onfelt text-xs font-bold; }
.d-step { @apply flex gap-2; }
.d-fit { @apply block mt-0.5 text-xs font-bold; }
.d-fit-yes { color: #5d7748; }
.d-fit-no { color: #a8432c; }
:global(.dark) .d-fit-yes { color: #a9bd92; }
:global(.dark) .d-fit-no { color: #e09272; }
.d-way { @apply flex gap-2.5 rounded-lg border border-rule p-3 text-sm; }
.d-way p { @apply mt-1 text-muted; }
.d-mover { @apply w-full flex items-center gap-2 rounded-md px-1.5 py-1 text-sm hover:bg-paper; }
.d-mover-on { @apply bg-paper; outline: 1px solid rgb(var(--mine)); }
.d-track { @apply block h-1.5 rounded bg-rule overflow-hidden; }
.d-track > span { @apply block h-full; }
.grid-cols-13 { grid-template-columns: repeat(13, minmax(0, 1fr)); }
</style>
