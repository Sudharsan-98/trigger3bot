# Can we see "dead" (non-moving) trades BEFORE entry? Features known at entry time, realistic option P&L (model A), after rule 1 (no PE in up-trend).
import csv,gzip,collections
M1=collections.defaultdict(dict)
for D,m,o,h,l,c in list(csv.reader(gzip.open('/tmp/n1m.csv.gz','rt')))[1:]:
    M1[D][int(m)]=(float(o),float(h),float(l),float(c))
DL=sorted(D for D in M1 if len(M1[D])>=300)
dly={D:(max(v[1] for v in M1[D].values()),min(v[2] for v in M1[D].values()),M1[D][max(M1[D])][3]) for D in DL}
PREV={DL[i]:DL[i-1] for i in range(1,len(DL))}
R=[r for r in csv.DictReader(open('/home/claude/NIFTY_7setups_option_trades.csv')) if not(r['side']=='PE' and r['trend20']=='up')]
hm=lambda s:int(s[:2])*60+int(s[3:])
for r in R:
    D=r['date'];t=hm(r['entry_time']);atr=float(r['atr14']);b=[M1[D][m] for m in range(555,t) if m in M1[D]]
    ent=M1[D][t][0] if t in M1[D] else b[-1][3]
    r['v']=float(r['option_pnl_A'])
    r['f_dayrng']=(max(x[1] for x in b)-min(x[2] for x in b))/atr if b else 0
    l60=b[-60:];r['f_rng60']=(max(x[1] for x in l60)-min(x[2] for x in l60))/atr if l60 else 0
    ph,pl,pc=dly[PREV[D]];r['f_prevrng']=(ph-pl)/atr
    r['f_open']=abs(ent-b[0][0])/atr if b else 0
    r['f_inside']=pl<ent<ph
    r['f_atr']=atr/ (ent/25000)
def buckets(name,key,cuts):
    print(f"\n== {name}")
    for i in range(len(cuts)+1):
        lo=cuts[i-1] if i else -1e9;hi=cuts[i] if i<len(cuts) else 1e9
        X=[r for r in R if lo<=key(r)<hi]
        if not X: continue
        tr=sum(r['v'] for r in X if r['date']<'2025');te=sum(r['v'] for r in X if r['date']>='2025')
        print(f"  {lo:>6.2f}..{hi:<6.2f} n{len(X):4} win{sum(r['v']>0 for r in X)/len(X):4.0%} avg Rs{sum(r['v'] for r in X)/len(X):+6.0f} | 22-24 Rs{tr/1000:+.0f}k 25-26 Rs{te/1000:+.0f}k")
print("base n",len(R),"total",round(sum(r['v'] for r in R)))
buckets("day range so far / ATR",lambda r:r['f_dayrng'],[0.3,0.4,0.5,0.6,0.8,1.0])
buckets("last 60 min range / ATR",lambda r:r['f_rng60'],[0.15,0.2,0.25,0.3,0.4])
buckets("previous day range / ATR",lambda r:r['f_prevrng'],[0.6,0.8,1.0,1.2])
buckets("distance from today's open / ATR",lambda r:r['f_open'],[0.1,0.2,0.3,0.5])
buckets("ATR (25k-scaled pts)",lambda r:r['f_atr'],[180,220,260,300])
buckets("entry inside yesterday's range (1=yes)",lambda r:1 if r['f_inside'] else 0,[0.5])
import pickle;pickle.dump(R,open('/tmp/flat_feat.pkl','wb'))
