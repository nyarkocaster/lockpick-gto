# Writes the rule files that sit on the spot map and under the first river rule:
#   - four narrower rules under "in position on the river after the turn checks through" (size, which hands bluff,
#     the share of bluffs, the stack left), from the folder children_river_checked_through.py writes;
#   - two flop rules read straight from a library pack (in position after a check; out of position facing the bet),
#     with three narrower rules by kind of flop.
# It also gives the two first rules their place on the map. Nothing here comes from another solver.
# usage: make_map_rules.py <folder of river JSON> <folder of .plib> <app/src/assets/rules>
import pontiac, json, glob, sys, os, collections, statistics as st
SRC, LIB, DEST = sys.argv[1], sys.argv[2], sys.argv[3]
R = "23456789TJQKA"; MADE = "2027-01-01"; ENGINE = "Lockpick GTO 0.16.0"; PACK = os.path.basename(LIB.rstrip("/"))
PARENT = "river-bluff-ip-after-check-through"
def mean(xs): xs = [x for x in xs if x is not None]; return st.mean(xs) if xs else 0.0
def q(xs, p): xs = sorted(x for x in xs if x is not None); return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else 0.0
def fig(label, xs, unit="pct", scale=100.0, spread=True):
    d = {"label": label, "value": round(scale * mean(xs), 1 if unit == "pct" else 2), "unit": unit}
    if spread: d["low"] = round(scale * q(xs, 0.1), 1 if unit == "pct" else 2); d["high"] = round(scale * q(xs, 0.9), 1 if unit == "pct" else 2)
    return d
def flat(label, value, unit="pct"): return {"label": label, "value": value, "unit": unit}
def bubble(id, kind, title, says, frm, figures, showings, over=None, **more):
    b = {"id": id, "kind": kind, "from": frm, "title": title, "says": says, "figures": figures, "source": {"kind": "measured"}, "showings": showings}
    if over: b["over"] = over
    b.update(more); return b
def rule(id, title, family, where, about, chain, sample, grade, **more):
    r = {"v": 1, "id": id, "revision": 1, "title": title, "aliases": more.pop("aliases", []), "family": family, "where": where, "about": about, "chain": chain, "links": more.pop("links", []), "sample": sample, "grade": grade}
    r.update(more); json.dump(r, open(f"{DEST}/{id}.json", "w"), indent=1); print("wrote", id); return r

# ---------------------------------------------------------------- the river decisions
def straight_draw(hr, br):
    have = set(hr) | set(br)
    for lo in range(-1, 9):
        w = {12 if x == -1 else x for x in range(lo, lo + 5)}
        if len(w & have) >= 4 and (w & set(hr)) and len(w & set(br)) < 4: return True
    return False
rows = []
for f in sorted(glob.glob(SRC + "/*.json")):
    rec = json.load(open(f))
    if rec.get("error"): continue
    for t in rec["turns"]:
        b4 = t["board"]; r4 = [R.index(b4[i]) for i in (0, 2, 4, 6)]; s4 = [b4[i] for i in (1, 3, 5, 7)]
        for rv in t["rivers"]:
            if "error" in rv: continue
            rc = rv["river"]; rr, rs = R.index(rc[0]), rc[1]; n = rv["sb"]; fq = n["freq"]; cls = n["cls"].items()
            tot = sum(c for h, (c, *_) in cls); bet = sum(v for k, v in fq.items() if k != "check"); big = fq.get("bet1", 0) + fq.get("allin", 0)
            def share_in(size, lim):
                a = sum(c * fr.get(size, 0) for h, (c, eq, ev, fr, aev) in cls); b = sum(c * fr.get(size, 0) for h, (c, eq, ev, fr, aev) in cls if eq < lim)
                return b / a if a > 0.02 * tot else None
            g = collections.defaultdict(lambda: [0.0, 0.0, 0.0]); air = collections.defaultdict(lambda: [0.0, 0.0, 0.0])
            for h, (c, eq, ev, fr, aev) in cls:
                b = sum(v for k, v in fr.items() if k != "check"); bg = fr.get("bet1", 0) + fr.get("allin", 0)
                k = 'nothing' if eq < 0.10 else 'weak' if eq < 1/3 else 'middling' if eq < 2/3 else 'strong' if eq < 0.9 else 'best'
                x = g[k]; x[0] += c; x[1] += c * b; x[2] += c * bg
                if eq < 0.10:
                    hr = [R.index(h[0]), R.index(h[1])]; br5 = r4 + [rr]; paired = hr[0] == hr[1] or hr[0] in br5 or hr[1] in br5
                    kinds = ["pair" if paired else "ace" if max(hr) == 12 else "kq" if max(hr) >= 10 else "low"]
                    if not paired: kinds += ["draw" if straight_draw(hr, r4) else "nodraw", "suited" if h.endswith("s") else "offsuit"]
                    for kk in kinds: y = air[kk]; y[0] += c; y[1] += c * b; y[2] += c * aev.get("check", 0)
            allb = sum(c * sum(v for k, v in fr.items() if k != "check") for h, (c, eq, ev, fr, aev) in cls); airb = g["nothing"][1]
            kind = "pairs" if rr in r4 else "third_suit" if s4.count(rs) == 2 else "fourth_suit" if s4.count(rs) >= 3 else "over" if rr > max(r4) else "blank"
            rows.append({"flop": rec["flop"], "board": b4 + rc, "path": f"flop/BB_check/SB_{t['flop_bet']}/BB_call/turn={t['turn']}/BB_check/SB_check/river={rc}/BB_check",
                         "kind": kind, "bet": bet, "big": big / bet if bet > 0.02 else None, "spr": t["stack"] / n["pot"], "nshare": g["nothing"][0] / tot,
                         "g": {k: {"bet": v[1] / v[0], "big": (v[2] / v[1] if v[1] > 0.02 * v[0] else None)} for k, v in g.items() if v[0] > 0.3},
                         "air": {k: {"bet": v[1] / v[0], "chk": v[2] / v[0]} for k, v in air.items() if v[0] > 0.3},
                         "bluffs": airb / allb if allb > 0.02 * tot else None, "low_half": share_in("bet0.5", 1/3), "low_pot": share_in("bet1", 1/3)})
nflops = len({r["flop"] for r in rows}); print(len(rows), "river decisions on", nflops, "flops")
def show(rs, look, n=3):
    out, seen = [], set()
    for r in rs:
        if r["flop"] in seen: continue
        seen.add(r["flop"]); out.append({"pack": PACK, "file": r["flop"] + ".plib", "board": r["board"], "path": r["path"], "look": look})
        if len(out) == n: break
    return out
gv = lambda k, f: [r["g"][k][f] for r in rows if k in r["g"]]
av = lambda k, f, rs=None: [r["air"][k][f] for r in (rs or rows) if k in r["air"]]
parent = json.load(open(f"{DEST}/{PARENT}.json")); pb = {b["id"]: b for b in parent["chain"]}
WHERE = parent["where"]; FAMILY = parent["family"]
SPOT = "20 bb heads-up with an ante: the small blind raises, the big blind calls; the flop goes check, bet, call; the turn checks through; the big blind checks the river"
LIMITS = ["Balanced play only, solved from the turn with the ranges the stored flop strategy leaves.", "Three turn cards on each flop and eight river cards on each turn, picked at random; every decision counts the same.",
          "Decisions on the same flop are not independent, so the number of flops is the honest size of the sample.", "One menu of bet sizes: half the pot and the pot.",
          "Hands are grouped by their chance to win at this decision: nothing (under 10%), weak made hands (10 to 33%), middling (33 to 67%), strong (67 to 90%), best (over 90%).",
          "Hands are read as the 169 kinds of starting hand, so missed flush draws and exact blocking cards are not told apart."]
def sample(flops, decisions, extra=()): return {"spot": SPOT, "flops": flops, "decisions": decisions, "accuracy": 0.15, "limits": LIMITS + list(extra), "made": MADE, "engine": ENGINE}
AT_RIVER = {"street": "river", "before": ["ip_bet_called", "checked_through"], "decision": "ip_checked_to"}

half = [1 - r["big"] if r["big"] is not None else None for r in rows]
ex = next(f for f in pb["bluff_all"]["figures"] if f["label"].startswith("Bets that are half"))
size = rule("river-size-ip-after-check-through", "What size to bet on the river after the turn checks through", FAMILY, WHERE, ["play:bet", "play:value", "play:bluff", "size:medium", "size:large", "idea:polar", "idea:price"], [
    bubble("balanced", "balanced", "Half the pot is the usual size; the pot is for the very best hands and the bluffs that go with them",
           "Most bets here are half the pot. The hands that bet the pot most are the ones that almost always win, and a matching share of hands with nothing. Hands that are strong but not the best mostly take the smaller size.", [],
           [fig("Bets that are half the pot", half), fig("Best hands (over 90% to win): share of their bets that are the pot", gv("best", "big")), fig("Strong hands below that: share of their bets that are the pot", gv("strong", "big")), fig("Hands with nothing: share of their bets that are the pot", gv("nothing", "big"))],
           show(rows, "By type of hand: which hands take the pot and which take half."), over="balanced"),
    bubble("price", "reason", "Each size carries the share of bluffs its price allows",
           "A bet of half the pot lays the caller three to one, which supports one weak hand in four bets. A bet of the pot lays two to one, which supports one in three. The solves sit on those numbers on almost every board.", ["balanced"],
           [fig("Hands under a third to win, as a share of half-pot bets", [r["low_half"] for r in rows]), flat("What the price of half the pot allows", 25.0), fig("Hands under a third to win, as a share of pot bets", [r["low_pot"] for r in rows]), flat("What the price of the pot allows", 33.3)],
           show(rows[40:], "The big blind's answer to each size."), over="price"),
    bubble("folder", "exploit", "Against the folder, half the pot becomes nearly the only size",
           "When the big blind folds rivers too often, the cheaper bet already wins the pot often enough, so there is little reason to risk the larger one.", ["price"], [ex], pb["bluff_all"]["showings"], over="bluff_all", opponent="opponent:pool")],
    sample(nflops, len(rows), ["The figure against the folder is from the first pilot (300 decisions)."]), "fair", parent=PARENT, asks="What size?", at=AT_RIVER, links=[{"to": PARENT, "kind": "broader"}],
    aliases=["river bet sizing after check check", "half pot or pot on the river"],
    open=[{"ask": "Do flops of one suit change the size?", "note": "Perhaps. On the 4 such flops the pot is only a quarter of bets. Too few flops to say.", "state": "thin"}])
pb["bluff_all"]["figures"] and size["chain"][2]["source"].update({"note": "From the first pilot: 300 decisions on the same 50 flops."})
json.dump(size, open(f"{DEST}/{size['id']}.json", "w"), indent=1)

rule("river-which-bluffs-ip-after-check-through", "Which hands with nothing bluff the river after the turn checks through", FAMILY, WHERE, ["play:bluff", "play:check", "hand:air", "hand:ace_high", "idea:showdown_value"], [
    bubble("balanced", "balanced", "The lowest hands bluff; hands that sometimes win a showdown mostly check",
           "Among hands that almost never win, the ones with no high card bet about half the time. Ace high, king or queen high and small pairs bet far less, because they still win now and then by checking.", [],
           [fig("Jack high or lower: bets", av("low", "bet")), fig("Ace high: bets", av("ace", "bet")), fig("King or queen high: bets", av("kq", "bet")), fig("A pair that cannot win: bets", av("pair", "bet"))],
           show(rows[80:], "By type of hand, among the hands with nothing: which bet and which check."), over="balanced"),
    bubble("showdown", "reason", "A hand that wins some showdowns gives that up by betting",
           "Checking is worth nothing to the lowest hands, so betting costs them nothing. The better of the hopeless hands still collect a little by checking.", ["balanced"],
           [fig("What checking is worth to jack high or lower", av("low", "chk"), "bb", 1.0), fig("What checking is worth to ace high", av("ace", "chk"), "bb", 1.0), fig("What checking is worth to king or queen high", av("kq", "chk"), "bb", 1.0), fig("What checking is worth to a pair that cannot win", av("pair", "chk"), "bb", 1.0)],
           show(rows[120:], "What each kind of hopeless hand is worth by checking and by betting."), over="showdown")],
    sample(nflops, len(rows)), "fair", parent=PARENT, asks="Which hands with nothing become the bluffs?", at=AT_RIVER, links=[{"to": PARENT, "kind": "broader"}], aliases=["which hands to bluff with on the river", "bluff candidates"],
    tried=[f"A missed straight draw: bets {100*mean(av('draw','bet')):.0f}% against {100*mean(av('nodraw','bet')):.0f}% without one", f"Suited against offsuit: {100*mean(av('suited','bet')):.0f}% against {100*mean(av('offsuit','bet')):.0f}%"])

few = [r for r in rows if r["nshare"] < 0.25]; some = [r for r in rows if 0.25 <= r["nshare"] < 0.4]; many = [r for r in rows if r["nshare"] >= 0.4]
nb = lambda rs: [r["g"]["nothing"]["bet"] for r in rs if "nothing" in r["g"]]
by_kind = {k: 100 * mean([r["bet"] for r in rows if r["kind"] == k]) for k in ("blank", "pairs", "third_suit", "over")}
rule("river-bluff-share-ip-after-check-through", "How many hands with nothing bluff: it depends on how many you hold, not on the board", FAMILY, WHERE, ["play:bluff", "hand:air", "idea:price", "idea:polar"], [
    bubble("balanced", "balanced", "Bluffs stay about a quarter of the bets; what changes is how many hands with nothing you hold",
           "The share of hopeless hands that bet swings widely from board to board. The share of bets that are bluffs hardly moves. With few hopeless hands nearly all of them bet; with many, only a few do.", [],
           [fig("Hands with nothing, as a share of all bets", [r["bluffs"] for r in rows]), fig("When under a quarter of the range has nothing: those hands bet", nb(few)), fig("When a quarter to 40% has nothing: those hands bet", nb(some)), fig("When over 40% has nothing: those hands bet", nb(many))],
           show(few, "Few hopeless hands: nearly all of them bet.", 2) + show(many, "Many hopeless hands: only a few of them bet.", 2), over="balanced")],
    sample(nflops, len(rows)), "fair", parent=PARENT, asks="Which boards change it?", at=AT_RIVER, links=[{"to": PARENT, "kind": "broader"}], aliases=["bluff frequency by board", "value to bluff ratio"],
    tried=[f"The kind of river card: {by_kind['blank']:.0f}% of hands bet on a card that changes little, {by_kind['pairs']:.0f}% when it pairs the board, {by_kind['third_suit']:.0f}% on a third card of a suit, {by_kind['over']:.0f}% on a card above the board"],
    open=[{"ask": "Does a fourth card of a suit change it?", "note": f"Perhaps. Bluffs fall to {100*mean([r['bluffs'] for r in rows if r['kind']=='fourth_suit']):.0f}% of bets, on {sum(1 for r in rows if r['kind']=='fourth_suit')} decisions. Too few to say.", "state": "thin"}])

short = [r for r in rows if r["spr"] < 2]; deep = [r for r in rows if r["spr"] >= 2]; sg = lambda rs, k: [r["g"][k]["big"] for r in rs if k in r["g"]]
rule("river-size-short-stack-ip-after-check-through", "With the stack under twice the pot on the river, the big size takes over", FAMILY, {**WHERE, "depth": ["depth:short"]}, ["play:bet", "size:large", "size:allin", "idea:polar"], [
    bubble("balanced", "balanced", "With the stack under twice the pot, most bets are the big size",
           "After a larger flop bet the pot is bigger and the stack behind is smaller. Every kind of hand that bets then takes the big size far more, and fewer hands bet at all.", [],
           [fig("Bets that are the big size, stack under twice the pot", [r["big"] for r in short]), fig("The same with a deeper stack", [r["big"] for r in deep]), fig("Best hands: share of their bets that are the big size", sg(short, "best")), fig("Strong hands below that", sg(short, "strong")), fig("Hands with nothing", sg(short, "nothing")), fig("Hands that bet at all", [r["bet"] for r in short])],
           show(short, "By type of hand: nearly every bet is the big size."), over="balanced")],
    sample(len({r["flop"] for r in short}), len(short), ["All at 20 bb: the stack is short here only because the flop bet was the larger size. Other starting stacks are not solved."]), "thin",
    parent="river-size-ip-after-check-through", asks="How does the stack change it?", at=AT_RIVER, links=[{"to": "river-size-ip-after-check-through", "kind": "broader"}], aliases=["river sizing with a short stack", "low stack to pot ratio river"])

# the two first rules take their place on the map
parent["at"] = AT_RIVER
parent["open"] = [{"ask": "How does stack depth change it?", "note": "Every solve behind this rule starts at 20 bb. A first answer, from the stack left on the river, is under What size.", "state": "not_solved"}]
json.dump(parent, open(f"{DEST}/{PARENT}.json", "w"), indent=1)
third = json.load(open(f"{DEST}/river-third-bet-ip.json")); third["at"] = {"street": "river", "before": ["ip_bet_called", "ip_bet_called"], "decision": "ip_checked_to"}; json.dump(third, open(f"{DEST}/river-third-bet-ip.json", "w"), indent=1)

# ---------------------------------------------------------------- the flop, read from the pack
F = []
for lib in sorted(glob.glob(LIB + "/*.plib")):
    name = os.path.basename(lib)[:-5]; fr = sorted([R.index(name[i]) for i in (0, 2, 4)], reverse=True)
    root = pontiac.query(lib, "flop"); chk = [a for a in root["actions"] if a["name"] == "check"][0]
    n = pontiac.query(lib, chk["path"]); fq = {a["name"]: a["frequency"] for a in n["actions"]}; bet = 1 - fq.get("check", 0)
    g = collections.defaultdict(lambda: [0.0, 0.0])
    for h, v in n["by_class"].items():
        eq = v.get("equity", 0); k = 'weak' if eq < 1/3 else 'middling' if eq < 0.5 else 'good' if eq < 2/3 else 'strong'
        g[k][0] += v["combos"]; g[k][1] += v["combos"] * sum(x for kk, x in v["freqs"].items() if kk != "check")
    face = {}
    for a in n["actions"]:
        if a["name"] == "check" or a["frequency"] < 0.02: continue
        ff = {y["name"]: y["frequency"] for y in pontiac.query(lib, a["path"])["actions"]}
        face[a["name"]] = {"fold": ff.get("fold", 0), "call": ff.get("call", 0), "raise": 1 - ff.get("fold", 0) - ff.get("call", 0), "path": a["path"]}
    F.append({"flop": name, "board": pontiac.info(lib)["board"], "path": chk["path"], "bet": bet, "small": fq.get("bet0.33", 0) / bet if bet > 0.02 else None, "g": {k: v[1] / v[0] for k, v in g.items() if v[0] > 0.3}, "face": face, "ace": fr[0] == 12, "paired": len(set(fr)) < 3})
print(len(F), "flops read from the pack")
def fshow(rs, look, path=lambda r: r["path"], n=3): return [{"pack": PACK, "file": r["flop"] + ".plib", "board": r["board"], "path": path(r), "look": look} for r in rs[:n]]
FSPOT = "20 bb heads-up with an ante: the small blind raises, the big blind calls; the big blind checks the flop"
FLIM = ["Read from the library pack as it stands; nothing was solved for this rule.", "One decision on each flop.", "One menu of bet sizes: a third of the pot and three quarters.", "Hands are grouped by their chance to win on the flop: weak (under a third), middling (a third to half), good (half to two thirds), strong (over two thirds)."]
def fsample(rs, extra=()): return {"spot": FSPOT, "flops": len(rs), "decisions": len(rs), "accuracy": 0.3, "limits": FLIM + list(extra), "made": MADE, "engine": ENGINE}
FW = {"players": ["players:2"], "depth": ["depth:mid"], "pot": ["pot:raised"], "seat": ["seat:ip"], "role": ["role:raiser"], "street": ["street:flop"], "facing": ["facing:check"]}
AT_F1 = {"street": "flop", "before": [], "decision": "ip_checked_to"}; FAM1 = "Flop betting in position"
fc = lambda rs, size, k: [r["face"][size][k] for r in rs if size in r["face"]]
sm = lambda r: r["path"] + "/SB_bet0.33"
rule("flop-bet-ip-checked-to", "In position on the flop after a check: bet most of your range, mostly small", FAM1, FW, ["play:cbet", "play:bet", "size:small", "idea:range_advantage", "idea:merged"], [
    bubble("balanced", "balanced", "Bet most hands, and mostly the small size",
           "After raising before the flop and being checked to, balanced play bets about seven hands in ten, and four bets in five are a third of the pot. Unlike the river, every kind of hand bets at a similar rate: weak, middling and strong alike.", [],
           [fig("Hands that bet", [r["bet"] for r in F]), fig("Bets that are the small size", [r["small"] for r in F]), fig("Weak hands that bet", [r["g"].get("weak") for r in F]), fig("Middling hands that bet", [r["g"].get("middling") for r in F]), fig("Good hands that bet", [r["g"].get("good") for r in F]), fig("Strong hands that bet", [r["g"].get("strong") for r in F])],
           fshow(F[5:], "How much of the range bets, and at which size.")),
    bubble("price", "reason", "The small bet gets more folds than it needs",
           "A bet of a third of the pot needs a fold one time in four to pay for itself. The big blind folds to it four times in ten.", ["balanced"],
           [fig("How often the big blind folds to the small bet", fc(F, "bet0.33", "fold")), flat("How often a bet of that size must work", 24.8), fig("How often the big blind raises it", fc(F, "bet0.33", "raise"))],
           fshow(F[5:], "The big blind's answer to the small bet: fold, call and raise.", sm))],
    fsample(F), "fair", at=AT_F1, aliases=["continuation bet in position", "cbet after the big blind checks", "range bet"],
    open=[{"ask": "Do flops with three cards close together want the big size?", "note": "Perhaps: the big size is used more there, but the 9 such flops disagree with each other.", "state": "thin"},
          {"ask": "How does stack depth change it?", "note": "Every flop in this pack is at 20 bb.", "state": "not_solved"}])
ace = [r for r in F if r["ace"]]; rest = [r for r in F if not r["ace"]]
rule("flop-bet-ip-ace-high", "On ace-high flops, bet nearly everything", FAM1, {**FW, "flop": ["flop:ace_high"]}, ["play:cbet", "size:small", "idea:range_advantage"], [
    bubble("balanced", "balanced", "On an ace-high flop, bet nearly every hand",
           "When the flop's highest card is an ace, almost the whole range bets, still mostly small. On other flops about six hands in ten bet.", [],
           [fig("Hands that bet on ace-high flops", [r["bet"] for r in ace]), fig("Hands that bet on other flops", [r["bet"] for r in rest]), fig("Bets that are the small size on ace-high flops", [r["small"] for r in ace])],
           fshow(ace, "Nearly every hand bets."), over="balanced")],
    fsample(ace), "fair", parent="flop-bet-ip-checked-to", asks="Which flops change it?", at=AT_F1, links=[{"to": "flop-bet-ip-checked-to", "kind": "broader"}], aliases=["range bet on ace high boards"])
pr = [r for r in F if r["paired"]]; unp = [r for r in F if not r["paired"]]
rule("flop-bet-ip-paired", "On paired flops, use only the small size", FAM1, {**FW, "flop": ["flop:paired"]}, ["play:cbet", "size:small"], [
    bubble("balanced", "balanced", "On a paired flop, every bet is the small size",
           "About as many hands bet on a paired flop as on any other, but the big size all but disappears.", [],
           [fig("Bets that are the small size on paired flops", [r["small"] for r in pr]), fig("The same on flops with no pair", [r["small"] for r in unp]), fig("Hands that bet on paired flops", [r["bet"] for r in pr])],
           fshow(pr, "The big size is hardly used."), over="balanced")],
    fsample(pr), "thin", parent="flop-bet-ip-checked-to", asks="Which flops change it?", at=AT_F1, links=[{"to": "flop-bet-ip-checked-to", "kind": "broader"}], aliases=["cbet size on paired boards"])

FW2 = {"players": ["players:2"], "depth": ["depth:mid"], "pot": ["pot:raised"], "seat": ["seat:oop"], "role": ["role:caller"], "street": ["street:flop"], "facing": ["facing:cbet"]}
AT_F2 = {"street": "flop", "before": [], "decision": "oop_facing_bet"}; FAM2 = "Flop defence out of position"
big_ = [r for r in F if "bet0.75" in r["face"]]
rule("flop-facing-bet-oop", "Out of position on the flop facing a bet: fold about four in ten to the small bet, and raise a fifth", FAM2, FW2, ["play:fold", "play:call", "play:checkraise", "idea:price"], [
    bubble("balanced", "balanced", "Against the small bet, continue with six hands in ten and raise one in five",
           "After checking and facing a bet of a third of the pot, the big blind folds about four hands in ten, calls four and raises two. Against the larger bet it folds about half and hardly raises.", [],
           [fig("Folds to the small bet", fc(F, "bet0.33", "fold")), fig("Calls the small bet", fc(F, "bet0.33", "call")), fig("Raises the small bet", fc(F, "bet0.33", "raise")), fig("Folds to the big bet", fc(big_, "bet0.75", "fold")), fig("Raises the big bet", fc(big_, "bet0.75", "raise"))],
           fshow(F[5:], "By type of hand: which hands fold, call and raise.", sm)),
    bubble("price", "reason", "It folds more than the price alone would ask",
           "The small bet needs a fold one time in four, and the big bet three times in seven. The big blind folds more than that to both, because the raiser's range is the stronger one on most flops.", ["balanced"],
           [flat("What the small bet needs", 24.8), fig("Folds to the small bet", fc(F, "bet0.33", "fold")), flat("What the big bet needs", 42.9), fig("Folds to the big bet", fc(big_, "bet0.75", "fold"))],
           fshow(F[8:], "Fold, call and raise against each size.", sm))],
    fsample(F, [f"The larger bet is used on {len(big_)} of the flops."]), "fair", at=AT_F2, aliases=["defending against a continuation bet", "big blind versus cbet", "check raise frequency on the flop"],
    open=[{"ask": "How does stack depth change it?", "note": "Every flop in this pack is at 20 bb.", "state": "not_solved"}])
rule("flop-facing-bet-oop-paired", "On paired flops, raise the small bet far more", FAM2, {**FW2, "flop": ["flop:paired"]}, ["play:checkraise", "play:bluffraise"], [
    bubble("balanced", "balanced", "On a paired flop, raise the small bet about one time in three",
           "On paired flops the big blind raises the small bet about twice as often as elsewhere, and calls less.", [],
           [fig("Raises the small bet on paired flops", fc(pr, "bet0.33", "raise")), fig("Raises it on flops with no pair", fc(unp, "bet0.33", "raise")), fig("Calls it on paired flops", fc(pr, "bet0.33", "call")), fig("Folds to it on paired flops", fc(pr, "bet0.33", "fold"))],
           fshow(pr, "By type of hand: which hands raise.", sm), over="balanced")],
    fsample(pr), "thin", parent="flop-facing-bet-oop", asks="Which flops change it?", at=AT_F2, links=[{"to": "flop-facing-bet-oop", "kind": "broader"}], aliases=["check raising paired boards"])
