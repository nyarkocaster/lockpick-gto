# Builds the first rule of the rule library from the pilot's solves (pilot_river_overfold.py writes one JSON per flop).
# usage: make_river_bluff_rule.py <folder of pilot JSON> <rule.json to write> [check_check|bet_call]
#   check_check: the turn was checked through (the first rule). bet_call: the turn was bet and called (the second).
import json, glob, sys, datetime
src, dest = sys.argv[1], sys.argv[2]; AFTER = sys.argv[3] if len(sys.argv) > 3 else 'check_check'
CC = AFTER == 'check_check' 
recs = [json.load(open(f)) for f in sorted(glob.glob(src + '/*.json'))]; bad = [r['flop'] for r in recs if r.get('error')]; recs = [r for r in recs if not r.get('error')]
BUCKETS = ('air', 'thin', 'mid', 'strong')
def bucket(eq): return 'air' if eq < 0.10 else 'thin' if eq < 1 / 3 else 'mid' if eq < 2 / 3 else 'strong'
def betfreq(fr): return sum(v for k, v in fr.items() if k.startswith('bet') or k == 'allin')
def node_stats(n):
    out = {b: {'c': 0, 'bet': 0, 'chk': 0, 'bb': 0} for b in BUCKETS}
    for h, (c, eq, ev, fr, aev) in n['cls'].items():
        b = out[bucket(eq)]; b['c'] += c; b['bet'] += c * betfreq(fr)
        bets = [v for k, v in aev.items() if k.startswith('bet') or k == 'allin']
        if 'check' in aev and bets: b['chk'] += c * aev['check']; b['bb'] += c * max(bets)
    tot = sum(b['c'] for b in out.values()) or 1
    return {k: ({'share': b['c'] / tot, 'bet': b['bet'] / b['c'], 'chk': b['chk'] / b['c'], 'bestbet': b['bb'] / b['c']} if b['c'] > 0.5 else None) for k, b in out.items()}
def folds(d, weights):
    w = {k: weights.get(k, 0) for k in d['bb_facing']}; tot = sum(w.values())
    if tot <= 0: return None, None
    return (sum(w[k] * d['bb_facing'][k]['freq'].get('fold', 0) for k in w) / tot,
            sum(w[k] * (d['bb_facing'][k]['amount'] / (d['bb_facing'][k]['amount'] + d['bb_facing'][k]['pot'])) for k in w) / tot)
rows, turns = [], []
for r in recs:
    for t in r['turns']:
        if 'normal' not in t: continue
        tn, tf, th = t['normal'], t['full'], t['half']
        turns.append({'flop': r['flop'], 'board': t['board'], 'turn': t['turn'], 'pot': t['pot'], 'gain': tf['ev']['SB'] - tn['ev']['SB'], 'gain_h': th['ev']['SB'] - tn['ev']['SB'], 'open': tf['open'], 'open_h': th['open'],
                      'bet_n': betfreq(tn['turn_sb']['freq']), 'bet_f': betfreq(tf['turn_sb']['freq']), 'bet_h': betfreq(th['turn_sb']['freq']), 'sn': node_stats(tn['turn_sb']), 'sf': node_stats(tf['turn_sb']), 'flop_line': r['flop_line']})
        for rv in t['rivers']:
            if 'error' in rv or 'full' not in rv or rv['after'] != AFTER: continue
            a, b = rv['normal'], rv['full']
            fo_n, need = folds(a, a['sb']['freq']); fo_like, _ = folds(b, a['sb']['freq']); fo_f, need_f = folds(b, b['sb']['freq'])
            rows.append({'flop': r['flop'], 'turn': t['turn'], 'river': rv['river'], 'turn_bet': rv.get('turn_bet', 'bet0.5'), 'board': t['board'] + rv['river'], 'pot': a['sb']['pot'], 'bet_n': betfreq(a['sb']['freq']), 'bet_f': betfreq(b['sb']['freq']),
                         'n': node_stats(a['sb']), 'f': node_stats(b['sb']), 'fold_n': fo_n, 'need': need, 'fold_like': fo_like, 'fold_f': fo_f, 'need_f': need_f, 'half_n': a['sb']['freq'].get('bet0.5' if CC else 'allin', 0) / max(1e-9, betfreq(a['sb']['freq'])), 'half_f': b['sb']['freq'].get('bet0.5' if CC else 'allin', 0) / max(1e-9, betfreq(b['sb']['freq'])),
                         'flop_bet': r['flop_line']['sb_bet']})
def vals(xs): return [x for x in xs if x is not None]
def mean(xs): xs = vals(xs); return sum(xs) / len(xs) if xs else 0.0
def q(xs, p): xs = sorted(vals(xs)); return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else 0.0
def get(key, b, f): return lambda x: (x[key][b][f] if x[key][b] else None)
def fig(label, xs, unit, bal=None, holds=None, scale=1.0):
    d = {'label': label, 'value': round(scale * mean(xs), 2), 'unit': unit, 'low': round(scale * q(xs, 0.1), 2), 'high': round(scale * q(xs, 0.9), 2)}
    if bal is not None: d['balanced'] = round(scale * mean(bal), 2)
    if holds is not None: d['holds'] = round(holds, 2)
    return d
def share(pairs, test): pairs = [(a, b) for a, b in pairs if a is not None and b is not None]; return sum(1 for a, b in pairs if test(a, b)) / len(pairs) if pairs else 0.0
R, T = rows, turns
col = lambda key, b, f: [get(key, b, f)(x) for x in R]
edge_n = lambda b: [(x['n'][b]['bestbet'] - x['n'][b]['chk']) if x['n'][b] else None for x in R]
edge_f = lambda b: [(x['f'][b]['bestbet'] - x['f'][b]['chk']) if x['f'][b] else None for x in R]
pot = mean([x['pot'] for x in R])
# three river spots near the middle of the sample, on different flops, to point at
mid_fold = mean([x['fold_n'] for x in R])
pick = []; 
for x in sorted([x for x in R if x['n']['thin'] and x['n']['mid']], key=lambda x: abs(x['fold_n'] - mid_fold) + abs(x['n']['thin']['bet'] - mean(col('n', 'thin', 'bet')))):
    if x['flop'] not in [p['flop'] for p in pick]: pick.append(x)
    if len(pick) == 3: break
def showing(x, habit, look):
    d = {'pack': 'hu20a_raise', 'file': x['flop'] + '.plib', 'board': x['board'], 'path': f"flop/BB_check/SB_{x['flop_bet']}/BB_call/turn={x['turn']}/BB_check/SB_{'check' if CC else x['turn_bet'] + '/BB_call'}/river={x['river']}/BB_check", 'look': look}
    if habit: d['habit'] = {'id': 'folds_too_much', 'strength': 0.25, 'street': 'river'}
    return d
STR = 0.25
fold_n, fold_like = [x['fold_n'] for x in R], [x['fold_like'] for x in R]
gain_pct = [100 * x['gain'] / x['pot'] for x in T]; gain_h_pct = [100 * x['gain_h'] / x['pot'] for x in T]
tb = lambda key, b: [x[key][b]['bet'] if x[key][b] else None for x in T]
chain = [
  {'id': 'balanced', 'kind': 'balanced', 'from': [], 'title': 'Bet strong hands and some of the hands with nothing; check the rest',
   'says': ('After the turn checks through and the big blind checks the river' if CC else 'After betting the flop and the turn and being called twice, when the big blind checks the river') + ', balanced play bets most of its strong hands and ' + ('fewer than half' if CC else 'about half') + ' of the hands that cannot win a showdown. Weak made hands and middling hands mostly check.',
   'figures': [fig('Hands with nothing that bet', col('n', 'air', 'bet'), 'pct', scale=100), fig('Weak made hands that bet', col('n', 'thin', 'bet'), 'pct', scale=100), fig('Middling hands that bet', col('n', 'mid', 'bet'), 'pct', scale=100), fig('Strong hands that bet', col('n', 'strong', 'bet'), 'pct', scale=100), fig('All hands that bet', [x['bet_n'] for x in R], 'pct', scale=100)],
   'source': {'kind': 'measured'}, 'showings': [showing(x, False, 'By type of hand: which hands bet and which check.') for x in pick]},
  {'id': 'price', 'kind': 'reason', 'from': ['balanced'], 'title': 'The big blind folds just often enough that a bluff barely pays',
   'says': 'A bluff with a hand that can never win has to work as often as its price. A balanced big blind folds only a little more often than that, so bluffing with nothing gains very little over giving up, and only some of those hands bluff.',
   'figures': [fig('How often the big blind folds to the bet', fold_n, 'pct', scale=100), fig('How often a bluff of that size must work', [x['need'] for x in R], 'pct', scale=100), fig('What a hand with nothing gains by bluffing', edge_n('air'), 'bb')],
   'source': {'kind': 'measured'}, 'showings': [showing(pick[0], False, "The big blind's answer to the bet: fold, call and raise.")]},
  {'id': 'showdown', 'kind': 'reason', 'from': ['balanced'], 'title': 'A hand that can win by checking loses by betting',
   'says': 'A weak pair or ace-high wins the pot some of the time just by checking. A bet gives that up whenever it is called, and against balanced folding it does not make enough back, so these hands check.',
   'figures': [fig('What a weak made hand wins by checking', col('n', 'thin', 'chk'), 'bb'), fig('What its best bet is worth', col('n', 'thin', 'bestbet'), 'bb'), fig('What a weak made hand loses by betting', [-(e) if e is not None else None for e in edge_n('thin')], 'bb'), fig('What a middling hand loses by betting', [-(e) if e is not None else None for e in edge_n('mid')], 'bb')],
   'source': {'kind': 'measured'}, 'showings': [showing(pick[1], False, 'One weak pair: what checking and betting are each worth.')]},
  {'id': 'pool', 'kind': 'tendency', 'from': ['price'], 'title': 'This pool folds rivers too often',
   'says': 'Taken as given for this rule: on the river the big blind gives up a quarter of the hands it should continue with. Whether your pool does is for you to judge; nothing here measures real players.',
   'opponent': 'opponent:pool', 'tendency': {'term': 'tendency:folds_too_much', 'strength': STR, 'street': 'river'},
   'figures': [fig('How often they fold to the same bets', fold_like, 'pct', bal=fold_n, holds=share(zip(fold_like, fold_n), lambda a, b: a > b), scale=100)],
   'source': {'kind': 'assumed', 'note': 'A what-if. A quarter of river calls and raises were turned into folds; everything else the big blind does is balanced play.'}, 'showings': []},
  {'id': 'bluff_all', 'kind': 'exploit', 'from': ['pool', 'showdown'], 'title': 'Bet every hand that is not strong',
   'says': 'With the extra folds a bluff makes more than a weak or middling hand wins by checking, so the line between betting and checking disappears: every hand bets' + (', mostly for half the pot.' if CC else ', nearly always all-in.'),
   'opponent': 'opponent:pool',
   'figures': [fig('Weak made hands that bet', col('f', 'thin', 'bet'), 'pct', bal=col('n', 'thin', 'bet'), holds=share(zip(col('f', 'thin', 'bet'), col('n', 'thin', 'bet')), lambda a, b: a > b + 0.02), scale=100),
               fig('Middling hands that bet', col('f', 'mid', 'bet'), 'pct', bal=col('n', 'mid', 'bet'), holds=share(zip(col('f', 'mid', 'bet'), col('n', 'mid', 'bet')), lambda a, b: a > b + 0.02), scale=100),
               fig('What a weak made hand gains by betting', edge_f('thin'), 'bb', bal=edge_n('thin')), fig('What a middling hand gains by betting', edge_f('mid'), 'bb', bal=edge_n('mid')),
               fig('Bets that are half the pot' if CC else 'Bets that are all-in', [x['half_f'] for x in R], 'pct', bal=[x['half_n'] for x in R], scale=100)],
   'source': {'kind': 'measured'}, 'showings': [showing(x, True, 'The same decision against the folder: every kind of hand bets.') for x in pick]},
  {'id': 'turn', 'kind': 'exploit', 'from': ['bluff_all'], 'title': 'One street earlier: check the turn to get there',
   'says': 'Because the river bet now wins so often, the turn is checked far more, strong hands included, to reach it. This assumes they still play the turn in balance; a pool that also folds turns too often would change it.',
   'opponent': 'opponent:pool',
   'figures': [fig('Turn bets after the big blind checks', [x['bet_f'] for x in T], 'pct', bal=[x['bet_n'] for x in T], holds=share([(x['bet_f'], x['bet_n']) for x in T], lambda a, b: a < b - 0.02), scale=100),
               fig('Strong hands that bet the turn', tb('sf', 'strong'), 'pct', bal=tb('sn', 'strong'), scale=100), fig('Hands with nothing that bet the turn', tb('sf', 'air'), 'pct', bal=tb('sn', 'air'), scale=100)],
   'source': {'kind': 'measured'}, 'showings': [{'pack': 'hu20a_raise', 'file': pick[0]['flop'] + '.plib', 'board': pick[0]['board'][:8], 'path': f"flop/BB_check/SB_{pick[0]['flop_bet']}/BB_call/turn={pick[0]['turn']}/BB_check", 'habit': {'id': 'folds_too_much', 'strength': 0.25, 'street': 'river'}, 'look': 'The turn decision: how much less it bets.'}]},
  {'id': 'mild', 'kind': 'exploit', 'from': ['pool'], 'title': 'Against a player who folds only a little too much',
   'says': 'At half the strength (an eighth of continues become folds) the same plays appear, smaller: the turn is still checked more, and the gain is a little under half.',
   'opponent': 'opponent:regular',
   'figures': [fig('Turn bets after the big blind checks', [x['bet_h'] for x in T], 'pct', bal=[x['bet_n'] for x in T], scale=100), fig('Gain, as a share of the pot on the turn', gain_h_pct, 'pot', holds=share([(x['gain_h'], 0) for x in T], lambda a, b: a > 0.01))],
   'source': {'kind': 'measured'}, 'showings': [{'pack': 'hu20a_raise', 'file': pick[1]['flop'] + '.plib', 'board': pick[1]['board'][:8], 'path': f"flop/BB_check/SB_{pick[1]['flop_bet']}/BB_call/turn={pick[1]['turn']}/BB_check", 'habit': {'id': 'folds_too_much', 'strength': 0.125, 'street': 'river'}, 'look': 'The turn decision against the milder folder.'}]},
  {'id': 'risk', 'kind': 'risk', 'from': ['bluff_all', 'turn'], 'title': 'What it is worth, and what it risks',
   'says': 'If the read is right this is worth a large share of the pot each time the turn is reached. It is also far from balanced: an opponent who notices and starts calling can take much of the pot back. The solve plays the read to the limit. A smaller step the same way risks less; how much of the gain it keeps has not been measured.',
   'figures': [fig('Gain, as a share of the pot on the turn', gain_pct, 'pot', holds=share([(x['gain'], 0) for x in T], lambda a, b: a > 0.01)), fig('Gain in big blinds each time the turn is reached', [x['gain'] for x in T], 'bb'),
               fig('Gain if they fold only half as much too often', gain_h_pct, 'pot'), fig('What a perfect counter could win back, as a share of the pot', [x['open'] for x in T], 'pot')],
   'source': {'kind': 'measured'}, 'showings': []},
]
flops = len(recs)
if not CC: chain = [b for b in chain if b['id'] not in ('turn', 'mild')]
for b in chain: b['from'] = [f for f in b['from'] if f in [c['id'] for c in chain]]
rule = {'v': 1, 'id': 'river-bluff-ip-after-check-through' if CC else 'river-third-bet-ip', 'revision': 1,
  'title': 'In position on the river after the turn checks through: which hands bet' if CC else 'In position on the river after betting flop and turn: which hands bet a third time',
  'aliases': ['river stab after check check', 'bluffing the river when the turn checked through', 'delayed river bluff in position', 'bluff more rivers against players who give up', 'bet when checked to twice'] if CC else ['triple barrel', 'third barrel bluff', 'firing the river after two bets', 'river shove as a bluff', 'give up or fire the river'],
  'family': 'River betting in position',
  'where': {'players': ['players:2'], 'depth': ['depth:mid'], 'pot': ['pot:raised'], 'seat': ['seat:ip'], 'role': ['role:raiser'], 'street': ['street:river'], 'facing': ['facing:check'], 'line': ['line:checked_through', 'line:flop_bet_called'] if CC else ['line:two_bets_called']},
  'about': ['play:bluff', 'play:value', 'play:check', 'hand:air', 'hand:medium', 'hand:missed_draw', 'idea:price', 'idea:showdown_value'] + (['play:delayed_cbet', 'idea:plan_ahead'] if CC else ['play:barrel', 'play:shove', 'size:allin']),
  'chain': chain, 'links': [{'to': 'river-third-bet-ip' if CC else 'river-bluff-ip-after-check-through', 'kind': 'see_also'}],
  'sample': {'spot': '20 bb heads-up with an ante: the small blind raises, the big blind calls; the flop goes check, bet, call; ' + ('the turn checks through' if CC else 'the turn goes check, bet, call') + '; the big blind checks the river',
             'flops': flops, 'decisions': len(R), 'accuracy': 0.15,
             'limits': ['The flop is played in balance in both solves; only the turn and river were solved again against the folder.', 'Three turn cards on each flop and ' + ('two river cards' if CC else 'one river card') + ' on each turn, picked at random; every spot counts the same.', 'One menu of bet sizes: half the pot and the pot on the turn and river' + ('.' if CC else '; at this depth the larger river bet is all-in.'), 'Hands are grouped by their chance to win at this decision: nothing (under 10%), weak made hands (10 to 33%), middling (33 to 67%), strong (over 67%).', 'Against the folder the turn is played differently, so the hands that reach this river are not quite the same in the two solves.', 'The pool figure is a what-if, not a measurement of real players.'],
             'made': datetime.date.today().isoformat(), 'engine': 'Lockpick GTO 0.16.0'},
  'grade': 'fair' if flops >= 40 else 'thin'}
json.dump(rule, open(dest, 'w'), indent=1)
print(f"{flops} flops ({len(bad)} failed: {bad}), {len(T)} turn spots, {len(R)} river spots ({AFTER}); pot {pot:.2f}")
for b in chain:
    print(f"\n[{b['kind']}] {b['title']}\n  {b['says']}")
    for f in b['figures']: print(f"    {f['label']}: {f['value']}{'' if f['unit']=='x' else ' ' + f['unit']}" + (f" (balanced {f['balanced']})" if 'balanced' in f else '') + f" [{f['low']}..{f['high']}]" + (f" holds {f['holds']}" if 'holds' in f else ''))
print('\nshowings:', [(p['board'], p['flop']) for p in pick])
