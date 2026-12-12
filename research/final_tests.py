exec(open('research/final_system.py').read())
import collections,csv
print("signals:",len(SIG),collections.Counter(s['setup'] for s in SIG))
base,sk=portfolio();print("skipped by max-2-open rule:",sk)
Y,M=report("BASE (cost5, max2)",base)
nocap,_=portfolio(cap=99);report("no max-2 rule",nocap)
report("cost 10 pts",portfolio(cost=10)[0])
report("cost 15 pts",portfolio(cost=15)[0])
report("entry 1 min late",portfolio(delay=1)[0])
report("entry 2 min late",portfolio(delay=2)[0])
report("1 min late + cost 10",portfolio(delay=1,cost=10)[0])
report("train 2022-24",[r for r in base if r['date']<'2025'])
report("test 2025-26",[r for r in base if r['date']>='2025'])
print("\nper setup (base):")
for s in sorted({r['setup'] for r in base}): report("  "+s,[r for r in base if r['setup']==s])
# streaks / worst
st=mx=0
for r in base:
    st=st+1 if r['net']<0 else 0;mx=max(mx,st)
Dd=collections.defaultdict(float)
for r in base: Dd[r['date']]+=r['rs']
print(f"\nmax losing streak {mx} trades | worst day Rs{min(Dd.values()):,.0f} | best day Rs{max(Dd.values()):,.0f} | worst month Rs{min(M.values()):,.0f}")
print("2026 monthly:",' '.join(f"{m[5:]}:{v/1000:+.1f}k" for m,v in sorted(M.items()) if m>='2026'))
print("trades/week:",round(len(base)/(len(Dd and DL[15:])/5),1))
w=csv.DictWriter(open('/home/claude/final_trades.csv','w',newline=''),fieldnames=list(base[0].keys()));w.writeheader();w.writerows(base)
