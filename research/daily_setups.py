# Daily-candle setups, 2014-2026 NIFTY, 25k-scaled pts, cost 5 per trade (+ overnight: no theta modelled here, noted separately).
import json,collections
raw={}
for f,lo,hi in (('/home/claude/bt/d3.json','0','2023-01-01'),('/home/claude/bt/a3.json','2023-01-01','9')):
    for k,v in json.load(open(f)).items():
        if lo<=k<hi: raw[k]=v
DL=sorted(k for k in raw if len(raw[k])>=100)
Dd=[dict(D=D,o=raw[D][0][0],h=max(b[1] for b in raw[D]),l=min(b[2] for b in raw[D]),c=raw[D][-1][3],bars=raw[D]) for D in DL]
def hold_trade(i,s,ent,sl,tg,maxd,intraday_start=None):
    """enter on day i at price ent (after minute intraday_start if given), SL/TG checked on 3m bars, exit close of day i+maxd-1"""
    K=ent/25000
    for k in range(i,min(i+maxd,len(Dd))):
        for b in Dd[k]['bars']:
            if k==i and intraday_start is not None and b[4]<intraday_start: continue
            if (s>0 and b[2]<=sl) or (s<0 and b[1]>=sl): return (sl-ent)*s/K-5, k-i+1
            if tg and ((s>0 and b[1]>=tg) or (s<0 and b[2]<=tg)): return (tg-ent)*s/K-5, k-i+1
    k=min(i+maxd,len(Dd))-1
    return (Dd[k]['c']-ent)*s/K-5, k-i+1
def intraday_break(i,H,L,dirn=0,last=900):
    """first 3m close beyond H/L on day i -> (s, entry=next bar open, minute)"""
    b=Dd[i]['bars']
    for j,x in enumerate(b[:-1]):
        if x[4]>last: break
        if x[3]>H and dirn>=0: return 1,b[j+1][0],b[j+1][4]
        if x[3]<L and dirn<=0: return -1,b[j+1][0],b[j+1][4]
    return None
R=collections.defaultdict(list)
for i in range(21,len(Dd)):
    p,q,t=Dd[i-1],Dd[i-2],Dd[i]
    rng=lambda d:d['h']-d['l']
    avg=sum(rng(Dd[k]) for k in range(i-20,i))/20
    for maxd in (1,3,5):
        # 1. Daily close breakout: yesterday closed above day-before high -> buy today open, SL yesterday low
        if p['c']>q['h']:
            R[f'1 close>PDH -> buy open, SL ylow, {maxd}d'].append((t['D'],)+hold_trade(i,1,t['o'],p['l'],None,maxd))
        if p['c']<q['l']:
            R[f'1 close<PDL -> sell open, SL yhigh, {maxd}d'].append((t['D'],)+hold_trade(i,-1,t['o'],p['h'],None,maxd))
        # 2. Daily rejection (failed break): yesterday high>PDH but closed back below PDH -> sell today open, SL yhigh, TG 2R
        if p['h']>q['h'] and p['c']<q['h'] and p['c']<p['o']:
            e=t['o'];sl=p['h'];r_=sl-e
            if r_>0: R[f'2 rejected PDH (upper wick) -> PE, {maxd}d'].append((t['D'],)+hold_trade(i,-1,e,sl,e-2*r_,maxd))
        if p['l']<q['l'] and p['c']>q['l'] and p['c']>p['o']:
            e=t['o'];sl=p['l'];r_=e-sl
            if r_>0: R[f'2 rejected PDL (lower wick) -> CE, {maxd}d'].append((t['D'],)+hold_trade(i,1,e,sl,e+2*r_,maxd))
        # 3. Inside day: yesterday inside day-before -> today intraday break of yesterday H/L, SL other side, TG 2R
        if p['h']<q['h'] and p['l']>q['l']:
            x=intraday_break(i,p['h'],p['l'])
            if x:
                s,e,m=x;sl=p['l'] if s>0 else p['h'];r_=(e-sl)*s
                if r_>0: R[f'3 inside day break, SL other side, 2R, {maxd}d'].append((t['D'],)+hold_trade(i,s,e,sl,e+s*2*r_,maxd,m))
        # 4. NR7: yesterday narrowest of 7 -> today intraday break, SL mid
        if rng(p)==min(rng(Dd[k]) for k in range(i-7,i)):
            x=intraday_break(i,p['h'],p['l'])
            if x:
                s,e,m=x;sl=(p['h']+p['l'])/2;r_=(e-sl)*s
                if r_>0: R[f'4 NR7 break, SL mid, 2R, {maxd}d'].append((t['D'],)+hold_trade(i,s,e,sl,e+s*2*r_,maxd,m))
        # 5. 20-day breakout (Donchian) intraday, SL yesterday low/high
        hh=max(Dd[k]['h'] for k in range(i-20,i));ll=min(Dd[k]['l'] for k in range(i-20,i))
        x=intraday_break(i,hh,ll)
        if x:
            s,e,m=x;sl=p['l'] if s>0 else p['h'];r_=(e-sl)*s
            if r_>0: R[f'5 20-day high/low break, SL yday, {maxd}d'].append((t['D'],)+hold_trade(i,s,e,sl,None,maxd,m))
        # 6. Big day follow-through: yesterday range>1.5x avg and closed in top/bottom 20% -> today same direction at open
        if rng(p)>1.5*avg:
            pos=(p['c']-p['l'])/rng(p)
            if pos>0.8: R[f'6 big up day close high -> CE next open, SL mid, {maxd}d'].append((t['D'],)+hold_trade(i,1,t['o'],(p['h']+p['l'])/2,None,maxd))
            if pos<0.2: R[f'6 big down day close low -> PE next open, SL mid, {maxd}d'].append((t['D'],)+hold_trade(i,-1,t['o'],(p['h']+p['l'])/2,None,maxd))
out=[]
for k,T in R.items():
    Y=collections.defaultdict(float)
    for D,v,n in T: Y[D[:4]]+=v
    a=sum(v for D,v,n in T if D<'2020');b=sum(v for D,v,n in T if D>='2020')
    rec=sum(v for D,v,n in T if D>='2023')
    out.append((min(a,b),f"{k:52} {len(T):4}tr win{sum(v>0 for _,v,_ in T)/len(T):4.0%} avg{sum(v for _,v,_ in T)/len(T):+6.1f} | 14-19 {a:+6.0f} | 20-26 {b:+6.0f} | 23-26 {rec:+5.0f} | +yrs {sum(v>0 for v in Y.values())}/{len(Y)}"))
for _,s in sorted(out,reverse=True): print(s)
