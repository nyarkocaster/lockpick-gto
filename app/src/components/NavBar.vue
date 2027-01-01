<template>
  <nav
    class="metal-bar sticky flex top-0 z-30 w-full h-10 px-4 justify-center text-gray-50 font-body"
  >
    <div class="busy-bar" :class="activity.busy && !activity.solve ? 'on' : ''" aria-hidden="true"></div>
    <div class="grid w-full h-full items-stretch" style="grid-template-columns: minmax(max-content, 1fr) auto minmax(max-content, 1fr)">
      <div class="flex items-center order-1">
        <div class="pr-3 whitespace-nowrap">
          <button class="brand" title="Lockpick GTO" tabindex="-1" @pointerenter="playBrand" @click="playBrand">
            <span ref="brandBox" class="fx"><LogoMark ref="logo" data-grain-skip /><span class="chrome-text text-lg font-display font-extrabold tracking-tight">Lockpick</span><span class="gto">GTO</span></span>
          </button>
          <span class="gto beta">BETA</span>
        </div>
        <!-- the slot is always there, so the page buttons do not move when a solve starts -->
        <div class="solve-slot">
          <button v-if="activity.solve" class="solve-pill" :title="`${activity.solve.label}. ${activity.solve.detail} Click to see it.`" @click="store.navView = activity.solve.view ?? 'builder'; activity.solve.open?.()">
            <span class="thinking" aria-hidden="true"><i></i><i></i><i></i></span>
            <span class="hidden 2xl:inline truncate">{{ activity.solve.label }}</span>
            <span class="tabular-nums opacity-90 ml-auto">{{ Math.round(activity.solve.pct) }}%<span class="hidden 2xl:inline"> · {{ activity.solve.clock }}</span></span>
          </button>
        </div>
      </div>

      <div class="flex justify-end h-full items-center order-3">
        <button class="tab" :class="settingsOpen ? 'nav-on' : ''" :aria-expanded="settingsOpen" title="Settings: the look, chart colours, Pro view and the finished-solve sound" data-settings-open @pointerenter="form($event)" @focus="form($event)" @click.stop="settingsOpen = !settingsOpen">
          <span class="fx"><NavIcon name="settings" /><span class="lb">Settings</span></span>
          <span v-if="store.proMode" class="ml-2 text-[10px] font-bold tracking-wide px-1.5 py-0.5" style="background: #c9a13d; color: #1e1d1b">PRO</span>
        </button>
        <a
          href="https://github.com/nyarkocaster/lockpick-gto"
          class="flex px-3 h-full items-center font-semibold hover:bg-white/10" title="The project on GitHub"
          target="_blank"
        >
          <img
            src="../assets/GitHub-Mark-Light-32px.png"
            class="inline-block w-5 h-5 xl:mr-2.5"
          />
          <span class="hidden 2xl:inline">GitHub</span>
        </a>
      </div>

      <div ref="tabsEl" class="flex h-full gap-0.5 xl:gap-1.5 justify-center order-2">
        <template v-for="t in TABS" :key="t.id">
          <button v-if="t.id !== 'result' || store.lastResult" class="tab" :class="t.on() ? 'nav-on' : ''" @pointerenter="form($event)" @focus="form($event)" @click="t.go()">
            <span class="fx"><NavIcon :name="t.icon" /><span class="lb">{{ t.label }}</span></span>
          </button>
        </template>
      </div>
    </div>
    <SettingsPanel v-if="settingsOpen" @close="settingsOpen = false" />
    <ReportDialog v-if="reportOpen" />
  </nav>
</template>

<script setup lang="ts">
import { watch, ref, onMounted, onBeforeUnmount, nextTick } from "vue";
import { useStore } from "../store";
import { activity } from "../guided/activity";
import NavIcon from "./NavIcon.vue";
import LogoMark from "./LogoMark.vue";
import { formIn } from "../guided/grain";
import { applyColours } from "../guided/palette";
import SettingsPanel from "./SettingsPanel.vue";
import ReportDialog from "./ReportDialog.vue";
import { reportOpen } from "../guided/report";

const store = useStore();

// ---- the page tabs
type IconName = "study" | "result" | "library" | "practice" | "rules" | "tools" | "about";
const TABS: { id: string; label: string; icon: IconName; on: () => boolean; go: () => void }[] = [
  { id: "builder", label: "Study a spot", icon: "study", on: () => store.navView === "builder", go: () => (store.navView = "builder") },
  { id: "result", label: "Result", icon: "result", on: () => store.navView === "guided" || store.navView === "threeway", go: () => { if (store.lastResult) store.navView = store.lastResult; } },
  { id: "library", label: "Library", icon: "library", on: () => store.navView === "library", go: () => (store.navView = "library") },
  { id: "practice", label: "Practice", icon: "practice", on: () => store.navView === "practice", go: () => (store.navView = "practice") },
  { id: "rules", label: "Rules", icon: "rules", on: () => store.navView === "rules", go: () => (store.navView = "rules") },
  { id: "pushfold", label: "Tools", icon: "tools", on: () => store.navView === "pushfold", go: () => (store.navView = "pushfold") },
  { id: "about", label: "About", icon: "about", on: () => store.navView === "about", go: () => (store.navView = "about") },
];
// pointing at a tab forms its picture and name from grains; pointing at the name plays the logo's scene too
const form = (e: Event) => { const box = (e.currentTarget as HTMLElement).querySelector<HTMLElement>(".fx"); if (box) formIn(box, 700); };
const brandBox = ref<HTMLElement | null>(null); const logo = ref<InstanceType<typeof LogoMark> | null>(null);
function playBrand() { if (brandBox.value && !brandBox.value.classList.contains("forming")) { formIn(brandBox.value, 1000); logo.value?.play(1000); } }
// the marker under a tab: a whole number of blocks as wide as that tab's own picture and name
const tabsEl = ref<HTMLElement | null>(null);
function fitMarkers() {
  document.querySelectorAll<HTMLElement>("nav.metal-bar .tab").forEach((b) => {
    const fx = b.querySelector<HTMLElement>(".fx"); if (!fx) return;
    const bb = b.getBoundingClientRect(), fb = fx.getBoundingClientRect(); if (!fb.width) return;
    const n = Math.max(3, Math.floor((fb.width + 3) / 10));
    b.style.setProperty("--n", String(n)); b.style.setProperty("--mw", `${n * 10}px`); b.style.setProperty("--ml", `${fb.left - bb.left + (fb.width - (n * 10 - 3)) / 2}px`);
  });
}
watch(() => store.lastResult, () => void nextTick(fitMarkers));
onMounted(() => { fitMarkers(); window.addEventListener("resize", fitMarkers); void document.fonts?.ready.then(() => { fitMarkers(); playBrand(); }); });
onBeforeUnmount(() => window.removeEventListener("resize", fitMarkers));
const applyTheme = () => { document.documentElement.classList.toggle("dark", store.theme === "dark"); };
const applyPro = () => { document.documentElement.classList.toggle("pro", store.proMode); };
// Settings opens under the bar; a click anywhere else, or Esc, closes it
const settingsOpen = ref(false);
const outside = (e: MouseEvent) => { if (settingsOpen.value && !(e.target as HTMLElement)?.closest?.("[data-settings], [data-settings-open]")) settingsOpen.value = false; };
const esc = (e: KeyboardEvent) => { if (e.key === "Escape" && settingsOpen.value) settingsOpen.value = false; };
onMounted(() => { window.addEventListener("mousedown", outside); window.addEventListener("keydown", esc); });
onBeforeUnmount(() => { window.removeEventListener("mousedown", outside); window.removeEventListener("keydown", esc); });
applyTheme();
applyPro();
applyColours();
watch(() => activity.busy || !!activity.solve, (on) => document.documentElement.classList.toggle("is-busy", on));
</script>

<style scoped>
/* a fixed width at each window size: the figures change inside it and nothing around it moves */
.solve-slot { @apply w-[5.25rem] xl:w-[9.5rem] 2xl:w-[17rem] shrink-0; }
.solve-pill { @apply flex items-center gap-2 px-2.5 h-7 w-full rounded-full text-sm font-semibold text-white bg-white/10 border border-white/20 hover:bg-white/20 whitespace-nowrap overflow-hidden; }
.brand { @apply inline-flex items-baseline align-baseline cursor-default; }
.brand .fx { @apply inline-flex items-baseline; }
.brand :deep(.logomark) { align-self: center; margin-right: 0.4rem; }
/* the two small words sit on the name's own baseline, in the same letters */
.gto { @apply ml-1.5 text-[10px] font-bold; letter-spacing: 0.14em; color: #c9a13d; }
.beta { color: rgb(160 156 146); }
.tab { --bar: rgb(30 29 27); @apply relative flex items-center h-full px-2.5 xl:px-3 whitespace-nowrap; color: #cfcbc0; }
.tab:hover, .tab.nav-on { color: #f4f1e8; }
.lb { @apply font-semibold text-[15px]; }
:deep(.navicon) { flex-shrink: 0; width: 22px; height: 22px; }
.fx { @apply relative inline-flex items-center gap-2 whitespace-nowrap; }
/* while the grains play, the real picture and name are there but unseen (so the name can still be read out) */
.fx.forming > :not(canvas):not([data-grain-skip]) { opacity: 0; }
/* the marker: blocks that come on one after another from the left; `--n`, `--mw` and `--ml` are fitted by the script */
.tab::after { content: ""; position: absolute; bottom: 1px; left: var(--ml, 10px); width: var(--mw, 80px); height: 4px; pointer-events: none;
  background: repeating-linear-gradient(90deg, #c9a13d 0 7px, transparent 7px 10px); clip-path: inset(0 100% 0 0); transition: clip-path calc(var(--n, 8) * 50ms) steps(var(--n, 8), end); }
.tab:hover::after, .tab.nav-on::after { clip-path: inset(0 0 0 0); }
@media (prefers-reduced-motion: reduce) { .tab::after { transition: none; } }
</style>
