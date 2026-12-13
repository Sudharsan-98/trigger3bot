# Where do we lose? Realistic option P&L (model A: 0.65 x pts - 9/sqrt(DTE) per hour - 2, expiry >=4 days) on all 2022-09..2026-12 trades.
import io,contextlib,math,collections,datetime,csv
R=list(csv.DictReader(open('/home/claude/NIFTY_7setups_option_trades.csv')))
for r in R:
    r['v']=float(r['option_pnl_A']);r['h']=float(r['hours']);r['p']=float(r['nifty_points']);r['m']=int(r['entry_time'][:2])*60+int(r['entry_time'][3:])
def tab(title,key,order=None):
    G=collections.defaultdict(list)
    for r in R: G[key(r)].append(r['v'])
    print(f"\n== {title}")
    for k in (order or sorted(G)):
        if k not in G: continue
        L=G[k];print(f"  {str(k):22} n{len(L):4} win{sum(x>0 for x in L)/len(L):4.0%} avg Rs{sum(L)/len(L):+6.0f} total Rs{sum(L)/1000:+6.0f}k")
tab("by exit result",lambda r:r['exit_time']>='15:1' and 'EOD 15:12' or 'before 15:12')
tab("by hold time",lambda r:'<30m' if r['h']<0.5 else '30m-1h' if r['h']<1 else '1-2h' if r['h']<2 else '2-3h' if r['h']<3 else '3-4h' if r['h']<4 else '4h+',['<30m','30m-1h','1-2h','2-3h','3-4h','4h+'])
tab("by entry hour",lambda r:r['entry_time'][:2])
tab("by weekday",lambda r:datetime.date.fromisoformat(r['date']).strftime('%a'),['Mon','Tue','Wed','Thu','Fri'])
tab("by side",lambda r:r['side'])
tab("by trend20",lambda r:r['trend20'])
tab("by ATR",lambda r:'<150' if float(r['atr14'])<150 else '150-200' if float(r['atr14'])<200 else '200-250' if float(r['atr14'])<250 else '250+')
tab("side x trend",lambda r:r['side']+' '+r['trend20'])
# trades on same day: 1st vs 2nd
by=collections.defaultdict(list)
for r in R: by[r['date']].append(r)
first,second,after_loss,after_win=[],[],[],[]
for D,L in by.items():
    L.sort(key=lambda r:r['m'])
    first.append(L[0]['v'])
    for i in range(1,len(L)):
        second.append(L[i]['v'])
        (after_loss if L[i-1]['v']<0 else after_win).append(L[i]['v'])
f=lambda L:f"n{len(L)} avg Rs{sum(L)/len(L):+.0f} total Rs{sum(L)/1000:+.0f}k"
print("\n== same day: 1st trade",f(first),"| later trades",f(second),"| after a loss",f(after_loss),"| after a win",f(after_win))
# streaks
st=mx=0;streaks=collections.Counter()
for r in R:
    if r['v']<0: st+=1
    else:
        if st: streaks[st]+=1
        st=0
print("losing streaks length:count",dict(sorted(streaks.items())))
# daily loss
Dd=collections.defaultdict(float)
for r in R: Dd[r['date']]+=r['v']
w=sorted(Dd.items(),key=lambda x:x[1])[:8];print("worst days",[(d,round(v)) for d,v in w])
# small moves: |pts| < 30 hold > 2h -> decay victims
dv=[r for r in R if abs(r['p'])<30 and r['h']>2];print(f"\n== 'decay victims' (NIFTY moved <30 pts, held >2h): n{len(dv)} total Rs{sum(r['v'] for r in dv)/1000:+.0f}k")
big=[r for r in R if r['p']>100];print(f"   big winners (NIFTY >+100 pts): n{len(big)} total Rs{sum(r['v'] for r in big)/1000:+.0f}k")
