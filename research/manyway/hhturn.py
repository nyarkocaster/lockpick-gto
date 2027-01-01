"""Count turn starts in hand histories (PokerStars layout): players left, pot, smallest stack left, board. Writes turn_spots.csv (no names, no hole cards)."""
import re, sys, glob, collections, csv
money = lambda s: float(s.replace(',', ''))
rows = []; nh = 0
for f in glob.glob(sys.argv[1] + "/Hold'em no-limit*.txt"):
    for hand in open(f, errors='ignore').read().split('\n\n\n'):
        if '*** TURN ***' not in hand: nh += hand.startswith('PokerStars'); continue
        nh += 1
        m = re.search(r'\(\$?([\d.]+)/\$?([\d.]+)\)', hand); bb = money(m.group(2)) if m else 0
        if not bb: continue
        stack = {a: money(b) for a, b in re.findall(r'^Seat \d+: (\S+) \(\$?([\d.,]+) in chips\)', hand, re.M)}
        put = collections.defaultdict(float); street = collections.defaultdict(float); live = set(stack); ok = True
        body = hand.split('*** TURN ***')[0]
        for line in body.split('\n'):
            if line.startswith('*** FLOP'): street = collections.defaultdict(float); continue
            m = re.match(r'(\S+): (posts [a-z ]+|calls|bets|raises|folds|checks)\s*\$?([\d.,]*)(?: to \$?([\d.,]+))?', line)
            if m:
                p, a, x, to = m.groups()
                if p not in stack: ok = False; break
                if a == 'folds': live.discard(p)
                elif a.startswith('raises') and not to: ok = False; break
                elif a.startswith('raises'): put[p] += money(to) - street[p]; street[p] = money(to)
                elif a != 'checks' and x: put[p] += money(x); street[p] += money(x)
            m = re.match(r'Uncalled bet \(\$?([\d.,]+)\) returned to (\S+)', line)
            if m: put[m.group(2)] -= money(m.group(1))
        if not ok or len(live) < 2: continue
        pot = sum(put.values()); left = [stack[p] - put[p] for p in live]
        if pot <= 0 or min(left) <= 0.001: continue   # someone already all-in
        bd = re.search(r'\*\*\* TURN \*\*\* \[([^\]]+)\] \[([^\]]+)\]', hand)
        if not bd: continue
        rows.append((len(live), len(stack), round(pot / bb, 2), round(min(left) / pot, 3), round(max(left) / pot, 3), bd.group(1) + ' ' + bd.group(2)))
csv.writer(open('turn_spots.csv', 'w', newline='')).writerows([('players_left', 'dealt', 'pot_bb', 'min_stack_pots', 'max_stack_pots', 'board')] + rows)
import numpy as np
print('hands', nh, 'turn starts with nobody all-in', len(rows)); a = np.array([r[0] for r in rows]); s = np.array([r[3] for r in rows]); pb = np.array([r[2] for r in rows])
for k in range(2, 7):
    m = a == k
    if m.sum(): print(k, 'left:', m.sum(), f'{100*m.mean():.1f}%', 'stack/pot pct 10/50/90', np.percentile(s[m], [10, 50, 90]).round(2), 'pot bb median', np.median(pb[m]))
