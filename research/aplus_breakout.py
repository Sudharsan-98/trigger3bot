# On A+ days (engine.aplus_lots==2: open below PDL or big first 15m), trade the range breakout either side, hold to close.
exec(open('bot_plus_fc.py').read().split('print("from"')[0])
import collections
FC3=[dict(a,v=a['v']*3) for a in fc_trades()]
def aplus_trades(rng_end=615,last=780,slm='mid',maxR=None,rr=None,which='any',retest=False):
    T=[]
    for i in range(21,len(DL)):
        D=DL[i]
        if D[:7]<start: continue
        b=days[D];p=days[DL[i-1]];o=b[0]['o'];K=o/25000
        below=o<min(x['l'] for x in p); above=o>max(x['h'] for x in p)
        ap=E.aplus_lots(days,DL,i)==2
        if which=='any' and not ap: continue
        if which=='belowPDL' and not below: continue
        if which=='big15' and not (ap and not below): continue
        r=[x for x in b if x['m']<rng_end];H=max(x['h'] for x in r);L=min(x['l'] for x in r)
        for j,x in enumerate(b):
            if x['m']<rng_end: continue
            if x['m']>last or j+1>=len(b): break
            s=1 if x['c']>H else -1 if x['c']<L else 0
            if not s: continue
            ent=b[j+1]['o'];sl=(H+L)/2 if slm=='mid' else (L if s>0 else H)-s*3*K
            R=(ent-sl)*s
            if R<8*K or (maxR and R>maxR*K): break
            tg=ent+s*rr*R if rr else None;out=None;xm=b[-1]['m']
            for y in b[j+1:]:
                if (s>0 and y['l']<=sl) or (s<0 and y['h']>=sl): out=-R;xm=y['m'];break
                if tg and ((s>0 and y['h']>=tg) or (s<0 and y['l']<=tg)): out=rr*R;xm=y['m'];break
                if y['m']>=912: out=(y['c']-ent)*s;xm=y['m'];break
            if out is None: out=(b[-1]['c']-ent)*s
            T.append(dict(D=D,em=b[j+1]['m'],xm=xm,v=out/K-COST,nm='AP',side=s,R=R/K));break
    return T
def half(T):
    a=sum(t['v'] for t in T if t['D']<'2021');c=sum(t['v'] for t in T if t['D']>='2021')
    rec=sum(t['v'] for t in T if t['D']>='2023')
    return f"16-20 {a:+.0f} | 21-26 {c:+.0f} | 23-26 {rec:+.0f}"
for which in ('any','belowPDL','big15'):
  for rng_end,nm in ((570,'15m'),(615,'1hr')):
    for slm in ('mid','other'):
      for rr in (None,3):
        T=aplus_trades(rng_end=rng_end,slm=slm,rr=rr,which=which)
        if not T: continue
        print(f"{which:8} {nm} SL={slm:5} X={'hold' if not rr else '3R'}: {len(T)}tr avg{sum(t['v'] for t in T)/len(T):+.1f} avgR {sum(t['R'] for t in T)/len(T):.0f} | {half(T)}")
print("=====")
base=BOT+FC3
summ(base,"Bot + FC3 (current)")
for cap in (None,150,120,100):
    T=aplus_trades(rng_end=615,slm='mid',rr=3,which='any',maxR=cap)
    summ(T,f"A+ 1hr break, SL mid, 3R, cap {cap}")
    summ(base+T,f"  Bot+FC3 + A+break cap {cap}")
T=aplus_trades(rng_end=615,slm='mid',rr=3,which='any')
print("CE",round(sum(t['v'] for t in T if t['side']>0)),"PE",round(sum(t['v'] for t in T if t['side']<0)), "overlap w/ bot:",sum(1 for a in T if overlap(a)))
for t in T:
    if t['D']>='2026-10-01': print(" ",t['D'],'CE' if t['side']>0 else 'PE',round(t['v']),'R',round(t['R']))
