<template>
  <!-- The trainer: hands dealt through the solve on screen, one decision at a time, each one priced. -->
  <div class="practice flex-1 min-h-0 flex flex-col gap-2" data-practice>
    <div class="shrink-0 flex flex-wrap items-center gap-x-4 gap-y-1 rounded-lg border border-rule bg-surface px-3 py-1.5 text-sm" @change="letGo">
      <b>Practice</b>
      <span class="seg" role="group" aria-label="Which drill" title="Hands: play hands through the solve, each decision priced. Kinds of hand: what a whole kind of hand does at a decision. Bluffs: which weak hands the solve bets. Their range: after the plays of a hand, paint what the other player still holds. Prices: what a call has to win, and how much of a range has to continue, at bets this solve makes.">
        <button :class="drill === 'hands' ? 'seg-on' : ''" data-drill="hands" @click="drill = 'hands'">Hands</button>
        <button :class="drill === 'kind' ? 'seg-on' : ''" data-drill="kind" @click="drill = 'kind'">Kinds of hand</button>
        <button :class="drill === 'bluff' ? 'seg-on' : ''" data-drill="bluff" @click="drill = 'bluff'">Pick the bluffs</button>
        <button :class="drill === 'price' ? 'seg-on' : ''" data-drill="price" @click="drill = 'price'">Prices</button>
        <button :class="drill === 'range' ? 'seg-on' : ''" data-drill="range" @click="drill = 'range'">Their range</button>
      </span>
      <label class="flex items-center gap-1">Play as
        <select v-model.number="hero" class="p-input" aria-label="Which player to play" :disabled="midHand && drill === 'hands'">
          <option v-for="(n, i) in names" :key="i" :value="i">{{ n }}</option>
        </select>
      </label>
      <button v-if="narrow" class="p-btn" :aria-expanded="moreOpen" data-more @click="moreOpen = !moreOpen">{{ moreOpen ? "Hide settings" : "Settings" }}</button>
      <!-- the settings for hands sit on a line of their own under the drills, so the bar is two tidy lines at any width -->
      <div v-show="(!narrow || moreOpen) && drill === 'hands'" :class="narrow ? 'contents' : 'order-last basis-full flex flex-wrap items-center gap-x-4 gap-y-1'" data-hand-settings>
      <label v-if="(packSize ?? 0) > 1" class="flex items-center gap-1" title="Each new hand is dealt on another of the small library files, picked at random. A turn is solved when it is dealt. The result behind Practice changes to the spot being played.">Spots
        <select v-model="rotate" class="p-input" aria-label="Which spots to practice" :disabled="midHand">
          <option :value="false">this spot only</option>
          <option :value="true">all {{ packSize }} small library files, in turn</option>
        </select>
      </label>
      <label v-if="lockedName" class="flex items-center gap-1">Against
        <select v-model="foe" class="p-input max-w-[16rem]" aria-label="How the other player plays" :disabled="midHand">
          <option value="locked">{{ lockedName }}</option>
          <option value="base">balanced play</option>
        </select>
      </label>
      <!-- no locked solve here yet: an opponent type solves the spot again against that player's habits, in a new tab -->
      <label v-else-if="opponents?.length && drill === 'hands'" class="flex items-center gap-1" title="Balanced play: the other player plays as the solve does. An opponent type solves this spot again with that player's habits fixed, in a new tab, and opens Practice there: the other player then plays with those habits, and each play is graded against the best counter to them.">Against
        <select v-model="againstPick" class="p-input max-w-[11rem]" aria-label="Which kind of opponent to practise against" :disabled="midHand || !!againstBusy" data-against @change="askAgainst">
          <option value="">balanced play</option>
          <option v-for="o in opponents" :key="o.id" :value="o.id" :title="o.help">{{ o.label.toLowerCase().replace(/^(a|e|i|o|u)/, "an $1").replace(/^(?!an )/, "a ") }}</option>
        </select>
        <span v-if="againstBusy" class="text-xs text-muted" role="status" data-against-busy>{{ againstBusy }}</span>
        <span v-else-if="againstError" class="text-xs font-bold text-danger" role="alert" data-against-error>{{ againstError }}</span>
      </label>
      <label v-if="canStartHere" class="flex items-center gap-1">Start at
        <select v-model="fromHere" class="p-input" aria-label="Where each hand starts" :disabled="midHand">
          <option :value="false">the start of the spot</option>
          <option :value="true">the decision that was on screen</option>
        </select>
      </label>
      <label class="flex items-center gap-1" title="Leave empty to be dealt hands as often as the solve holds them. Type a hand to be dealt it every time, against a new hand for the other player and new cards.">My hand
        <input v-model.trim="fixedIn" class="p-input !font-normal w-20" placeholder="any" maxlength="4" aria-label="Always deal me this hand, like AhKd; empty for any hand" :disabled="midHand" @keyup.enter="setFixed" @blur="setFixed" />
        <button v-if="hand && hand.length === 4 && fixed !== hand" class="underline text-xs" :disabled="midHand" data-usehand @click="fixedIn = hand; setFixed()">use {{ hand }}</button>
        <button v-else-if="fixed" class="underline text-xs" :disabled="midHand" @click="fixedIn = ''; setFixed()">any hand</button>
      </label>
      <label class="flex items-center gap-1" title="Close decisions: only hands whose first decision has two plays within 3% of the pot of each other, the ones worth practising. Missed hands: a hand that cost something comes back every third hand, the costliest first, until it is played without a costly play. They are kept for the spot, so they come back the next time Practice is opened on it too.">Deal
        <select v-model="dealKind" class="p-input" aria-label="Which hands to deal" :disabled="midHand">
          <option value="all">every hand</option>
          <option value="close">close decisions only</option>
          <option v-if="store.practiceFocus" value="focus">only: {{ focusName(store.practiceFocus) }}</option>
        </select>
      </label>
      <label class="flex items-center gap-1" title="Shows a number from 1 to 100 at each decision, for choosing between plays the way a mixed strategy asks: say, bet when it is 30 or under."><input v-model="roll" type="checkbox" class="accent-felt" /> Roll</label>
      <label class="flex items-center gap-1">Stop
        <select v-model="stopOn" class="p-input" aria-label="When to stop and show the answer">
          <option value="wrong">when a play costs</option>
          <option value="always">every decision</option>
          <option value="end">end of the hand</option>
        </select>
      </label>
      <label class="flex items-center gap-1">Clock
        <select v-model.number="clock" class="p-input" aria-label="Seconds for each decision">
          <option :value="0">off</option>
          <option :value="10">10 s</option>
          <option :value="20">20 s</option>
          <option :value="30">30 s</option>
        </select>
      </label>
      </div>
      <span class="text-xs text-muted whitespace-nowrap" :title="`The solve behind every grade is accurate to within ${accNow.toFixed(2)}% of the starting pot, which is ${cost(noise)}. A play that gives up less than that is never called a mistake, because the solve cannot tell the two apart.`">graded to within {{ cost(noise) }}</span>
      <span class="ml-auto flex gap-2">
        <button v-if="canBeside" class="p-btn" :aria-pressed="beside" title="Shows the result next to the table, at the decision being played, so the whole range can be read while practising" data-beside @click="$emit('beside')">{{ beside ? "Hide the result" : "Show the result beside" }}</button>
        <button class="p-btn" @click="$emit('close')">Back to the result</button>
      </span>
    </div>

    <p v-if="basis" class="shrink-0 text-xs text-muted px-1" data-basis>{{ basis }}</p>
    <RangeGuess v-if="drill === 'range'" :engine="engine" :which="foe" :hero="hero" :names="nm" :fmt="fmt" :narrow="narrow" :can-show="canShow && !beside" :active="active" @show="(h) => $emit('show', h)" />
    <RangeDrill v-else-if="drill !== 'hands'" :mode="drill" :engine="engine" :which="foe" :hero="hero" :names="nm" :fmt="fmt" :narrow="narrow" :can-show="canShow && !beside" :active="active" @show="(h) => $emit('show', h)" />
    <div v-else class="flex-1 min-h-0 grid gap-2" :class="narrow ? 'grid-cols-1 grid-rows-[minmax(0,1fr)_auto]' : 'grid-cols-[minmax(0,1fr)_21rem]'">
      <!-- the table, with the decision docked under it so nothing has to be scrolled to -->
      <section class="min-h-0 min-w-0 rounded-xl border border-rule bg-surface flex flex-col overflow-hidden">
        <div ref="stageEl" class="stage flex-1 min-h-0 overflow-y-auto">
          <div v-if="error" class="m-3 rounded-lg border border-danger px-3 py-2 text-sm" role="alert">{{ error }} <button class="underline font-bold" @click="nextHand">{{ fromDeal ? "Back to the deal" : "Deal another hand" }}</button></div>
          <div v-if="cur" class="min-h-full flex flex-col items-center justify-center gap-1 px-3 py-3">
            <div class="text-center leading-tight">
              <div v-if="rotate && spotName" class="text-sm font-bold" data-spot>{{ spotName }}</div>
              <div v-else-if="story" class="text-sm font-bold">{{ story }}</div>
              <div v-if="again" class="text-sm font-bold text-accent" data-again>Back again: this hand cost something earlier</div>
            </div>
            <div class="ptable" :class="[narrow ? 'ptable-narrow' : '', low ? 'ptable-low' : '']">
              <!-- the other players, on the far rail -->
              <div class="prow prow-top">
                <div v-for="p in others" :key="p" class="pseat" :class="cur.folded[p] ? 'opacity-50' : ''">
                  <div class="flex gap-1">
                    <PlayingCard look="table" :size="narrow || low ? 'md' : 'lg'" :back="!shownCards(p)" :card="shownCards(p).slice(0, 2)" />
                    <PlayingCard look="table" :size="narrow || low ? 'md' : 'lg'" :back="!shownCards(p)" :card="shownCards(p).slice(2)" />
                  </div>
                  <div class="plate"><b>{{ nm[p] }}</b><span v-if="cur.folded[p]" class="text-muted">folded</span><span v-else class="tabular-nums">{{ fmt(Math.max(0, cur.stacks[p] - cur.bets[p])) }} behind</span></div>
                </div>
              </div>
              <div class="felt ink-table">
                <div class="chips-row">
                  <span v-for="p in others" :key="p" class="chips" :class="streetIn(p) > 0 ? '' : 'invisible'" :title="`${nm[p]} has put in ${fmt(streetIn(p))} on this street`"><i></i>{{ fmt(streetIn(p)) }}</span>
                </div>
                <div class="flex gap-1.5 justify-center">
                  <PlayingCard v-for="i in 5" :key="`${i}${showBoard(cur.board)[i - 1] ?? ''}`" look="table" :size="narrow || low ? 'lg' : 'xl'" :card="showBoard(cur.board)[i - 1] ?? ''" :class="showBoard(cur.board)[i - 1] ? 'p-deal' : ''" :style="{ animationDelay: `${dealDelay(i - 1)}ms` }" />
                </div>
                <div class="mt-2.5 flex justify-center"><span :key="cur.pot" class="pot tabular-nums p-tick">Pot {{ fmt(cur.pot) }}</span></div>
                <div class="chips-row mt-1.5">
                  <span class="chips" :class="streetIn(hero) > 0 ? '' : 'invisible'" :title="`You have put in ${fmt(streetIn(hero))} on this street`"><i></i>{{ fmt(streetIn(hero)) }}</span>
                </div>
              </div>
              <!-- you, on the near rail -->
              <div class="prow prow-bottom">
                <div class="pseat">
                  <div class="flex gap-1.5">
                    <PlayingCard :key="`a${hands?.[hero] ?? ''}`" look="table" :size="narrow || low ? 'lg' : 'xl'" :card="hands?.[hero]?.slice(0, 2) ?? ''" class="p-deal p-deal-up" />
                    <PlayingCard :key="`b${hands?.[hero] ?? ''}`" look="table" :size="narrow || low ? 'lg' : 'xl'" :card="hands?.[hero]?.slice(2) ?? ''" class="p-deal p-deal-up" style="animation-delay: 70ms" />
                  </div>
                  <div class="plate" :class="deciding ? 'plate-on seat-on' : ''"><b>{{ names[hero] }}<span v-if="!names[hero].startsWith('You')" class="font-normal text-muted"> you</span></b><span class="tabular-nums">{{ fmt(Math.max(0, cur.stacks[hero] - cur.bets[hero])) }} behind</span></div>
                </div>
              </div>
            </div>
            <!-- what has happened in the hand, newest last, large enough to read at a glance -->
            <ol class="story" :class="storyLines < 3 ? '!min-h-0' : ''" aria-live="polite" data-story>
              <li v-for="(l, i) in log.slice(-storyLines)" :key="log.length - i + l" :class="i === Math.min(log.length, storyLines) - 1 ? 'story-now' : ''">{{ l }}</li>
            </ol>
          </div>
          <div v-else-if="!error" class="min-h-full flex items-center justify-center text-sm text-muted" role="status">{{ waiting || "Dealing…" }}</div>
        </div>

        <!-- the dock: the plays to choose from, then the answer, then the end of the hand -->
        <div v-if="cur" class="dock shrink-0" :class="narrow ? 'max-h-[55%]' : 'max-h-[50%]'">
          <div v-if="waiting" class="text-sm text-muted text-center" role="status">{{ waiting }}</div>
          <div v-if="deciding && cur.price" class="flex flex-col items-center gap-2">
            <div v-if="clock" class="w-full max-w-md h-1.5 rounded bg-rule overflow-hidden" role="timer" :aria-label="`${Math.ceil(left)} seconds left`"><div class="h-full bg-felt" :style="{ width: `${Math.max(0, (left / clock) * 100)}%` }"></div></div>
            <div class="flex items-center gap-3">
              <span class="text-sm font-bold">Your play</span>
              <span v-if="roll" class="text-sm tabular-nums rounded-md border border-rule px-2 py-0.5" data-roll>Roll: <b>{{ rolled }}</b></span>
            </div>
            <div :key="cur.history.join('.')" class="flex flex-wrap justify-center gap-2.5 p-acts">
              <button v-for="(a, i) in cur.price.actions" :key="i" class="act" :style="{ '--act': colors[i], animationDelay: `${i * 45}ms` }" :disabled="busy" :data-act="i" @click="choose(i)">
                <span class="key">{{ i + 1 }}</span>
                <span class="font-bold text-base leading-tight">{{ curNames[i] }}</span>
                <span class="text-xs text-muted leading-tight min-h-[1rem]">{{ actNote(cur.price, i) }}</span>
              </button>
            </div>
          </div>

          <!-- the answer to the decision just made -->
          <div v-if="shown" :key="`${shown.history.join('.')}:${shown.chosen}`" class="answer p-rise" :class="`g-${shown.g.grade}`" role="status" data-answer>
            <div class="flex items-center gap-2 flex-wrap">
              <span class="badge badge-lg" :class="`b-${shown.g.grade}`">{{ GRADE_WORD[shown.g.grade] }}</span>
              <span class="font-bold text-base">{{ shown.timedOut ? "Out of time: " : "" }}{{ shown.names[shown.chosen] }}</span>
              <span class="text-sm">{{ shown.g.why }}</span>
              <span class="ml-auto flex gap-2">
                <button v-if="canShow && !beside" class="p-btn" @click="$emit('show', shown.history)">Open this decision in the result</button>
                <button v-if="paused" class="p-btn p-go" data-continue @click="resume">{{ over ? (fromDeal ? "Next hand from the deal" : "Next hand") : "Carry on" }} <span class="key">Enter</span></button>
              </span>
            </div>
            <!-- while play goes on the answer is one line; the numbers show when play has stopped for it -->
            <template v-if="paused || over || !deciding">
            <table class="mt-2 w-full text-sm tabular-nums">
              <thead><tr class="text-xs text-muted text-left"><th class="font-normal">Play</th><th class="font-normal">The solve, with this hand</th><th class="font-normal text-right">Gives up</th></tr></thead>
              <tbody>
                <tr v-for="(a, i) in shown.price.actions" :key="i" :class="i === shown.chosen ? 'font-bold' : ''">
                  <td class="pr-2 whitespace-nowrap"><span class="inline-block w-2.5 h-2.5 rounded-sm mr-1.5 align-middle" :style="{ background: shownColors[i] }"></span>{{ shown.names[i] }}<span v-if="i === shown.chosen" class="text-xs font-normal text-muted"> (yours)</span></td>
                  <td class="w-1/2"><div class="flex items-center gap-2"><div class="flex-1 h-2.5 rounded bg-rule overflow-hidden"><div class="h-full p-grow" :style="{ width: `${shown.price.freqs[i] * 100}%`, background: shownColors[i], animationDelay: `${100 + i * 50}ms` }"></div></div><span class="w-10 text-right">{{ Math.round(shown.price.freqs[i] * 100) }}%</span></div></td>
                  <td class="text-right whitespace-nowrap">{{ i === shown.price.best ? "best" : cost(shown.price.evs[shown.price.best] - shown.price.evs[i]) }}</td>
                </tr>
              </tbody>
            </table>
            <ul v-if="shown.facing" class="mt-2 space-y-0.5 text-sm" data-facing><li v-for="t in shown.facing" :key="t">{{ t }}</li></ul>
            <!-- the same play against balanced play: what the adjustment is worth, or what it would cost elsewhere -->
            <div v-if="shown.base" class="mt-2 rounded-md border border-rule px-2.5 py-1.5 text-sm" data-balanced>
              <span class="text-xs text-muted">Against balanced play</span>
              <span class="badge ml-2" :class="`b-${shown.base.g.grade}`">{{ GRADE_WORD[shown.base.g.grade] }}</span>
              <span class="ml-2">{{ shown.base.text }}</span>
            </div>
            <p v-else-if="shown.baseNote" class="mt-2 text-xs text-muted" data-balanced>{{ shown.baseNote }}</p>
            <p v-if="shown.price.hand_weight <= 0" class="mt-1 text-xs text-muted">The solve would not be here with this hand: it plays it another way earlier. The numbers are still what each play is worth from here.</p>
            </template>
          </div>

          <!-- the end of the hand -->
          <div v-if="over" class="rounded-lg border border-rule px-3 py-2 text-sm" :class="shown ? 'mt-2' : ''" data-over>
            <div class="flex items-center gap-3 flex-wrap">
              <span><b>{{ endText }}</b> This hand: {{ handLoss > 0 ? `gave up ${cost(handLoss)}` : "nothing given up" }} over {{ handRows.length }} decision{{ handRows.length === 1 ? "" : "s" }}.</span>
              <button v-if="!paused || !shown" class="p-btn p-go ml-auto" data-next @click="nextHand">{{ fromDeal ? "Next hand from the deal" : "Next hand" }} <span class="key">Enter</span></button>
            </div>
            <span v-if="cur.note" class="block text-muted">{{ cur.note }}</span>
            <ul v-if="stopOn === 'end' && handRows.length" class="mt-1 space-y-0.5">
              <li v-for="(r, i) in handRows" :key="i"><span class="badge" :class="`b-${r.g.grade}`">{{ GRADE_WORD[r.g.grade] }}</span> {{ r.street }}: {{ r.names[r.chosen] }}. {{ r.g.why }} <button v-if="canShow" class="underline" @click="$emit('show', r.history)">Open</button></li>
            </ul>
          </div>
        </div>
      </section>

      <!-- the session: a panel beside the table, or one line under it when there is little room -->
      <aside v-if="narrow && !sessionOpen" class="rounded-xl border border-rule bg-surface px-3 py-1.5 text-sm flex items-center gap-x-4 gap-y-0.5 flex-wrap" data-session>
        <b>This session</b>
        <span class="tabular-nums">{{ tally.hands }} hand{{ tally.hands === 1 ? "" : "s" }}</span>
        <span class="tabular-nums">{{ tally.decisions ? Math.round(((tally.counts.best + tally.counts.good) / tally.decisions) * 100) + "% right" : "no decisions yet" }}</span>
        <span v-if="tally.decisions" class="tabular-nums">{{ cost(tally.loss / tally.decisions) }} given up a decision</span>
        <span class="flex h-2.5 w-28 rounded overflow-hidden bg-rule" aria-hidden="true"><span v-for="g in GRADES" :key="g" :class="`f-${g}`" :style="{ width: `${tally.decisions ? (tally.counts[g] / tally.decisions) * 100 : 0}%` }"></span></span>
        <button class="ml-auto underline" @click="sessionOpen = true">Details</button>
      </aside>
      <aside v-else class="min-h-0 overflow-y-auto flex flex-col gap-2 text-sm" :class="narrow ? 'max-h-[40vh]' : ''">
        <div v-if="!narrow" class="rounded-xl border border-rule bg-surface p-3">
          <h3 class="font-display font-extrabold text-base">The hand so far</h3>
          <p v-if="story && !(rotate && spotName)" class="mt-1 text-muted">{{ story }}</p>
          <p v-else-if="rotate && spotName" class="mt-1 text-muted">{{ spotName }}</p>
          <ol class="mt-1 space-y-0.5" data-log>
            <li v-for="(l, i) in log" :key="i + l" :class="/^(Turn|River):/.test(l) ? 'font-bold mt-1' : ''">{{ l }}</li>
            <li v-if="!log.length" class="text-muted">{{ fromHere ? "The hand starts at the decision that was on screen." : "Nothing yet: the first play is yours or the other player's." }}</li>
          </ol>
        </div>
        <div class="rounded-xl border border-rule bg-surface p-3 flex-1" data-session>
          <div class="flex items-baseline"><h3 class="font-display font-extrabold text-base">This session</h3><button v-if="narrow" class="ml-auto underline text-xs" @click="sessionOpen = false">Hide</button></div>
          <div class="mt-2 grid grid-cols-3 gap-2 text-center">
            <div class="stat"><b class="tabular-nums">{{ tally.hands }}</b><span>hands</span></div>
            <div class="stat"><b class="tabular-nums">{{ tally.decisions ? Math.round(((tally.counts.best + tally.counts.good) / tally.decisions) * 100) + "%" : "–" }}</b><span>right</span></div>
            <div class="stat" title="Everything the plays graded Slip, Mistake or Blunder gave up, divided by all decisions"><b class="tabular-nums">{{ tally.decisions ? cost(tally.loss / tally.decisions) : "–" }}</b><span>given up a decision</span></div>
          </div>
          <div class="mt-2 grid grid-cols-2 gap-x-3 gap-y-0.5 tabular-nums">
            <span>Decisions</span><span class="text-right font-bold">{{ tally.decisions }}</span>
            <span v-if="adjust.spots" title="Decisions where the best play against this opponent is one that balanced play makes under 5% of the time with the hand, and how many of them you found">Adjustments found</span><span v-if="adjust.spots" class="text-right font-bold" data-adjust>{{ adjust.found }} of {{ adjust.spots }}</span>
            <span v-if="missed.length" title="Hands that cost something. Every third hand dealt is one of these, until it is played without a costly play.">Waiting to come back</span><span v-if="missed.length" class="text-right font-bold" data-due>{{ missed.length }}</span>
            <span v-if="tally.timeouts">Out of time</span><span v-if="tally.timeouts" class="text-right font-bold">{{ tally.timeouts }}</span>
          </div>
          <div class="mt-2 space-y-1">
            <div v-for="g in GRADES" :key="g" class="flex items-center gap-2">
              <span class="badge w-16 text-center" :class="`b-${g}`">{{ GRADE_WORD[g] }}</span>
              <div class="flex-1 h-2.5 rounded bg-rule overflow-hidden"><div class="h-full" :class="`f-${g}`" :style="{ width: `${tally.decisions ? (tally.counts[g] / tally.decisions) * 100 : 0}%` }"></div></div>
              <span class="w-6 text-right tabular-nums">{{ tally.counts[g] }}</span>
            </div>
          </div>
          <table v-if="Object.keys(tally.byStreet).length" class="mt-3 w-full tabular-nums">
            <thead><tr class="text-xs text-muted text-left"><th class="font-normal">Street</th><th class="font-normal text-right">Decisions</th><th class="font-normal text-right">Wrong</th><th class="font-normal text-right">Given up</th></tr></thead>
            <tbody><tr v-for="s in ['flop', 'turn', 'river'].filter((x) => tally.byStreet[x])" :key="s"><td class="capitalize">{{ s }}</td><td class="text-right">{{ tally.byStreet[s].n }}</td><td class="text-right">{{ tally.byStreet[s].wrong }}</td><td class="text-right">{{ cost(tally.byStreet[s].loss) }}</td></tr></tbody>
          </table>
          <template v-if="worst.length">
            <h3 class="mt-3 font-bold">Most costly plays</h3>
            <ul class="mt-1 space-y-1">
              <li v-for="(w, i) in worst" :key="i" class="leading-snug">
                <span class="badge" :class="`b-${w.g.grade}`">{{ GRADE_WORD[w.g.grade] }}</span>
                {{ w.hand }} on {{ w.board }}: {{ w.names[w.chosen] }}, {{ cost(w.g.loss) }}
                <button v-if="canShow" class="underline" @click="$emit('show', w.history)">Open</button>
              </li>
            </ul>
          </template>
          <p v-if="!store.proMode && !low" class="mt-3 text-xs text-muted">Keys: 1 to 9 pick a play, Enter carries on, Esc goes back to the result. {{ names.length > 2 ? "The other players play" : "The other player plays" }} exactly as the {{ foe === "locked" ? "solve with the locks" : "solve" }} does with the {{ names.length > 2 ? "hands they hold" : "hand it holds" }}.</p>
          <button v-if="tally.decisions" class="mt-2 underline text-xs" @click="reset">Start the count again</button>
        </div>
      </aside>
    </div>
  </div>
</template>

<script setup lang="ts">
import { showBoard } from "../../guided/data";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import PlayingCard from "./PlayingCard.vue";
import { useStore } from "../../store";
import type * as Api from "../../guided/api";
import type { PEngine, PStep } from "../../guided/practice";
import { actionColors } from "../../guided/coach";
import { didOf, focusName, logDecision } from "../../guided/progress";
import RangeDrill from "./RangeDrill.vue";
import RangeGuess from "./RangeGuess.vue";
import { facingBet, facingWords, addTo, grade, newTally, GRADES, GRADE_WORD, MIXED, type Graded } from "../../guided/practice";

const props = defineProps<{
  /** how hands are dealt and priced: two players or three */
  engine: PEngine;
  /** whether a decision can be opened in the result from here */
  canShow?: boolean;
  /** opened from one decision of a reviewed hand: start there, with that hand */
  initHere?: boolean;
  initHand?: string;
  /** a line shown under the bar (what the grades are measured in, when that is not chips) */
  basis?: string;
  /** how a cost is written, when not in big blinds */
  costFmt?: (chips: number) => string;
  which: "base" | "locked";
  /** what the locked solve on this result is called ("" when there is none) */
  lockedName: string;
  lockedAccuracyPct: number;
  /** the line of the decision that was on screen */
  start: number[];
  /** whether that line ends at a decision a hand can start from */
  canStartHere: boolean;
  names: string[];
  heroDefault: number;
  fmt: (chips: number) => string;
  chipsPerBb: number;
  startPot: number;
  accuracyPct: number;
  narrow?: boolean;
  active?: boolean;
  /** how many library spots can be played in turn (0 or 1: none), how to open the next one, and what the one on screen is called */
  packSize?: number;
  nextSpot?: () => Promise<void>;
  spotName?: string;
  /** how the spot came about, in a sentence, shown above the table */
  story?: string;
  /** whether the result is shown beside the table, and whether that can be asked for */
  beside?: boolean;
  canBeside?: boolean;
  /** names the spot, so the count is still there the next time Practice is opened on it */
  sessionKey?: string;
  /** opponent types this spot can be solved against (none: the choice is not offered), and how that solve is going */
  opponents?: { id: string; label: string; help: string }[];
  againstBusy?: string;
  againstError?: string;
  /** a hand to start with as "My hand" (the hand tracked or reviewed on the result) */
  hand?: string;
}>();
const emit = defineEmits<{ (e: "close"): void; (e: "show", history: number[]): void; (e: "beside"): void; (e: "against", id: string): void }>();
const againstPick = ref("");
function askAgainst() { if (againstPick.value) emit("against", againstPick.value); }
watch(() => props.againstBusy, (b, was) => { if (was && !b) againstPick.value = ""; });

const store = useStore();
const hero = ref(props.heroDefault);
/** hands played through the solve, or one of the two drills on the whole range */
const drill = ref<"hands" | "kind" | "bluff" | "price" | "range">("hands");
/** which solve the other player plays from, and the grades are made against */
const foe = ref<"base" | "locked">(props.lockedName ? props.which : "base");
const adjust = ref({ spots: 0, found: 0 });
/** which hands are dealt, and the dice for mixed plays */
const dealKind = ref<"all" | "close" | "focus">(store.practiceFocus ? "focus" : "all");
let focusHit = false;
const roll = ref(false);
const rolled = ref(1);
/** hands that cost something, waiting to be dealt again; and whether the hand on the table is one of them */
const missed = ref<{ hero: number; hand: string; loss?: number }[]>([]);
const again = ref(false);
let dealt = 0;
/** each new hand on another library spot */
const rotate = ref(false);
/** the hand dealt every time; empty: hands come as the solve holds them */
const fixed = ref(props.initHand && props.initHand.length === 4 ? props.initHand : "");
const fixedIn = ref(fixed.value);
/** a hand from the deal that has reached its flop: this one hand is played, in the seat it was dealt to, and the
 *  end of it goes back to the deal for the next one */
const fromDeal = ref(false);
if (store.dealHand && props.names.length === 2) {
  const d = store.dealHand; store.dealHand = null; fromDeal.value = true;
  // heads-up the big blind acts first after the flop (player 0) and the button last (player 1)
  hero.value = d.seat === "SB" ? 1 : 0; fixed.value = d.hand; fixedIn.value = d.hand;
}
function nextHand() {
  if (!fromDeal.value) return deal();
  store.practicePage = "deal"; store.dealBack += 1; store.navView = "practice";
}
function setFixed() {
  const h = fixedIn.value.length === 4 ? fixedIn.value[0].toUpperCase() + fixedIn.value[1].toLowerCase() + fixedIn.value[2].toUpperCase() + fixedIn.value[3].toLowerCase() : "";
  if (fixedIn.value && !h) return;
  if (h !== fixed.value) { fixed.value = h; if (!midHand.value) void deal(); }
}
const fromHere = ref(!!props.initHere && props.canStartHere);
const stopOn = ref<"wrong" | "always" | "end">("wrong");
const clock = ref(0);
try {
  const s = JSON.parse(localStorage.getItem("pontiac-practice") || "{}");
  if (s.stopOn === "wrong" || s.stopOn === "always" || s.stopOn === "end") stopOn.value = s.stopOn;
  if ([0, 10, 20, 30].includes(s.clock)) clock.value = s.clock;
} catch { /* defaults */ }
watch([stopOn, clock], () => { try { localStorage.setItem("pontiac-practice", JSON.stringify({ stopOn: stopOn.value, clock: clock.value })); } catch { /* not remembered */ } });

/** the most the solve can be off by, in chips; never under a hundredth of a big blind */
const accNow = computed(() => (foe.value === "locked" ? props.lockedAccuracyPct : props.accuracyPct));
const noise = computed(() => Math.max((accNow.value / 100) * props.startPot, props.chipsPerBb / 100));
const baseNoise = computed(() => Math.max((props.accuracyPct / 100) * props.startPot, props.chipsPerBb / 100));
const cost = (chips: number) => {
  if (props.costFmt) return props.costFmt(chips);
  const bb = chips / props.chipsPerBb;
  return `${bb < 0.995 ? bb.toFixed(2) : bb.toFixed(1)} bb`;
};

interface Row { /** facing a bet: the price of the call and the rule of thumb, in sentences */ facing?: string[]; base?: { g: Graded; text: string }; baseNote?: string; names: string[]; g: Graded; price: Api.DrillPrice; chosen: number; history: number[]; street: string; hand: string; board: string; timedOut: boolean }
const hands = ref<string[] | null>(null);
const cur = ref<PStep | null>(null);
// the result page calls one seat "You"; when another seat is being played here, that seat goes by its plain name
const nm = computed(() => props.names.map((n, i) => (i === hero.value ? n : n.replace(/^You \((.*)\)$/, "$1"))));
const others = computed(() => props.names.map((_n, i) => i).filter((i) => i !== hero.value));
// How much height the table has. The story under it shows as many of the hand's last lines as fit, the newest
// always among them; with little height the table is drawn flatter.
const stageEl = ref<HTMLElement | null>(null); const stageH = ref(900);
const low = computed(() => stageH.value < 600);
const storyLines = computed(() => (props.narrow ? 3 : stageH.value < 470 ? 1 : stageH.value < 540 ? 2 : stageH.value < 660 ? 3 : 5));
let stageWatch: ResizeObserver | null = null;
watch(stageEl, (el) => { stageWatch?.disconnect(); if (el && typeof ResizeObserver !== "undefined") { stageWatch = new ResizeObserver(() => (stageH.value = el.clientHeight)); stageWatch.observe(el); stageH.value = el.clientHeight; } }, { immediate: true });
/** the flop is dealt one card after the other; the turn and the river arrive at once */
const dealDelay = (i: number) => (i < 3 ? i * 60 : 0);
const seed = ref(0);
const busy = ref(false);
const waiting = ref("");
const error = ref("");
const log = ref<string[]>([]);
/** in a narrow pane the session is one line until its details are asked for */
const sessionOpen = ref(false);
/** in a narrow pane the less-used choices are folded away */
const moreOpen = ref(false);
const shown = ref<Row | null>(null);
// with the result beside the table, it follows the hand: each answered decision opens there
watch(() => shown.value, (r) => { if (r && props.beside) emit("show", r.history); });
const paused = ref(false);
const handRows = ref<Row[]>([]);
const all = ref<Row[]>([]);
const tally = ref(newTally());
/** chips each player had in when the street on screen began */
const streetBase = ref<number[]>([0, 0, 0]);

const over = computed(() => !!cur.value?.over);
const deciding = computed(() => !!cur.value?.price && !over.value && !paused.value && !busy.value);
const midHand = computed(() => !!cur.value && !over.value && handRows.value.length > 0);
const colors = computed(() => actionColors(cur.value?.price?.actions ?? []));
const shownColors = computed(() => actionColors(shown.value?.price.actions ?? []));
const shownCards = (p: number) => (over.value && cur.value?.over !== "unsolved" ? hands.value?.[p] ?? "" : "");
const handLoss = computed(() => handRows.value.reduce((s, r) => s + (r.g.grade === "best" || r.g.grade === "good" ? 0 : r.g.loss), 0));
const worst = computed(() => all.value.filter((r) => r.g.grade !== "best" && r.g.grade !== "good").sort((a, b) => b.g.loss - a.g.loss).slice(0, 6));
const streetIn = (p: number) => Math.max(0, (cur.value?.bets[p] ?? 0) - (cur.value?.street_base ?? streetBase.value[p] ?? 0));
const endText = computed(() => {
  const c = cur.value; if (!c?.over) return "";
  const two = props.names.length === 2;
  if (c.over === "fold_hero") return two ? `You fold. ${nm.value[1 - hero.value]} takes the pot.` : "You fold.";
  if (c.over === "fold_others") return two ? `${nm.value[1 - hero.value]} folds. You take the pot of ${props.fmt(c.pot)}.` : `Everyone else folds. You take the pot of ${props.fmt(c.pot)}.`;
  if (c.over === "showdown") {
    const me = c.winners.includes(hero.value);
    if (me && c.winners.length === 1) return two ? `Showdown: you win the pot of ${props.fmt(c.pot)}.` : "Showdown: you have the best hand.";
    if (me) return "Showdown: the pot is split.";
    return two ? `Showdown: ${nm.value[c.winners[0]]} wins the pot of ${props.fmt(c.pot)}.` : `Showdown: ${c.winners.map((w) => nm.value[w]).join(" and ")} ${c.winners.length > 1 ? "have" : "has"} the best hand.`;
  }
  return "The hand stops here.";
});

const curNames = computed(() => {
  const c = cur.value; const p = c?.price; if (!c || !p) return [];
  const owed = Math.max(...c.bets) - c.bets[hero.value];
  return p.actions.map((label, i) => {
    if (label === "Call") return owed > 0 ? `Call ${props.fmt(owed)}` : "Call";
    return p.amounts[i] ? `${label.replace(/\s*-?\d+(\.\d+)?$/, "")} ${props.fmt(p.amounts[i])}` : label;
  });
});
/** a bet as a share of the pot */
function actNote(p: Api.DrillPrice, i: number): string {
  const c = cur.value; if (!c || !p.amounts[i] || !p.actions[i].startsWith("Bet")) return "";
  return c.pot > 0 ? `${Math.round((p.amounts[i] / c.pot) * 100)}% of the pot` : "";
}

function note(step: PStep) {
  let seen = step.board.length - step.events.filter((e) => e.kind === "card").length;
  for (const e of step.events) {
    if (e.kind === "card") {
      log.value.push(`${seen <= 3 ? "Turn" : "River"}: ${e.card}`); seen += 1;
      // the player has not acted since the card came, so what the player has in is what both had in when the street began
      streetBase.value = [step.bets[hero.value], step.bets[hero.value], step.bets[hero.value]];
    }
    else {
      const name = nm.value[e.who];
      const word = e.label.replace(/\s*-?\d+(\.\d+)?$/, "");
      log.value.push(e.amount ? `${name}: ${word.toLowerCase()} ${props.fmt(e.amount)}` : `${name} ${word.toLowerCase()}s`);
    }
  }
}

async function advance(history: number[]) {
  const d = hands.value; if (!d) return;
  for (let tries = 0; tries < 12; tries++) {
    const s = await props.engine.step(foe.value, history, hero.value, d, seed.value);
    if (s.need_turn) {
      // a library file: the turn that was dealt is solved here, then the same step is asked for again
      note(s);
      waiting.value = "Solving this turn card…";
      await props.engine.solveTurn?.(s.need_turn);
      waiting.value = "";
      history = s.history;
      continue;
    }
    note(s);
    // a hand that starts part-way down a line: what both had in before the bet being faced
    if (startMid) { startMid = false; if (!s.events.some((e) => e.kind === "card")) { const m = Math.min(...s.bets); streetBase.value = [m, m, m]; } }
    // a weak spot is being drilled: decisions of another kind are played as the solve plays this hand, without a grade
    const fc = dealKind.value === "focus" ? store.practiceFocus : null;
    if (fc && !s.over && s.price && tries < 11) {
      focusHit = s.street === fc.street && s.price.actions.some((a) => /^Fold/.test(a)) === fc.facing;
      if (!focusHit) {
        const f = s.price.freqs; let r = Math.random() * f.reduce((t, x) => t + x, 0), i = s.price.best;
        if (r > 0) for (let k = 0; k < f.length; k++) { r -= f[k]; if (r <= 0) { i = k; break; } }
        const word = s.price.actions[i].replace(/\s*-?\d+(\.\d+)?$/, "");
        log.value.push(`${s.price.amounts[i] ? `You: ${word.toLowerCase()} ${props.fmt(s.price.amounts[i])}` : `You ${word.toLowerCase()}`} (as the solve plays it)`);
        history = [...s.history, i]; continue;
      }
    }
    cur.value = s;
    if (s.over) {
      tally.value.hands += 1; stopClock(); keep();
      // a hand that cost something waits to come back; one played clean on its return is done with
      const mine = hands.value?.[hero.value];
      if (mine && s.over !== "unsolved") {
        const at = missed.value.findIndex((m) => m.hero === hero.value && m.hand === mine);
        if (handLoss.value > 0) { if (at < 0) missed.value.push({ hero: hero.value, hand: mine, loss: handLoss.value }); else missed.value[at].loss = Math.max(missed.value[at].loss ?? 0, handLoss.value); }
        else if (at >= 0 && again.value) missed.value.splice(at, 1);
        keep();
      }
    } else { rolled.value = 1 + Math.floor(Math.random() * 100); startClock(); }
    return;
  }
  throw new Error("The turn could not be solved.");
}

async function deal() {
  if (busy.value) return;
  busy.value = true; error.value = ""; shown.value = null; paused.value = false; handRows.value = []; log.value = []; cur.value = null; stopClock();
  try {
    seed.value = Math.floor(Math.random() * 9007199254740000);
    if (rotate.value && props.nextSpot) { waiting.value = "Opening the next spot…"; await props.nextSpot(); waiting.value = ""; }
    const start = !rotate.value && fromHere.value && props.canStartHere ? props.start : [];
    dealt += 1;
    // every third hand is one that cost something earlier, until it is played clean
    // the costliest one first
    focusHit = false;
    const back = !fixed.value && !rotate.value && dealKind.value !== "focus" && dealt % 3 === 0 ? [...missed.value].filter((m) => m.hero === hero.value).sort((x, y) => (y.loss ?? 0) - (x.loss ?? 0))[0] : undefined;
    again.value = !!back;
    for (let tries = 0; ; tries++) {
      if (tries) seed.value = Math.floor(Math.random() * 9007199254740000);
      hands.value = await props.engine.deal(foe.value, start, hero.value, seed.value, back ? back.hand : fixed.value);
      streetBase.value = [0, 0, 0]; startMid = start.length > 0; log.value = []; cur.value = null;
      await advance(start);
      if (dealKind.value === "focus" && store.practiceFocus) {
        // only hands that reach a decision of the kind asked for
        if (focusHit && !(cur.value as PStep | null)?.over) break;
        if (tries >= 60) { if ((cur.value as PStep | null)?.over) tally.value.hands -= 1; cur.value = null; throw new Error(`No hand in sixty reached a decision of this kind (${focusName(store.practiceFocus)}) for this seat in this spot. Try the other seat under “Play as”, or set Deal back to every hand.`); }
        if ((cur.value as PStep | null)?.over) tally.value.hands -= 1;
        continue;
      }
      if (dealKind.value !== "close" || back || fixed.value || tries >= 60) break;
      // a close decision: the two best plays within 3% of the pot of each other (and never closer than the solve can tell)
      const p = (cur.value as PStep | null)?.price; const pot = (cur.value as PStep | null)?.pot ?? 0;
      if (p && p.evs.length > 1) { const v = [...p.evs].sort((x, y) => y - x); if (v[0] - v[1] <= Math.max(0.03 * pot, noise.value)) break; }
      if ((cur.value as PStep | null)?.over) tally.value.hands -= 1;
    }
  } catch (e) { error.value = String((e as Error).message ?? e).replace(/^Error: /, ""); waiting.value = ""; }
  busy.value = false;
}

async function choose(i: number, timedOut = false) {
  const c = cur.value; const d = hands.value?.[hero.value];
  if (!c?.price || !d || busy.value || paused.value || over.value) return;
  stopClock();
  const g = grade(c.price, i, c.pot, noise.value, cost, !props.basis);
  const row: Row = { names: curNames.value, g, price: c.price, chosen: i, history: [...c.history], street: c.street, hand: d, board: c.board.join(" "), timedOut };
  // facing a bet: what the call costs, and how the solve's defence compares with the rule of thumb
  {
    const others = props.names.map((_n, p) => p).filter((p) => p !== hero.value && !c.folded[p]);
    // once another player has called the bet, the rule of thumb has been met or not already: the price alone is given
    const topBet = Math.max(...c.bets); const called = others.filter((p) => Math.abs(c.bets[p] - topBet) < 1e-9).length - 1; const toAnswer = 1 + others.filter((p) => c.bets[p] < topBet - 1e-9).length;
    const stake = Math.max(0, ...others.map(streetIn)); const f = facingBet(c.pot, topBet - c.bets[hero.value], called > 0 ? undefined : stake);
    if (f) {
      let continues: number | null = null;
      try { const r = await props.engine.range?.(foe.value, c.history); if (r) continues = 1 - r.actions.reduce((t, a, k) => t + (/^Fold/.test(a) ? r.freqs[k] : 0), 0); } catch { /* the price alone */ }
      // with three players, those still to answer the bet share the defence
      row.facing = facingWords(f, { continues, river: c.board.length >= 5, callers: toAnswer, cost });
    }
  }
  if (foe.value === "locked") {
    // the same decision priced in the balanced solve: is this a play balanced poker makes, and what is the adjustment worth
    try {
      const bp = await props.engine.price("base", c.history, d);
      if (bp.reach < 0.001 || bp.actions.length !== c.price.actions.length) row.baseNote = "Balanced play never comes to this decision, so there is no balanced grade here.";
      else {
        const bg = grade(bp, i, c.pot, baseNoise.value, cost, !props.basis);
        const right = g.grade === "best" || g.grade === "good"; const bright = bg.grade === "best" || bg.grade === "good";
        const here = c.price; const gain = here.evs[i] - here.evs[bp.best];
        let text = "";
        if (right && !bright) text = `It would give up ${cost(bg.loss)} there. Against this opponent it is right${gain > noise.value ? `, and worth ${cost(gain)} more than the balanced play (${curNames.value[bp.best]})` : ""}.`;
        else if (right && bright) text = "The same play is right against both.";
        else if (!right && bright) text = `It is right there, but this opponent's play makes ${curNames.value[here.best]} better here.`;
        else text = `It gives up ${cost(bg.loss)} there too.`;
        row.base = { g: bg, text };
        if ((bp.freqs[here.best] ?? 0) < MIXED) { adjust.value.spots += 1; if (right) adjust.value.found += 1; }
      }
    } catch { row.baseNote = "The balanced grade could not be worked out for this decision."; }
  }
  handRows.value.push(row); all.value.push(row); addTo(tally.value, g, c.street);
  logDecision({ street: c.street, grade: g.grade, bb: g.grade === "best" || g.grade === "good" ? 0 : g.loss / props.chipsPerBb, kind: "hand", facing: c.price.actions.some((a) => /^Fold/.test(a)), did: didOf(c.price.actions[i]), best: didOf(c.price.actions[c.price.best]) });
  if (timedOut) tally.value.timeouts += 1;
  const word = c.price.actions[i].replace(/\s*-?\d+(\.\d+)?$/, "");
  log.value.push(c.price.amounts[i] ? `You: ${word.toLowerCase()} ${props.fmt(c.price.amounts[i])}` : `You ${word.toLowerCase()}`);
  const wrong = g.grade !== "best" && g.grade !== "good";
  const stop = stopOn.value === "always" || (stopOn.value === "wrong" && wrong);
  shown.value = stopOn.value === "end" ? null : row;
  busy.value = true;
  try {
    const next = [...c.history, i];
    if (stop) { paused.value = true; pending = next; }
    else await advance(next);
  } catch (e) { error.value = String((e as Error).message ?? e).replace(/^Error: /, ""); }
  busy.value = false;
}
let pending: number[] | null = null;
let startMid = false;
async function resume() {
  if (!paused.value) return;
  if (over.value) { paused.value = false; return nextHand(); }
  const next = pending; pending = null; paused.value = false;
  if (!next) return;
  busy.value = true; shown.value = null;
  try { await advance(next); } catch (e) { error.value = String((e as Error).message ?? e).replace(/^Error: /, ""); }
  busy.value = false;
}
// the count is kept for the spot: closing Practice, or the app, does not lose it
const storeAt = () => (rotate.value ? "pontiac-practice-count:library-pack" : props.sessionKey ? `pontiac-practice-count:${props.sessionKey}` : "");
function keep() {
  if (!storeAt()) return;
  try { localStorage.setItem(storeAt(), JSON.stringify({ tally: tally.value, adjust: adjust.value, worst: worst.value, missed: rotate.value ? [] : missed.value.slice(-40) })); } catch { /* not kept */ }
}
function bringBack() {
  if (!storeAt()) return;
  try {
    const s = JSON.parse(localStorage.getItem(storeAt()) || "null");
    if (s?.tally?.counts && typeof s.tally.decisions === "number") { tally.value = { ...newTally(), ...s.tally }; adjust.value = s.adjust ?? { spots: 0, found: 0 }; all.value = Array.isArray(s.worst) ? s.worst : []; if (Array.isArray(s.missed)) missed.value = s.missed.filter((m: { hero?: unknown; hand?: unknown }) => typeof m?.hero === "number" && typeof m?.hand === "string"); }
  } catch { /* start from nothing */ }
}
function reset() { tally.value = newTally(); all.value = []; adjust.value = { spots: 0, found: 0 }; keep(); }

// ---- the clock
const left = ref(0);
let timer: number | undefined;
function stopClock() { if (timer !== undefined) { window.clearInterval(timer); timer = undefined; } }
function startClock() {
  stopClock();
  if (!clock.value || !cur.value?.price) return;
  left.value = clock.value;
  timer = window.setInterval(() => {
    left.value -= 0.1;
    if (left.value <= 0) {
      stopClock();
      const p = cur.value?.price; if (!p) return;
      // out of time: check when that is free, fold when it is not
      const i = p.actions.indexOf("Check") >= 0 ? p.actions.indexOf("Check") : Math.max(0, p.actions.indexOf("Fold"));
      void choose(i, true);
    }
  }, 100);
}
watch(clock, () => { if (deciding.value) startClock(); });
watch(rotate, () => { tally.value = newTally(); all.value = []; adjust.value = { spots: 0, found: 0 }; bringBack(); if (!midHand.value) void deal(); });
watch(() => props.lockedName, (n) => { if (!n) foe.value = "base"; });
watch(dealKind, () => { if (!midHand.value) void deal(); });
// a weak spot asked for from the Progress page while Practice is already open
watch(() => store.practiceFocus, (f) => { if (f) { if (dealKind.value === "focus") { if (!midHand.value) void deal(); } else dealKind.value = "focus"; } else if (dealKind.value === "focus") dealKind.value = "all"; });
watch([hero, fromHere, foe], () => { if (!midHand.value) void deal(); });

/** after a choice in the bar, the keys go back to the table (a text box keeps them until Enter) */
function letGo(ev: Event) { const t = ev.target as HTMLElement | null; if (t && (t.tagName === "SELECT" || (t as HTMLInputElement).type === "checkbox")) t.blur(); }
function onKey(ev: KeyboardEvent) {
  if (props.active === false || ev.ctrlKey || ev.metaKey || ev.altKey) return;
  if (ev.key === "Escape") { ev.preventDefault(); emit("close"); return; }
  if (drill.value !== "hands") return; // the range drills take their own keys
  const t = ev.target as HTMLElement | null;
  if (t && (t.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(t.tagName))) return;
  if (ev.key === "Enter" || ev.key === " ") {
    ev.preventDefault();
    if (paused.value) void resume(); else if (over.value || error.value) void nextHand();
    return;
  }
  const n = Number(ev.key);
  if (n >= 1 && n <= 9 && deciding.value && cur.value?.price && n <= cur.value.price.actions.length) { ev.preventDefault(); void choose(n - 1); }
}
onMounted(() => { bringBack(); window.addEventListener("keydown", onKey); void deal(); });
// leaving the table for a range drill stops its clock; coming back deals a new hand
watch(drill, (now) => { stopClock(); if (now === "hands") { paused.value = false; void deal(); } });
onBeforeUnmount(() => { window.removeEventListener("keydown", onKey); stopClock(); });
</script>

<style scoped>
.seg { @apply inline-flex border border-rule overflow-hidden; }
.seg > button { @apply px-2.5 py-0.5 text-sm font-bold bg-surface hover:bg-paper disabled:opacity-50; }
.seg > .seg-on { @apply bg-felt text-onfelt hover:bg-felt; }
.p-input { @apply rounded-md border border-rule bg-surface px-1.5 py-0.5 text-sm font-bold disabled:opacity-50; }
.p-btn { @apply px-3 py-1 rounded-md border border-rule bg-surface text-sm font-bold hover:border-felt disabled:opacity-40; }
.p-go { @apply bg-felt text-onfelt border-felt; }
/* the room around the table: lit from the middle, so the table sits in it and not on a blank panel */
.stage { }
.ptable { @apply relative w-full max-w-[46rem] flex flex-col items-center; }
.prow { @apply relative z-10 flex justify-center gap-10; }
.prow-top { margin-bottom: -1.9rem; }
.prow-bottom { margin-top: -2.6rem; }
.ptable-narrow .prow-top { margin-bottom: -1.4rem; }
.ptable-narrow .prow-bottom { margin-top: -2rem; }
.pseat { @apply flex items-end gap-2.5; }
.plate { @apply rounded-xl border border-rule px-3.5 py-1.5 bg-surface flex flex-col text-sm leading-tight min-w-[9.5rem] text-center; }
.plate b { @apply text-[0.95rem]; }
.plate-on { @apply border-felt; box-shadow: 0 0 0 2px rgb(var(--felt)); }
.felt { @apply w-full rounded-[999px] px-6 pt-10 pb-12; border: 10px solid; }
.ptable-narrow .felt { @apply px-4 pt-8 pb-10; border-width: 8px; }
/* little height (a small laptop screen, or the answer taking its share): a flatter table and smaller cards, so the
   newest line of the hand is never pushed out of sight */
.ptable-low .felt { @apply pt-7 pb-8; border-width: 8px; }
.ptable-low .prow-top { margin-bottom: -1.2rem; }
.ptable-low .prow-bottom { margin-top: -1.6rem; }
.pot { @apply rounded-full px-4 py-1 text-white font-bold text-base; background: rgba(0, 0, 0, 0.38); border: 1px solid rgba(255, 255, 255, 0.14); }
.chips-row { @apply flex justify-center gap-10 min-h-[1.5rem] mb-1.5; }
.chips { @apply inline-flex items-center gap-1.5 rounded-full pl-1 pr-2.5 py-0.5 text-sm font-bold text-white tabular-nums; background: rgba(0, 0, 0, 0.38); }
.chips i { @apply inline-block w-4 h-4 rounded-full; background: #e8c66e; border: 3px solid #a67c1f; }
.story { @apply mt-1.5 text-center text-base text-muted leading-snug min-h-[3rem]; }
.story-now { @apply text-lg font-bold text-ink; animation: p-rise 0.22s ease-out both; }
/* motion, kept short: cards are dealt, the plays and the answer settle in, the bars fill, the pot ticks when it changes */
@keyframes p-rise { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
@keyframes p-deal { from { opacity: 0; transform: translateY(-16px) rotate(-4deg); } to { opacity: 1; transform: none; } }
@keyframes p-deal-up { from { opacity: 0; transform: translateY(16px) rotate(3deg); } to { opacity: 1; transform: none; } }
@keyframes p-grow { from { transform: scaleX(0); } to { transform: scaleX(1); } }
@keyframes p-tick { 0% { transform: scale(1); } 40% { transform: scale(1.08); } 100% { transform: scale(1); } }
.p-deal { animation: p-deal 0.24s cubic-bezier(0.2, 0.8, 0.3, 1) both; }
.p-deal-up { animation-name: p-deal-up; }
.p-rise { animation: p-rise 0.24s ease-out both; }
.p-grow { transform-origin: left; animation: p-grow 0.45s cubic-bezier(0.2, 0.8, 0.3, 1) both; }
.p-tick { display: inline-block; animation: p-tick 0.26s ease-out both; }
.p-acts > * { animation: p-rise 0.2s ease-out both; }
@media (prefers-reduced-motion: reduce) { .p-deal, .p-rise, .p-grow, .p-tick, .p-acts > *, .story-now { animation: none; } }
.dock { @apply border-t border-rule px-3 py-3 overflow-y-auto; background: rgb(var(--paper) / 0.5); }
.act { @apply relative flex flex-col items-center justify-center min-w-[9.5rem] min-h-[4.25rem] rounded-xl border-2 bg-surface px-5 py-2 disabled:opacity-50 transition-transform; border-color: var(--act); box-shadow: inset 0 -4px 0 var(--act); }
.act:hover:not(:disabled) { transform: translateY(-2px); box-shadow: inset 0 -4px 0 var(--act); }
.act .key { @apply absolute top-1.5 left-1.5; }
.key { @apply inline-block text-[10px] leading-none font-bold text-muted border border-rule rounded px-1 py-0.5; }
.p-go .key { @apply text-white border-white/60; }
.answer { @apply rounded-lg border-2 px-3 py-2 bg-surface; }
.badge { @apply inline-block rounded px-1.5 py-0.5 text-xs font-bold text-white; }
.badge-lg { @apply text-sm px-2.5 py-1; }
.stat { @apply rounded-lg border border-rule px-1 py-1.5 flex flex-col leading-tight; }
.stat b { @apply text-lg font-display; }
.stat span { @apply text-[11px] text-muted; }
.b-best, .f-best { background: rgb(var(--g-best)); } .b-good, .f-good { background: rgb(var(--g-good)); } .b-slip, .f-slip { background: rgb(var(--g-slip)); } .b-mistake, .f-mistake { background: rgb(var(--g-mistake)); } .b-blunder, .f-blunder { background: rgb(var(--g-blunder)); }
.b-best, .b-good, .b-slip { color: rgb(var(--g-ink)); } .b-mistake, .b-blunder { color: rgb(var(--g-paper)); }
.g-best, .g-good { border-color: rgb(var(--g-best)); } .g-slip { border-color: rgb(var(--g-slip)); } .g-mistake { border-color: rgb(var(--g-mistake)); } .g-blunder { border-color: rgb(var(--g-blunder)); }
</style>
