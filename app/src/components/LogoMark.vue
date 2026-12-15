<template>
  <svg ref="el" class="logomark" :class="playing ? 'play' : ''" :style="{ '--lgd': ms + 'ms' }" width="24" height="24" viewBox="0 0 512 512" aria-hidden="true"><rect width="512" height="512" rx="112" fill="#262522"/><rect x="70" y="255" width="372" height="6" fill="#a67c1f"/><clipPath id="lgclip-nav"><rect width="512" height="512" rx="112"/></clipPath><g clip-path="url(#lgclip-nav)"><g class="lg-pick"><path d="M60 440 L366 440 Q402 440 402 414" fill="none" stroke="#e7e4dc" stroke-width="14" stroke-linecap="round"/></g><g class="lg-pin lg-p1"><rect x="74" y="120" width="72" height="130" rx="12" fill="#c9a13d"/><g transform="translate(77.50,152.50) scale(0.65)" fill="#262522"><path d="M50 10C78 35 88 47 88 58C88 68 80 74 71 74C62 74 54 68 50 60C46 68 38 74 29 74C20 74 12 68 12 58C12 47 22 35 50 10Z"/><path d="M46 50C46 70 43 82 36 90L64 90C57 82 54 70 54 50Z"/></g><rect x="74" y="266" width="72" height="84" rx="12" fill="#e7e4dc"/></g><g class="lg-pin lg-p2"><rect x="171" y="120" width="72" height="130" rx="12" fill="#c9a13d"/><g transform="translate(174.50,152.50) scale(0.65)" fill="#262522"><path d="M50 90C22 65 12 49 12 33C12 19 22 10 32 10C41 10 47 16 50 24C53 16 59 10 68 10C78 10 88 19 88 33C88 49 78 65 50 90Z"/></g><rect x="171" y="266" width="72" height="126" rx="12" fill="#e7e4dc"/></g><g class="lg-pin lg-p3"><rect x="269" y="120" width="72" height="130" rx="12" fill="#c9a13d"/><g transform="translate(272.50,152.50) scale(0.65)" fill="#262522"><path d="M50 10L80 50L50 90L20 50Z"/></g><rect x="269" y="266" width="72" height="64" rx="12" fill="#e7e4dc"/></g><g class="lg-pin lg-p4"><rect x="366" y="120" width="72" height="130" rx="12" fill="#c9a13d"/><g transform="translate(369.50,152.50) scale(0.65)" fill="#262522"><circle cx="50" cy="27" r="17"/><circle cx="31" cy="55" r="17"/><circle cx="69" cy="55" r="17"/><path d="M50 27L31 55L69 55Z"/><path d="M46 50C46 70 43 82 36 90L64 90C57 82 54 70 54 50Z"/></g><rect x="366" y="266" width="72" height="106" rx="12" fill="#e7e4dc"/></g></g></svg>
</template>

<script setup lang="ts">
// The logo with its parts apart, so it can play a small scene: the pick slides in under the pins and the four pins
// lift into place one after another, ending as the logo is drawn. `play(ms)` runs it over that many milliseconds.
import { ref } from "vue";
const el = ref<SVGSVGElement | null>(null); const playing = ref(false); const ms = ref(1000);
let timer = 0;
function play(duration = 1000) {
  if (typeof matchMedia !== "undefined" && matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  ms.value = duration; playing.value = false; void el.value?.getBoundingClientRect();
  requestAnimationFrame(() => { playing.value = true; window.clearTimeout(timer); timer = window.setTimeout(() => (playing.value = false), duration + 80); });
}
defineExpose({ play });
</script>

<style>
.logomark { border-radius: 5px; overflow: hidden; flex-shrink: 0; }
.logomark.play .lg-pick { animation: lg-pick var(--lgd, 1s) cubic-bezier(0.3, 0.7, 0.3, 1) both; }
.logomark.play .lg-p1 { animation: lg-pin1 var(--lgd, 1s) ease-out both; }
.logomark.play .lg-p2 { animation: lg-pin2 var(--lgd, 1s) ease-out both; }
.logomark.play .lg-p3 { animation: lg-pin3 var(--lgd, 1s) ease-out both; }
.logomark.play .lg-p4 { animation: lg-pin4 var(--lgd, 1s) ease-out both; }
@keyframes lg-pick { 0% { transform: translateX(-400px); } 55% { transform: translateX(0); } 66% { transform: translateX(-14px); } 78%, 100% { transform: translateX(0); } }
@keyframes lg-pin1 { 0%, 22% { transform: translateY(30px); } 40%, 100% { transform: none; } }
@keyframes lg-pin2 { 0%, 36% { transform: translateY(30px); } 54%, 100% { transform: none; } }
@keyframes lg-pin3 { 0%, 50% { transform: translateY(30px); } 68%, 100% { transform: none; } }
@keyframes lg-pin4 { 0%, 64% { transform: translateY(30px); } 84%, 100% { transform: none; } }
</style>
