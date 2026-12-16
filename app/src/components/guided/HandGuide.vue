<template>
  <!-- The step-by-step guide to reviewing hands: from a site's file or typed by hand, one hand or a session.
       Shown in the paste panel and on the About page. -->
  <div class="guide-steps" data-hand-guide>
    <h3>1. Get the hands</h3>
    <p><b>Played online:</b> the site saves a hand history file as you play. Find the folder in the site's settings (look for "hand history" or "save my hands"), or ask the site for your hands if it only sends them on request. PokerStars, GGPoker, Winamax, 888poker, partypoker, Americas Cardroom, Ignition and Bovada, iPoker sites and PokerNow logs are read. A file can hold one hand or thousands.</p>
    <p><b>Played live, or no file:</b> type the hands yourself. A hand is a few short lines, written in any notes app, at the table or afterwards:</p>
    <pre class="guide-code">session: 1/2, 9 players, 300 effective

hero BTN AhQh
CO 10, BTN call, BB call
flop Kh 7h 2c: BB check, CO 15, BTN call, BB fold
turn 4s: CO 40, BTN call
river 9h: CO check, BTN 90, CO call

hero BB 7c7d, HJ 450
HJ 8, BB call
flop 7s 5d 2c: BB check, HJ 10, BB raise 30, HJ call
turn Kd: BB 2/3 pot, HJ fold</pre>
    <ul>
      <li><b>The session line</b> is optional and holds for every hand under it: the blinds, the table size, the stacks. Add <code>tournament</code>, <code>ante 1</code>, <code>bb ante 200</code> or <code>straddle 5</code> where they apply.</li>
      <li><b>Every hand starts with your seat and cards:</b> <code>hero BTN AhQh</code>. Anything on the session line can be put here too for one hand, and one seat's stack as <code>CO 450</code>.</li>
      <li><b>Seats:</b> UTG, UTG+1, MP, LJ, HJ, CO, BTN, SB, BB. You can write <code>hero</code> in place of your own seat.</li>
      <li><b>Each action is a seat and what it did:</b> <code>fold</code>, <code>check</code>, <code>call</code>, <code>all-in</code>, or a number. A number is the player's total on that street: <code>CO 10</code> is a raise to 10 before the flop and a bet of 10 after it, and <code>BB raise 30</code> raises to 30. After the flop a bet can be a share of the pot: <code>2/3 pot</code>, <code>75%</code>, <code>pot</code>.</li>
      <li><b>Seats you leave out</b> fold when there is a bet to call and check when there is none. So write every caller, and leave out everyone who folded.</li>
      <li><b>Flop, turn and river</b> lines start with the word and the cards. A hand can stop at any street.</li>
      <li>Lines starting with <code>#</code> are your own notes and are passed over.</li>
    </ul>
    <p>If a line cannot be read, the message names the line and says what to write instead. <i>Write a hand</i> under the box builds the same text by choosing seats, actions and cards.</p>
    <h3>2. Load them</h3>
    <p>On <i>Study a spot</i>, open <i>Paste a hand history</i>. Paste the text into the box and press <i>Load</i>, or use <i>Open a file</i>.</p>
    <ul>
      <li><b>One hand</b> fills in the table, the action before the flop, the stacks, the flop and your cards. Check steps 1 to 4, then <i>Solve this spot</i>. On the result, <i>Your hand</i> prices each decision you made against the solve.</li>
      <li><b>Several hands</b> give a list, the ones where you put in the most after the flop first. <i>Study</i> beside a hand loads that one.</li>
    </ul>
    <h3>3. Review the whole session in one go</h3>
    <p>Under the list, <i>Find the leaks in this session</i> solves the hands one after another and prices every decision you made after the flop.</p>
    <ul>
      <li>Choose how many hands to review (the biggest come first) and press <i>Start</i>. Each hand takes from seconds to minutes, so a long session can run overnight.</li>
      <li><i>One bet size a street</i> makes each solve much quicker, at a small cost in how exactly a mistake is priced. Use it for a first pass.</li>
      <li>It can be stopped at any time. What is done is kept, and <i>Go on</i> picks up where it stopped.</li>
      <li>The result adds up what was given up by street and by kind of mistake, and lists the costliest decisions. <i>Study</i> beside one loads that hand; <i>Practice</i> deals its costliest decision again and again.</li>
    </ul>
    <p>Pots with two or three players at the flop are covered. Hands that ended before the flop are left out, since there is nothing after the flop to price.</p>
  </div>
</template>

<style scoped>
.guide-steps h3 { @apply mt-3 mb-1 font-bold text-base; }
.guide-steps h3:first-child { @apply mt-0; }
.guide-steps p { @apply mt-1.5 text-sm; }
.guide-steps ul { @apply mt-1.5 list-disc space-y-1 pl-5 text-sm; }
.guide-code { @apply mt-2 overflow-x-auto border border-rule bg-paper p-2 font-mono text-xs leading-relaxed; }
.guide-steps code { @apply font-mono text-[0.85em] border border-rule px-1; }
</style>
