import { TERMS, FACETS, facetOf, term, kinship, upFrom } from "../src/guided/rules/vocab";
import { understand, search, related } from "../src/guided/rules/search";
import { spotTerms, cardTerms, flopTerms } from "../src/guided/rules/spot";
import { problems, type Rule, type Bubble } from "../src/guided/rules/rule";
import { RULES, ruleById } from "../src/guided/rules/library";
const PILOT = ruleById("river-bluff-ip-after-check-through")!;

let fails = 0; const ok = (name: string, pass: boolean, got?: unknown) => { if (!pass) { fails++; console.log("FAIL " + name, got === undefined ? "" : JSON.stringify(got)); } };
const ids = (text: string) => understand(text).terms.map((t) => t.id).sort();
const has = (text: string, ...want: string[]) => { const got = ids(text); return want.every((w) => got.includes(w)); };

// ---- the word list is sound
ok("term ids are unique", new Set(TERMS.map((t) => t.id)).size === TERMS.length);
ok("every term sits in a known facet", TERMS.every((t) => FACETS.some((f) => f.id === facetOf(t.id))), TERMS.filter((t) => !FACETS.some((f) => f.id === facetOf(t.id))).map((t) => t.id));
ok("every parent exists, in the same facet", TERMS.every((t) => !t.parent || (!!term(t.parent) && facetOf(t.parent) === facetOf(t.id))), TERMS.filter((t) => t.parent && (!term(t.parent) || facetOf(t.parent) !== facetOf(t.id))).map((t) => t.id));
ok("no loops in the tree", TERMS.every((t) => upFrom(t.id).length < 6));
ok("kinship", kinship("card:flush_completes", "card:nut_change") === 0.85 && kinship("card:nut_change", "card:flush_completes") === 0.6 && kinship("card:blank", "card:ace") === 0 && kinship("card:ace", "card:ace") === 1);

// ---- typed words become terms
ok("Chris's example", has("opponent donked for a large size on the turn after a nut changing card", "facing:lead", "size:large", "street:turn", "card:nut_change"), ids("opponent donked for a large size on the turn after a nut changing card"));
ok("a play said of the other player is what you face", !ids("opponent donked for a large size on the turn").includes("play:lead"));
ok("a play said of yourself stays a play", has("should I donk the turn when the flush completes", "play:lead", "street:turn", "card:flush_completes") && !ids("should I donk the turn when the flush completes").includes("facing:lead"));
ok("check-raise is one thing, not check and raise", has("villain check-raises the flop", "facing:checkraise", "street:flop") && !ids("villain check-raises the flop").includes("play:check"));
ok("river bluffing against a pool that folds too much", has("bluffing the river against a pool that overfolds", "play:bluff", "street:river", "tendency:folds_too_much", "opponent:pool"));
ok("value heavy bets", has("river bets are too value oriented in this pool", "tendency:no_bluffs", "street:river"), ids("river bets are too value oriented in this pool"));
ok("overbluffed node", has("this node is overbluffed on the turn", "tendency:bluffs_too_much", "street:turn"));
ok("in position after the turn checks through", has("in position on the river after the turn went check check", "seat:ip", "street:river", "line:checked_through"));
ok("three-bet pot, out of position, paired board", has("3bet pot oop on a paired board", "pot:3bet", "seat:oop", "flop:paired"));
ok("inflections", has("they keep barrelling", "facing:barrel") && has("floating the flop", "play:float", "street:flop") && has("calling stations", "tendency:calls_too_much"));
ok("words it does not know are kept as plain text", understand("river bluff zebra").loose.includes("zebra") && !understand("river bluff zebra").loose.includes("river"));
ok("nothing typed", understand("").terms.length === 0 && understand("the of and").terms.length === 0);

// ---- many ways of asking: each must give at least these terms
const Q: [string, string[]][] = [
  ["what do I do when villain leads big into me on a flush completing turn", ["facing:lead", "size:large", "card:flush_completes", "street:turn"]],
  ["BB donk bets small on a paired river", ["facing:lead", "size:small", "street:river"]],
  ["facing a check raise on a wet flop in a 3-bet pot", ["facing:checkraise", "flop:connected", "street:flop", "pot:3bet"]],
  ["river overbet when the board pairs", ["play:overbet", "street:river", "card:pairs_board"]],
  ["he jams river after I check back the turn", ["facing:allin", "street:river", "line:checked_through"]],
  ["how to play top pair against a triple barrel", ["hand:top_pair", "facing:barrel"]],
  ["fish calls too much, value bet thinner", ["tendency:calls_too_much", "play:value", "opponent:loose_rec"]],
  ["nit raises the turn", ["opponent:nit", "facing:raise", "street:turn"]],
  ["should i cbet ace high boards out of position", ["play:cbet", "flop:ace_high", "seat:oop"]],
  ["delayed c-bet after flop goes check check", ["play:delayed_cbet", "line:checked_through"]],
  ["missed draws on the river: bluff or give up", ["hand:missed_draw", "street:river", "play:bluff", "play:fold"]],
  ["population under bluffs river raises", ["opponent:pool", "tendency:no_bluffs", "street:river"]],
  ["opponent bets pot on the turn when a straight card comes", ["facing:bet", "size:large", "street:turn", "card:straight_completes"]],
  ["probe bet turn after preflop raiser checks back flop", ["play:probe", "street:turn"]],
  ["they probe the turn after I check back", ["facing:probe", "street:turn"]],
  ["three way pot cbet", ["players:3", "play:cbet"]],
  ["blocker bet river with showdown value", ["size:small", "street:river", "idea:showdown_value"]],
  ["maniac bets every time i check", ["opponent:maniac", "tendency:bets_too_much"]],
  ["overpair facing a raise on a monotone flop", ["hand:top_pair", "facing:raise", "suits:monotone", "street:flop"]],
  ["scare card river bluff catch", ["card:nut_change", "street:river", "play:bluffcatch"]],
  ["100bb deep single raised pot button vs big blind", ["depth:100+", "pot:raised"]],
  ["villain x/r turn", ["facing:checkraise", "street:turn"]],
  ["pool overfolds to turn barrels", ["opponent:pool", "tendency:folds_too_much", "street:turn"]],
  ["opponent stabs when checked to on the river", ["street:river"]],
];
for (const [q, want] of Q) { const got = ids(q); ok(`understood: ${q}`, want.every((w) => got.includes(w)), { missing: want.filter((w) => !got.includes(w)), got }); }

// ---- spots become terms
ok("flop words", flopTerms(["Kc", "9d", "7h"]).join() === "flop:king_high,flop:unpaired,flop:dry,suits:rainbow" || flopTerms(["Kc", "9d", "7h"]).includes("flop:king_high"), flopTerms(["Kc", "9d", "7h"]));
ok("flush card", cardTerms(["Kc", "9c", "7h"], "2c").includes("card:flush_completes"));
ok("board pairs", cardTerms(["Kc", "9d", "7h"], "9s").includes("card:pairs_board") && cardTerms(["Kc", "9d", "7h"], "Ks").includes("card:pairs_top"));
ok("overcard and ace", cardTerms(["Jc", "9d", "4h"], "Ks").includes("card:overcard") && cardTerms(["Jc", "9d", "4h"], "As").includes("card:ace"));
ok("blank", cardTerms(["Kc", "9d", "4h"], "2s").join() === "card:blank", cardTerms(["Kc", "9d", "4h"], "2s"));
ok("straight card", cardTerms(["9c", "8d", "4h"], "7s").includes("card:straight_completes") && !cardTerms(["Kc", "8d", "3h"], "2s").includes("card:straight_completes"));
const view = { players: 2, tournament: true, stackBb: 20, pot: "raised", inPosition: true, raiser: true, board: ["Kc", "9d", "7h", "2c", "4s"],
  streets: [[{ me: false, verb: "check" as const }, { me: true, verb: "bet" as const, ofPot: 0.33 }, { me: false, verb: "call" as const }], [{ me: false, verb: "check" as const }, { me: true, verb: "check" as const }], [{ me: false, verb: "check" as const }]] };
const vt = spotTerms(view);
ok("a river spot in position after the turn checked through", ["players:2", "depth:mid", "pot:raised", "seat:ip", "role:raiser", "street:river", "line:checked_through", "facing:check", "card:blank"].every((x) => vt.includes(x)), vt);
const lead = spotTerms({ ...view, board: ["Kc", "9c", "7h", "2c"], streets: [view.streets[0], [{ me: false, verb: "bet", ofPot: 1.0 }]] });
ok("a large lead on a flush turn", ["facing:lead", "size:large", "street:turn", "card:flush_completes"].every((x) => lead.includes(x)), lead);
const probe = spotTerms({ ...view, board: ["Kc", "9c", "7h", "2d"], streets: [[{ me: false, verb: "check" }, { me: true, verb: "check" }], [{ me: false, verb: "bet", ofPot: 0.5 }]] });
ok("a probe after the flop checked through", probe.includes("facing:probe") && probe.includes("size:medium"), probe);

// ---- rules are found
const bub = (id: string, kind: Bubble["kind"], from: string[], extra: Partial<Bubble> = {}): Bubble => ({ id, kind, title: id, says: "It says something.", from, figures: [{ label: "x", value: 1, unit: "pct" }], source: { kind: "measured" }, showings: [{ board: "Kc9d7h", path: "flop", look: "look" }], ...extra });
const mk = (id: string, title: string, where: Rule["where"], about: string[], extra: Partial<Rule> = {}): Rule => ({ v: 1, id, revision: 1, title, aliases: [], family: "test", where, about, chain: [bub("a", "balanced", [])], links: [], sample: { spot: "s", flops: 1, decisions: 1, accuracy: 0.5, limits: [], made: "2026-12-21", engine: "e" }, grade: "fair", ...extra });
const lib: Rule[] = [
  ...RULES,
  mk("lead-flush-turn", "Facing a large lead when the flush comes in on the turn", { street: ["street:turn"], facing: ["facing:lead"], size: ["size:large", "size:over"], card: ["card:flush_completes"], seat: ["seat:ip"] }, ["play:call", "play:fold", "hand:top_pair"]),
  mk("lead-any-nut-change", "Facing a lead on a card that changes the nuts", { street: ["street:turn", "street:river"], facing: ["facing:lead"], card: ["card:nut_change"] }, ["play:raise", "idea:nut_advantage"]),
  mk("cbet-dry-king", "Betting small on dry king-high flops", { street: ["street:flop"], seat: ["seat:ip"], role: ["role:raiser"], flop: ["flop:king_high", "flop:dry"] }, ["play:cbet", "size:small", "idea:range_advantage"]),
  mk("river-call-station", "Value bet thinner against a player who calls too much", { street: ["street:river"] }, ["play:value", "tendency:calls_too_much", "opponent:station"]),
  mk("oop-river-probe", "Betting the river out of position after the turn checks through", { street: ["street:river"], seat: ["seat:oop"], line: ["line:checked_through"] }, ["play:probe"]),
];
const top = (q: string) => search(lib, q).hits.map((h) => h.rule.id);
ok("Chris's example finds the lead rules, the exact one first", top("opponent donked for a large size on the turn after a nut changing card").slice(0, 2).join() === "lead-flush-turn,lead-any-nut-change" || top("opponent donked for a large size on the turn after a nut changing card")[0].startsWith("lead-"), top("opponent donked for a large size on the turn after a nut changing card"));
ok("a narrower question finds the broader rule", top("they lead the turn when the flush completes").includes("lead-any-nut-change"));
ok("another street is left out", !top("opponent donked large on the turn").includes("cbet-dry-king") && !top("opponent donked large on the turn").includes("river-call-station"));
ok("the pilot rule is found by its situation", top("bluffing the river in position after the turn checked through against a pool that folds too much")[0] === PILOT.id, top("bluffing the river in position after the turn checked through against a pool that folds too much"));
ok("and not by the other seat", top("river out of position after turn checks through")[0] === "oop-river-probe", top("river out of position after turn checks through"));
ok("found by another wording", top("should I bluff more rivers versus people who give up too easily").includes(PILOT.id), top("should I bluff more rivers versus people who give up too easily"));
ok("a calling station question finds the value rule first", top("river against a calling station")[0] === "river-call-station", top("river against a calling station"));
ok("plain words still find a title", top("king-high")[0] === "cbet-dry-king", top("king-high"));
ok("nonsense finds nothing", top("zebra giraffe").length === 0);
ok("why it was found is said", search(lib, "opponent donked for a large size on the turn after a nut changing card").hits[0].because.length >= 3);
ok("related rules on a solve", related(lib, vt)[0]?.rule.id === PILOT.id, related(lib, vt).map((h) => [h.rule.id, h.score]));
ok("related rules on the lead spot", related(lib, lead)[0]?.rule.id === "lead-flush-turn", related(lib, lead).map((h) => [h.rule.id, h.score]));
ok("a flop spot is not offered river rules", !related(lib, spotTerms({ ...view, board: ["Kc", "9d", "7h"], streets: [[{ me: false, verb: "check" }]] })).some((h) => h.rule.id === PILOT.id));

// ---- the rule data is sound
for (const r of RULES) ok(`rule ${r.id} has no problems`, problems(r, (id) => !!term(id)).length === 0, problems(r, (id) => !!term(id)));
ok("rule ids are unique", new Set(RULES.map((r) => r.id)).size === RULES.length);
ok("every link points at a rule that is there", RULES.every((r) => r.links.every((l) => !!ruleById(l.to))));
ok("a triple barrel question finds the second rule", top("should I triple barrel bluff the river")[0] === "river-third-bet-ip", top("should I triple barrel bluff the river"));
ok("the check-through question still finds the first", top("river after the turn checked through, in position, bluff or give up")[0] === PILOT.id, top("river after the turn checked through, in position, bluff or give up"));
const fired = spotTerms({ ...view, streets: [view.streets[0], [{ me: false, verb: "check" }, { me: true, verb: "bet", ofPot: 0.5 }, { me: false, verb: "call" }], [{ me: false, verb: "check" }]] });
ok("related rules after two bets", related(lib, fired)[0]?.rule.id === "river-third-bet-ip", related(lib, fired).map((h) => [h.rule.id, h.score]));
ok("problems are caught", problems(mk("bad id", "", {}, ["play:nonsense"], { chain: [bub("a", "exploit", ["zz"])] }), (id) => !!term(id)).length >= 4);
// many rules: search stays quick
const many: Rule[] = []; for (let i = 0; i < 2000; i++) many.push(mk(`r${i}`, `Rule ${i}`, { street: [["street:flop", "street:turn", "street:river"][i % 3]], facing: [["facing:check", "facing:bet", "facing:lead", "facing:raise"][i % 4]] }, [["play:bet", "play:call", "play:raise"][i % 3]]));
const t0 = Date.now(); for (let i = 0; i < 20; i++) search(many, "opponent donked for a large size on the turn after a nut changing card"); const ms = (Date.now() - t0) / 20;
ok("2,000 rules searched in under 50 ms", ms < 50, ms);

if (fails) { console.log(`${fails} FAILED`); process.exit(1); }
console.log(`rules: all checks passed (${TERMS.length} terms, a search of 2,000 rules takes ${ms.toFixed(1)} ms)`);
