import { RULES, ruleById } from "../src/guided/rules/library";
import { problems, type Rule } from "../src/guided/rules/rule";
import { term } from "../src/guided/rules/vocab";
import { spotCount, spotKey, spotWords, rulesAt, ruleBeyond, rulesInOrder, childrenOf, trail, viewChain, libraryProblems, DECISIONS, ENDS } from "../src/guided/rules/map";
let fails = 0; const ok = (name: string, pass: boolean, got?: unknown) => { if (!pass) { fails++; console.log("FAIL " + name, got === undefined ? "" : JSON.stringify(got)); } };
const POT = "pot:raised";
// the size of the map
const n = spotCount(); ok("6 flop, 24 turn, 96 river spots", n.flop === 6 && n.turn === 24 && n.river === 96 && n.all === 126, n);
ok("six decisions and four ways on", DECISIONS.length === 6 && ENDS.length === 4);
// every rule is sound, alone and together
for (const r of RULES) ok(`rule ${r.id} has no problems`, problems(r, (id) => !!term(id)).length === 0, problems(r, (id) => !!term(id)));
ok("the rules hang together", libraryProblems(RULES).length === 0, libraryProblems(RULES));
// rules on spots
const river = { street: "river" as const, before: ["ip_bet_called", "checked_through"], decision: "ip_checked_to" };
ok("the first rule sits on its river spot", rulesAt(RULES, river, POT).map((r) => r.id).join() === "river-bluff-ip-after-check-through", rulesAt(RULES, river, POT).map((r) => r.id));
ok("narrower rules are not listed on the spot itself", !rulesAt(RULES, river, POT).some((r) => r.parent));
ok("no rule on that spot in a limped pot", rulesAt(RULES, river, "pot:limped").length === 0);
ok("a flop spot has its rule", rulesAt(RULES, { street: "flop", before: [], decision: "ip_checked_to" }, POT)[0]?.id === "flop-bet-ip-checked-to");
ok("an empty spot has none", rulesAt(RULES, { street: "turn", before: ["checked_through"], decision: "oop_first" }, POT).length === 0);
ok("a rule lies beyond check, bet, call", ruleBeyond(RULES, ["ip_bet_called"], POT) && ruleBeyond(RULES, ["ip_bet_called", "checked_through"], POT));
ok("none beyond a checked flop", !ruleBeyond(RULES, ["checked_through"], POT));
const order = rulesInOrder(RULES, POT).map((r) => r.id);
ok("base rules in the order the hand is played", order.join() === "flop-bet-ip-checked-to,flop-facing-bet-oop,river-bluff-ip-after-check-through,river-third-bet-ip", order);
ok("the spot in words", spotWords(river) === "Flop: check, bet, call · Turn: checked through · River: in position, checked to", spotWords(river));
ok("keys differ by how the turn ended", spotKey(river) !== spotKey({ ...river, before: ["ip_bet_called", "ip_bet_called"] }));
// narrower rules
const kids = childrenOf(RULES, "river-bluff-ip-after-check-through");
ok("three questions under the first rule", kids.map((k) => k.ask).join("|") === "What size?|Which hands with nothing become the bluffs?|Which boards change it?", kids.map((k) => k.ask));
ok("two flop rules under one question", childrenOf(RULES, "flop-bet-ip-checked-to").length === 1 && childrenOf(RULES, "flop-bet-ip-checked-to")[0].rules.length === 2);
const size = ruleById("river-size-ip-after-check-through")!, short = ruleById("river-size-short-stack-ip-after-check-through")!, base = ruleById("river-bluff-ip-after-check-through")!;
ok("the trail of a rule two levels down", trail(RULES, short).map((r) => r.id).join() === "river-bluff-ip-after-check-through,river-size-ip-after-check-through", trail(RULES, short).map((r) => r.id));
ok("a base rule has no trail", trail(RULES, base).length === 0);
const vc = viewChain(RULES, size);
ok("a narrower rule shows the chart above with its own bubbles in place", vc.length === base.chain.length && vc.filter((x) => x.state === "own").length === 3, vc.map((x) => [x.slot, x.state]));
ok("its bubbles stand where the ones they build on stood", vc[0].state === "own" && vc[0].slot === "balanced" && vc[0].was?.title === base.chain[0].title && vc.find((x) => x.slot === "bluff_all")?.state === "own");
ok("the rest is carried down unchanged", vc.find((x) => x.slot === "pool")?.state === "same" && vc.find((x) => x.slot === "pool")?.bubble.title === base.chain.find((b) => b.id === "pool")!.title);
const vs = viewChain(RULES, short);
ok("two levels down: one own bubble, the size rule's carried down", vs.filter((x) => x.state === "own").length === 1 && vs[0].was?.title === size.chain[0].title && vs.find((x) => x.slot === "price")?.bubble.title === size.chain[1].title, vs.map((x) => [x.slot, x.state, x.bubble.title.slice(0, 20)]));
ok("a base rule's chart is its own", viewChain(RULES, base).every((x) => x.state === "own"));
// what is wrong is caught
const bad: Rule[] = [{ ...size, id: "x", parent: "nowhere" }, { ...size, id: "y", asks: undefined }, { ...base, id: "z", at: { street: "river", before: ["checked_through"], decision: "jump" } }, { ...size, id: "w", chain: [{ ...size.chain[0], over: "nothing_there" }] }, base, size];
const lp = libraryProblems(bad); ok("problems between rules are caught", lp.length >= 5 && lp.some((p) => p.includes("not there")) && lp.some((p) => p.includes("unknown decision")) && lp.some((p) => p.includes("earlier streets")) && lp.some((p) => p.includes("does not have")), lp);
console.log(fails ? `${fails} FAILED` : "rule map: all passed"); if (fails) process.exit(1);
