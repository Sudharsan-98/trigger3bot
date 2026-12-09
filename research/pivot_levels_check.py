import json
d=json.load(open('/home/claude/bt/a5.json'))
days={k:[dict(o=o,h=h,l=l,c=c,m=m) for o,h,l,c,m in v if m<=925] for k,v in d.items()}
DL=sorted(x for x in days if len(days[x])>=60)
hm=lambda m:f"{m//60}:{m%60:02d}"
def zig(b,th):
    piv=[];dirn=0;ext=b[0];exi=0
    for i,x in enumerate(b):
        if dirn>=0:
            if x['h']>=ext['h']: ext,exi=x,i
            if dirn==1 and ext['h']-x['l']>=th: piv.append(('H',exi,ext['h']));dirn=-1;ext,exi=x,i;continue
        if dirn<=0:
            if x['l']<=ext['l'] or dirn==0 and ext is b[0]: pass
            if x['l']<=ext['l']: ext,exi=x,i
            if dirn==-1 and x['h']-ext['l']>=th: piv.append(('L',exi,ext['l']));dirn=1;ext,exi=x,i;continue
        if dirn==0:
            if x['h']-b[0]['l']>=th: dirn=1;ext,exi=x,i
            elif b[0]['h']-x['l']>=th: dirn=-1;ext,exi=x,i
    return piv
for i,dd in enumerate(DL):
    if dd<'2026-12-01': continue
    b=days[dd];p=days[DL[i-1]];p2=days[DL[i-2]]
    PH=max(x['h'] for x in p);PL=min(x['l'] for x in p);PC=p[-1]['c']
    f=b[:3];FH=max(x['h'] for x in f);FL=min(x['l'] for x in f)
    pf=p[:3];pFH=max(x['h'] for x in pf);pFL=min(x['l'] for x in pf)
    P2H=max(x['h'] for x in p2);P2L=min(x['l'] for x in p2)
    ppiv=[(t,v) for t,_,v in zig(p,40)]
    lv={'PDH':PH,'PDL':PL,'PDC':PC,'1stH':FH,'1stL':FL,'OPEN':b[0]['o'],'y1stH':pFH,'y1stL':pFL,'D2H':P2H,'D2L':P2L}
    for n,(t,v) in enumerate(ppiv): lv[f'ySw{t}{n}']=v
    dh=max(x['h'] for x in b);dl=min(x['l'] for x in b)
    print(f"\n=== {dd} open {b[0]['o']:.0f} ({b[0]['o']-PC:+.0f} vs PDC {PC:.0f}) | PDH {PH:.0f} PDL {PL:.0f} | 1st15 {FL:.0f}-{FH:.0f} | day {dl:.0f}-{dh:.0f} close {b[-1]['c']:.0f}")
    for t,j,v in zig(b,40):
        near=sorted(((abs(v-L),k,L) for k,L in lv.items() if abs(v-L)<=15))
        rnd=round(v/100)*100
        tag=', '.join(f"{k} {L:.0f}({v-L:+.0f})" for _,k,L in near) or '-'
        if abs(v-rnd)<=10: tag+=f" | round {rnd}"
        print(f"  {'TOP' if t=='H' else 'BOT'} {hm(b[j]['m'])} {v:.0f}  near: {tag}")

import random,numpy as np
random.seed(1)
res={}
for th in [40]:
  for key in ['ySw','PDH/PDL','1st15','round100','OPEN/PDC']:
    piv_d=[];rnd_d=[]
    for i,dd in enumerate(DL):
        if dd<'2023-01-01' or i<2: continue
        b=days[dd];p=days[DL[i-1]];k=b[0]['o']/25000
        if key=='ySw': L=[v for _,_,v in zig(p,40*k)]
        elif key=='PDH/PDL': L=[max(x['h'] for x in p),min(x['l'] for x in p)]
        elif key=='1st15': L=[max(x['h'] for x in b[:3]),min(x['l'] for x in b[:3])]
        elif key=='round100': L=[r*100 for r in range(int(min(x['l'] for x in b)//100)-1,int(max(x['h'] for x in b)//100)+2)]
        else: L=[b[0]['o'],p[-1]['c']]
        if not L: continue
        L=np.array(L)
        pv=[(t,j,v) for t,j,v in zig(b,40*k) if j>=3 or key!='1st15']
        for t,j,v in pv:
            piv_d.append(np.min(np.abs(L-v))/k)
            # random comparison: random bar in same day, random high or low
            x=random.choice(b[3:]); rv=x['h'] if t=='H' else x['l']
            rnd_d.append(np.min(np.abs(L-rv))/k)
    piv_d=np.array(piv_d);rnd_d=np.array(rnd_d)
    print(f"{key:9} pivots {len(piv_d)} | within 5pts: pivots {100*np.mean(piv_d<=5):.1f}% vs random {100*np.mean(rnd_d<=5):.1f}% | within 10: {100*np.mean(piv_d<=10):.1f}% vs {100*np.mean(rnd_d<=10):.1f}%")
