<template>
  <svg ref="el" class="logomark" :class="playing ? 'play' : ''" :style="{ '--lgd': ms + 'ms' }" width="24" height="24" viewBox="0 0 512 512" aria-hidden="true"><rect width="512" height="512" rx="112" fill="#262522"/><rect x="70" y="255" width="372" height="6" fill="#a67c1f"/><clipPath id="lgclip-nav"><rect width="512" height="512" rx="112"/></clipPath><g clip-path="url(#lgclip-nav)"><g class="lg-pick"><path d="M60 440 L366 440 Q402 440 402 414" fill="none" stroke="#e7e4dc" stroke-width="14" stroke-linecap="round"/></g><g class="lg-pin lg-p1"><rect x="74" y="120" width="72" height="130" rx="12" fill="#c9a13d"/><path transform="translate(81.0,156.3) scale(0.1133)" fill="#262522" d="M256 70 C256 70 92 205 92 300 C92 362 138 394 182 394 C216 394 240 376 250 354 C246 404 228 434 198 452 L314 452 C284 434 266 404 262 354 C272 376 296 394 330 394 C374 394 420 362 420 300 C420 205 256 70 256 70 Z"/><rect x="74" y="266" width="72" height="84" rx="12" fill="#e7e4dc"/></g><g class="lg-pin lg-p2"><rect x="171" y="120" width="72" height="130" rx="12" fill="#c9a13d"/><path transform="translate(178.0,157.0) scale(0.580)" fill="#262522" d="M50 88 C20 62 6 46 6 30 C6 16 17 8 28 8 C38 8 46 14 50 22 C54 14 62 8 72 8 C83 8 94 16 94 30 C94 46 80 62 50 88 Z"/><rect x="171" y="266" width="72" height="126" rx="12" fill="#e7e4dc"/></g><g class="lg-pin lg-p3"><rect x="269" y="120" width="72" height="130" rx="12" fill="#c9a13d"/><path fill="#262522" d="M305 157.0 L327.04 186 L305 215.0 L282.96 186 Z"/><rect x="269" y="266" width="72" height="64" rx="12" fill="#e7e4dc"/></g><g class="lg-pin lg-p4"><rect x="366" y="120" width="72" height="130" rx="12" fill="#c9a13d"/><g fill="#262522"><circle cx="402" cy="173.24" r="12.18"/><circle cx="389.24" cy="190.64" r="12.18"/><circle cx="414.76" cy="190.64" r="12.18"/><path d="M402 186 L410.12 212.68 L393.88 212.68 Z"/></g><rect x="366" y="266" width="72" height="106" rx="12" fill="#e7e4dc"/></g></g></svg>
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
