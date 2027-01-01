<template>
  <div class="mt-4" data-pool>
    <div class="flex flex-wrap items-end gap-3">
      <h4 class="text-sm font-bold">What they do facing a bet, and when they can bet</h4>
      <label class="field ml-auto text-xs"><span>Whose play</span>
        <select v-model="who" class="input py-1 text-xs" data-pool-who>
          <option value="others">Everyone but {{ pool.hero ? "you" : "the player dealt in" }}</option>
          <option value="all">Everyone</option>
          <option v-for="p in named" :key="p.name" :value="p.name">{{ p.name }}{{ p.name === pool.hero ? " (you)" : "" }} · {{ p.decisions }} decision{{ p.decisions === 1 ? "" : "s" }}</option>
        </select>
      </label>
    </div>
    <p class="hint mt-1 text-xs">Counted on streets where two players were left. “A bluff needs” is the share of folds at which a bet of the sizes they faced pays for itself with a hand that never wins: the bet divided by the pot after it. These are counts from your hands, not a solve.</p>
    <div class="overflow-x-auto mt-2">
      <table class="w-full text-xs tabular-nums whitespace-nowrap" data-pool-table>
        <thead><tr class="text-left text-muted align-bottom">
          <th class="pr-3 py-1 font-bold">Street</th>
          <th class="pr-3 py-1 font-bold text-right" title="The first bet on the street, faced with two players left">Bets faced</th>
          <th class="pr-3 py-1 font-bold text-right" title="Average bet faced, as a share of the pot before it">Average size</th>
          <th class="pr-3 py-1 font-bold text-right">Folded</th>
          <th class="pr-3 py-1 font-bold text-right" title="Bet divided by the pot after the bet, averaged over the bets faced">A bluff needs</th>
          <th class="pr-3 py-1 font-bold text-right">Called</th>
          <th class="pr-3 py-1 font-bold text-right">Raised</th>
          <th class="pr-3 py-1 font-bold text-right" title="Acting after the other player checked">Bet when checked to</th>
          <th class="py-1 font-bold text-right" title="First to act on the street">Bet first</th>
        </tr></thead>
        <tbody>
          <tr v-for="(r, i) in pool.rows" :key="r.street" class="border-t border-rule" :data-pool-row="r.street">
            <td class="pr-3 py-1 capitalize">{{ r.street }}</td>
            <td class="pr-3 py-1 text-right">{{ r.faced.n }}</td>
            <td class="pr-3 py-1 text-right">{{ r.faced.n ? pc(r.faced.size / r.faced.n) + " pot" : "–" }}</td>
            <td class="pr-3 py-1 text-right font-bold" :class="clear(reads[i].verdict) ? 'text-accent' : ''" :title="r.faced.n ? `Likely between ${pc(reads[i].low)} and ${pc(reads[i].high)}` : ''">{{ share(r.faced.folds, r.faced.n) }}</td>
            <td class="pr-3 py-1 text-right">{{ r.faced.n ? pc(r.faced.need / r.faced.n) : "–" }}</td>
            <td class="pr-3 py-1 text-right">{{ share(r.faced.calls, r.faced.n) }}</td>
            <td class="pr-3 py-1 text-right">{{ share(r.faced.raises, r.faced.n) }}</td>
            <td class="pr-3 py-1 text-right">{{ share(r.checkedTo.bets, r.checkedTo.n) }}</td>
            <td class="py-1 text-right">{{ share(r.first.bets, r.first.n) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <ul class="mt-2 space-y-1 text-xs" data-pool-readings>
      <li v-for="rd in reads" :key="rd.street" class="flex gap-2" :data-pool-reading="rd.verdict">
        <span class="w-10 shrink-0 font-bold capitalize">{{ rd.street }}</span>
        <span class="flex-1" :class="rd.verdict === 'none' || rd.verdict === 'few' ? 'text-muted' : ''">{{ rd.text }}
          <template v-if="rd.habit"> Closest habit in the setup: <b>{{ habitLabel(rd.habit) }}</b>.</template>
        </span>
        <button v-if="measured(rd)" class="btn-quiet !py-0.5 shrink-0 self-start" :data-pool-solve="rd.street" :title="measured(rd)!.source" @click="emit('solve', measured(rd)!)">Solve against this</button>
      </li>
    </ul>
    <template v-if="others.length">
      <h4 class="mt-3 text-sm font-bold">How they bet and raise</h4>
      <p class="hint mt-1 text-xs">There is no break-even figure for betting or raising, so these are set against a rule of thumb for balanced play, not a solve, and only shown when the count is clearly outside it.</p>
      <ul class="mt-1 space-y-1 text-xs" data-pool-others>
        <li v-for="o in others" :key="o.street + o.kind" class="flex gap-2" :data-pool-other="`${o.street}:${o.kind}:${o.verdict}`">
          <span class="w-10 shrink-0 font-bold capitalize">{{ o.street }}</span>
          <span class="flex-1">{{ o.text }}</span>
          <button v-if="o.habit" class="btn-quiet !py-0.5 shrink-0 self-start" :data-pool-solve="`${o.street}:${o.kind}`" :title="o.habit.source" @click="emit('solve', o.habit)">Solve against this</button>
        </li>
      </ul>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import { LEAKS } from "../../guided/data";
import { habitFromReading, otherReadings, poolHabits, poolReadings, type MeasuredHabit, type PoolReading, type Verdict } from "../../guided/pool";

const props = defineProps<{ text: string }>();
const emit = defineEmits<{ (e: "solve", habit: MeasuredHabit): void }>();
const who = ref("others");
const pool = computed(() => poolHabits(props.text, who.value));
const reads = computed(() => poolReadings(pool.value));
/** players with something to count, the busiest first */
const named = computed(() => pool.value.players.filter((p) => p.decisions > 0).slice(0, 40));
const pc = (x: number) => Math.round(x * 100) + "%";
const share = (made: number, n: number) => (n ? `${pc(made / n)} ${made}/${n}` : "–");
const habitLabel = (id: string) => LEAKS.find((l) => l.id === id)?.label ?? id;
/** whose play the count is of, in words */
const whose = computed(() => (who.value === "others" ? (pool.value.hero ? "Your opponents" : "The other players") : who.value === "all" ? "All players" : who.value));
const measured = (rd: PoolReading) => habitFromReading(rd, whose.value);
const others = computed(() => otherReadings(pool.value, whose.value));
const clear = (v: Verdict) => v === "folds_more" || v === "folds_less";
</script>
