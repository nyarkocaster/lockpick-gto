import sys
from functools import lru_cache
def count(N, nb, nr, K):
    @lru_cache(None)
    def rec(inm, pend, cur, raises, opened):
        # returns (decisions, foldouts, tuple of street-end counts by players left 2..N)
        ins=[p for p in range(N) if inm>>p&1]
        if len(ins)==1: return (0,1,(0,)*(N+1))
        if pend==0:
            t=[0]*(N+1); t[len(ins)]=1; return (0,0,tuple(t))
        # next to act: first pending at or after cur cyclically
        p=cur
        while not (pend>>p&1): p=(p+1)%N
        nxt=(p+1)%N
        res=[1,0,[0]*(N+1)]
        def add(r):
            res[0]+=r[0]; res[1]+=r[1]
            for i in range(N+1): res[2][i]+=r[2][i]
        if not opened:
            add(rec(inm, pend&~(1<<p), nxt, raises, False))            # check
            for _ in range(nb): add(rec(inm, inm&~(1<<p), nxt, 0, True))  # bet
        else:
            add(rec(inm&~(1<<p), pend&~(1<<p), nxt, raises, True))     # fold
            add(rec(inm, pend&~(1<<p), nxt, raises, True))              # call
            if raises<K:
                for _ in range(nr): add(rec(inm, inm&~(1<<p), nxt, raises+1, True))
        return (res[0],res[1],tuple(res[2]))
    full=(1<<N)-1
    return rec(full, full, 0, 0, False)
print("players | sizes | raises allowed after the bet | decisions | street ends by players left (2..N) | total street ends")
for N in range(2,7):
    for nb,nr,K in [(1,1,1),(2,1,0),(2,1,1),(2,1,2),(2,2,2)]:
        d,f,t=count(N,nb,nr,K)
        print(N,f"{nb} bet/{nr} raise",K,d,list(t[2:]),sum(t))
