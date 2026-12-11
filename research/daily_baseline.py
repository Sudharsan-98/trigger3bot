exec(open('daily_setups.py').read().split("R=collections")[0])
import collections
for maxd in (1,3,5):
  for s in (1,-1):
    T=[]
    for i in range(21,len(Dd)):
        p,t=Dd[i-1],Dd[i]
        sl=p['l'] if s>0 else p['h']
        if (t['o']-sl)*s<=0: continue
        T.append((t['D'],)+hold_trade(i,s,t['o'],sl,None,maxd))
    a=sum(v for D,v,n in T if D<'2020');b=sum(v for D,v,n in T if D>='2020');rec=sum(v for D,v,n in T if D>='2023')
    print(f"BASELINE every day {'BUY' if s>0 else 'SELL'} open, SL yday {'low' if s>0 else 'high'}, {maxd}d: {len(T)}tr avg{sum(v for _,v,_ in T)/len(T):+.1f} | 14-19 {a:+.0f} | 20-26 {b:+.0f} | 23-26 {rec:+.0f}")
