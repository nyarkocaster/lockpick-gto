<template>
  <svg class="navicon" viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" v-html="ICONS[name]"></svg>
</template>

<script setup lang="ts">
// The menu bar's pictures, drawn in the manner of engraved book ornaments: thin even lines, nothing filled. Each is a
// thing: an open book (Study a spot), scales (Result), three books (Library), two cards (Practice), a rule branching in two (Rules), an old key
// (Tools), a seal with an i (About), a clock wheel (Settings). `--bar` is the bar's own colour, for the card in front.
defineProps<{ name: keyof typeof ICONS }>();
</script>
<script lang="ts">
const ICONS = {
  study: `<path d="M3 6.5c2.6-1 5.6-.9 9 .9 3.4-1.8 6.4-1.9 9-.9v12c-2.6-1-5.6-.9-9 .9-3.4-1.8-6.4-1.9-9-.9z"/><path d="M12 7.4v12"/><path d="M5.4 9.7c1.5-.4 3-.3 4.4.3M5.4 12.3c1.5-.4 3-.3 4.4.3M5.4 14.9c1.5-.4 3-.3 4.4.3M14.2 10c1.4-.6 2.9-.7 4.4-.3M14.2 12.6c1.4-.6 2.9-.7 4.4-.3M14.2 15.2c1.4-.6 2.9-.7 4.4-.3" stroke-width="1"/>`,
  result: `<circle cx="12" cy="3.6" r="1"/><path d="M12 4.6V19M8 20.2h8M9.5 19h5"/><path d="M5 7.6l7-1.6 7 1.6"/><path d="M5 7.6l-2.6 5.6h5.2zM19 7.6l-2.6 5.6h5.2z" stroke-width="1"/><path d="M2.2 13.2a2.8 2.3 0 0 0 5.6 0zM16.2 13.2a2.8 2.3 0 0 0 5.6 0z"/>`,
  library: `<path d="M4.6 6.2h4.6v13.2H4.6zM9.2 3.8h5.2v15.6H9.2zM14.4 7.6h4.8v11.8h-4.8z"/><path d="M2.6 19.6h18.8"/><path d="M4.6 9h4.6M9.2 6.8h5.2M14.4 10.4h4.8" stroke-width="1"/>`,
  practice: `<g transform="rotate(-13 10 11)"><rect x="5" y="4.2" width="9" height="13.2" rx="1.3"/></g><g transform="rotate(9 15 12.5)"><rect x="10" y="5.8" width="9" height="13.2" rx="1.3" fill="var(--bar)"/><path d="M14.5 9.4c-1.6 1.5-2.5 2.5-2.5 3.6 0 .9.7 1.4 1.3 1.4.5 0 .9-.2 1.1-.6-.1.8-.3 1.3-.8 1.7h1.8c-.5-.4-.7-.9-.8-1.7.2.4.6.6 1.1.6.6 0 1.3-.5 1.3-1.4 0-1.1-.9-2.1-2.5-3.6z" fill="currentColor" stroke="none"/></g>`,
  tools: `<circle cx="7.4" cy="7.4" r="4.2" stroke-width="1.9"/><circle cx="7.4" cy="7.4" r="1.1" fill="currentColor" stroke="none"/><path d="M10.4 10.4l9.8 9.8" stroke-width="2"/><path d="M14.6 14.6l2.8-2.8M17.6 17.6l2.8-2.8" stroke-width="2" stroke-linecap="butt"/>`,
  rules: `<circle cx="5.6" cy="12" r="2.3"/><circle cx="18.4" cy="5.6" r="2.3"/><circle cx="18.4" cy="18.4" r="2.3"/><path d="M7.9 12h3.2M11.1 12c2.2 0 2.2-6.4 5-6.4M11.1 12c2.2 0 2.2 6.4 5 6.4"/>`,
  about: `<circle cx="12" cy="12" r="9"/><path d="M12 10.6v5.8M10.5 16.4h3M10.6 10.6H12"/><circle cx="12" cy="7.6" r=".9" fill="currentColor" stroke="none"/>`,
  settings: `<circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2.2"/><path d="M12 2.6v3.4M12 18v3.4M2.6 12H6M18 12h3.4M5.35 5.35l2.4 2.4M16.25 16.25l2.4 2.4M5.35 18.65l2.4-2.4M16.25 7.75l2.4-2.4" stroke-width="2.4" stroke-linecap="butt"/><path d="M12 9.8V8.2M12 15.8v-1.6M9.8 12H8.2M15.8 12h-1.6" stroke-width=".9"/>`,
};
</script>
