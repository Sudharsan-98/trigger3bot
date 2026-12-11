import json,collections
exec(open('daily_setups.py').read().split("def hold_trade")[0])
# Nov 2026 split: overnight gap vs intraday
for mo in ('2026-10','2026-11','2026-12'):
    g=it=0
    for i in range(1,len(Dd)):
        if Dd[i]['D'][:7]==mo: g+=Dd[i]['o']-Dd[i-1]['c']; it+=Dd[i]['c']-Dd[i]['o']
    print(f"{mo}: overnight gaps {g:+.0f} | intraday (open->close) {it:+.0f}")
# Overnight carry: buy at ~15:12 (last bar close), sell next day ~9:20 (first 5 min close). 25k pts, cost 5, theta ~ 3 pts/night assumed.
def last_px(d): return d['bars'][-1][3]
def exit_px(d): return [b for b in d['bars'] if b[4]<=560][-1][3]
cl=[d['c'] for d in Dd]
ema=[];e=cl[0]
for c in cl: e=c*2/21+e*19/21; ema.append(e)
def test(name,cond,s,theta=3):
    T=[]
    for i in range(21,len(Dd)-1):
        if not cond(i): continue
        K=last_px(Dd[i])/25000
        v=(exit_px(Dd[i+1])-last_px(Dd[i]))*s/K-5-theta
        T.append((Dd[i]['D'],v))
    Y=collections.defaultdict(float)
    for D,v in T: Y[D[:4]]+=v
    a=sum(v for D,v in T if D<'2020');b=sum(v for D,v in T if D>='2020');r=sum(v for D,v in T if D>='2023')
    print(f"{name:52} {len(T):4}tr win{sum(v>0 for _,v in T)/len(T):4.0%} avg{sum(v for _,v in T)/len(T):+5.1f} | 14-19 {a:+6.0f} | 20-26 {b:+6.0f} | 23-26 {r:+6.0f} | +yrs {sum(v>0 for v in Y.values())}/{len(Y)}")
up5=lambda i: cl[i]>cl[i-5]
test("CE overnight EVERY day",lambda i:True,1)
test("CE overnight if close>EMA20",lambda i:cl[i]>ema[i],1)
test("CE overnight if 5d up",up5,1)
test("CE overnight if close>EMA20 and EMA20 rising",lambda i:cl[i]>ema[i] and ema[i]>ema[i-5],1)
test("CE overnight if today closed in top 25% of range",lambda i:(Dd[i]['c']-Dd[i]['l'])/(Dd[i]['h']-Dd[i]['l']+1e-9)>0.75,1)
test("CE overnight: EMA20 up + close top 25%",lambda i:cl[i]>ema[i] and ema[i]>ema[i-5] and (Dd[i]['c']-Dd[i]['l'])/(Dd[i]['h']-Dd[i]['l']+1e-9)>0.75,1)
test("PE overnight if close<EMA20 and EMA20 falling",lambda i:cl[i]<ema[i] and ema[i]<ema[i-5],-1)
test("PE overnight: EMA20 down + close bottom 25%",lambda i:cl[i]<ema[i] and ema[i]<ema[i-5] and (Dd[i]['c']-Dd[i]['l'])/(Dd[i]['h']-Dd[i]['l']+1e-9)<0.25,-1)
print("--- theta sensitivity (index-pt equivalent per night)")
top=lambda i:(Dd[i]['c']-Dd[i]['l'])/(Dd[i]['h']-Dd[i]['l']+1e-9)>0.75
for th in (8,12,15):
    test(f"top25% close, theta {th}",top,1,theta=th)
    test(f"5d up, theta {th}",up5,1,theta=th)
    test(f"top25% + 5d up, theta {th}",lambda i:top(i) and up5(i),1,theta=th)
# worst nights + monthly for top25%+5d up
T=[(Dd[i]['D'],(exit_px(Dd[i+1])-last_px(Dd[i]))/(last_px(Dd[i])/25000)) for i in range(21,len(Dd)-1) if top(i) and up5(i)]
print("top25%+5d up trades",len(T),"worst nights",sorted(round(v) for _,v in T)[:6])
M=collections.defaultdict(float)
for D,v in T: M[D[:7]]+=v-13
print("months + (theta 8)",sum(v>0 for v in M.values()),"/",len(M),"worst month",round(min(M.values())))
print("Oct-Dec 2026:",[(D,round(v)) for D,v in T if D>='2026-10'])
