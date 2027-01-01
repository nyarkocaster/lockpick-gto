<template>
  <!-- Rules: a map of the spots of a heads-up hand after the flop, and the rule on a spot with the narrower rules
       built on it. Every spot and every rule is open from the start; nothing is ranked or locked. -->
  <div class="h-full overflow-hidden bg-paper text-ink font-body" data-rules>
    <div class="h-full mx-auto px-6 pt-4 pb-3 flex flex-col max-w-[1560px]">
      <RuleView v-if="open" :rule="open" :pot="pot" @open="go" @map="openId = ''" />
      <RuleMap v-else v-model:pot="pot" v-model:flop-end="flopEnd" v-model:turn-end="turnEnd" v-model:picked="picked" @open="go" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from "vue";
import RuleMap from "./RuleMap.vue";
import RuleView from "./RuleView.vue";
import { ruleById } from "../../guided/rules/library";
import type { SpotAt } from "../../guided/rules/rule";
// where the reader is on the map is kept here, so coming back from a rule finds the map as it was left
const pot = ref("pot:raised"); const flopEnd = ref(""); const turnEnd = ref(""); const picked = ref<SpotAt | null>(null);
const openId = ref(""); const open = computed(() => (openId.value ? ruleById(openId.value) : undefined));
function go(id: string) { openId.value = id; }
</script>
