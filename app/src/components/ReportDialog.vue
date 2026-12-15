<template>
  <div class="fixed inset-0 z-[70] flex items-center justify-center bg-ink/40 p-4 font-body" data-report @click.self="close" @keydown.esc.stop="close">
    <div class="bg-surface text-ink border border-rule p-4 w-[640px] max-w-full max-h-full overflow-y-auto" role="dialog" aria-modal="true" aria-label="Report a problem">
      <div class="flex items-center justify-between gap-3">
        <h2 class="font-display font-extrabold text-lg">Report a problem</h2>
        <button class="r-btn" @click="close">Close</button>
      </div>
      <p class="text-sm mt-1">Say what happened in the first lines. The rest is filled in for you: the version, this computer, and what is open. <b>Nothing is sent by the program.</b> Copy the report and paste it where reports go.</p>
      <textarea ref="box" v-model="text" class="mt-3 w-full h-72 border border-rule bg-paper text-ink p-2 text-[13px] leading-snug font-mono" aria-label="The report" data-report-text></textarea>
      <div class="mt-3 flex flex-wrap items-center gap-2">
        <button class="r-go" data-report-copy @click="copy()">Copy the report</button>
        <button v-for="p in REPORT_PLACES" :key="p.id" class="r-btn" :title="p.how" :data-report-open="p.id" @click="copy(p.url)">Copy, and open {{ p.name }}</button>
        <span v-if="note" class="text-sm font-bold text-accent" role="status">{{ note }}</span>
      </div>
      <p class="text-xs text-muted mt-2">On Discord: paste the report as a new post in the bug-reports channel. On GitHub (needs a free account): paste it into the box and add a title. A screenshot helps: Windows key + Shift + S takes one.</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { nextTick, onMounted, ref } from "vue";
import { useStore } from "../store";
import { REPORT_PLACES, buildReport, reportOpen } from "../guided/report";

const store = useStore();
const PAGES: Record<string, string> = { builder: "Study a spot", guided: "Result", library: "Library", practice: "Practice", tools: "Tools", about: "About" };
const text = ref(buildReport({
  page: PAGES[store.navView] ?? String(store.navView), look: store.theme === "dark" ? "night" : "light", pro: store.proMode,
  results: store.tabs.filter((t) => t.ready).map((t) => ({ title: t.full || t.title, players: t.kind === "two" ? 2 : 3, shown: t.id === store.activeTab || t.id === store.splitTab })),
}));
const note = ref(""); const box = ref<HTMLTextAreaElement | null>(null);
const close = () => { reportOpen.value = false; };
async function copy(url?: string) {
  try { await navigator.clipboard.writeText(text.value); note.value = url ? "Copied. Paste it into the page that opens." : "Copied."; }
  catch { box.value?.select(); note.value = "Could not copy by itself: the text is selected, press Ctrl+C."; }
  if (url) window.open(url, "_blank");
}
onMounted(() => nextTick(() => { const b = box.value; if (b) { b.focus(); const at = b.value.indexOf("(write here)"); if (at >= 0) b.setSelectionRange(at, at + 12); } }));
</script>

<style scoped>
.r-btn { @apply px-3 py-1.5 border border-rule bg-surface text-sm font-bold hover:border-felt; }
.r-go { @apply px-3 py-1.5 border border-gold bg-gold-hi text-sm font-bold; color: rgb(var(--on-gold)); }
</style>
