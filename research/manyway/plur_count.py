import sys,glob,re,collections
files=glob.glob(sys.argv[1]+'/*')
hands=[]
for f in files:
    txt=open(f,errors='replace').read()
    hands+= [h for h in re.split(r'\n\s*\n(?=PokerStars)', txt) if h.strip()]
tot=len(hands)
trans=collections.Counter(); flopn=collections.Counter()
streets=['*** FLOP ***','*** TURN ***','*** RIVER ***','*** SHOW DOWN ***']
for h in hands:
    lines=h.split('\n')
    seats=sum(1 for l in lines if re.match(r'Seat \d+: .* in chips',l))
    alive=seats; counts={}; allin=set(); cur='pre'
    seen=[]
    for l in lines:
        if l.startswith('*** FLOP'): cur='flop'; counts['flop']=alive
        elif l.startswith('*** TURN'): cur='turn'; counts['turn']=alive
        elif l.startswith('*** RIVER'): cur='river'; counts['river']=alive
        elif l.startswith('*** SHOW') or l.startswith('*** SUMMARY'): 
            counts.setdefault('end',alive); 
            if l.startswith('*** SUMMARY'): break
        elif ': folds' in l: alive-=1
    if 'flop' in counts:
        flopn[counts['flop']]+=1
        trans[('flop',counts['flop'],'turn',counts.get('turn',0))]+=1
        if 'turn' in counts: trans[('turn',counts['turn'],'river',counts.get('river',0))]+=1
print('hands',tot,'flops by players',sorted(flopn.items()))
for k in sorted(trans): print(k,trans[k])
