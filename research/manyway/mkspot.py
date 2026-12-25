#!/usr/bin/env python3
"""Write a river spot for nriver: players, board, pot, stack, and each seat's hands."""
import sys
R = "23456789TJQKA"; S = "cdhs"
def card(s): return R.index(s[0]) * 4 + S.index(s[1])
def expand(tok):
    out = []
    def combos(a, b, kind):
        if a == b: return [(a*4+x, b*4+y) for x in range(4) for y in range(x+1, 4)]
        if kind == 's': return [(a*4+x, b*4+x) for x in range(4)]
        if kind == 'o': return [(a*4+x, b*4+y) for x in range(4) for y in range(4) if x != y]
        return [(a*4+x, b*4+y) for x in range(4) for y in range(4)]
    plus = tok.endswith('+'); tok = tok.rstrip('+')
    if '-' in tok:
        hi, lo = tok.split('-')
        a, b1 = R.index(hi[0]), R.index(hi[1]); b0 = R.index(lo[1]); kind = hi[2:] or ''
        if hi[0] == hi[1]:
            for r in range(R.index(lo[0]), a + 1): out += combos(r, r, '')
        else:
            for b in range(b0, b1 + 1): out += combos(a, b, kind)
        return out
    a, b = R.index(tok[0]), R.index(tok[1]); kind = tok[2:]
    if a == b:
        for r in range(a, 13 if plus else a + 1): out += combos(r, r, '')
    else:
        for bb in range(b, a if plus else b + 1): out += combos(a, bb, kind)
    return out
WIDE = ["99-22,A9s-A2s,K9s-K2s,Q9s+,J9s+,T8s+,97s+,86s+,75s+,65s,54s,ATo-A8o,KTo+,QTo+,JTo",
        "TT-22,AJs-A2s,KTs+,QTs+,JTs,T9s,98s,87s,76s,AQo-ATo,KQo,KJo",
        "AA-22,AKs-A2s,K9s+,Q9s+,J9s+,T8s+,98s,87s,76s,65s,AKo-ATo,KJo+,QJo"]
NARROW = ["99-66,A9s-A7s,KTs+,QTs+,JTs,T9s,98s,KQo", "TT-77,AJs-ATs,KQs,QJs,JTs,AQo", "AA-TT,AKs-ATs,KQs,KJs,QJs,AKo,AQo"]
def main():
    n, board, pot, stack, kind, out = int(sys.argv[1]), sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5], sys.argv[6]
    b = [card(board[i:i+2]) for i in range(0, len(board), 2)]
    src = WIDE if kind == 'wide' else NARROW
    with open(out, 'w') as f:
        f.write(f"{n} {pot} {stack}\n" + " ".join(map(str, b)) + "\n")
        for p in range(n):
            hs = set()
            for tok in src[p % 3].split(','):
                for (x, y) in expand(tok):
                    if x in b or y in b: continue
                    hs.add((min(x, y), max(x, y)))
            hs = sorted(hs)
            f.write(f"{len(hs)}\n" + "".join(f"{x} {y} 1\n" for x, y in hs))
main()
