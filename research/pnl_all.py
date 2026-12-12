# Full P&L 2022-09..2026-12, 1 lot each (PDH A+ 2 lots), Rs = 25k-points x 0.65 x 65. PDH from engine on Dhan 3m (old) + Angel 3m (new) for warm-up.
import json,collections,pickle,sys
sys.path.insert(0,'/home/claude/trigger3bot'); import pdh_engine as E
a3=json.load(open('/home/claude/bt/a3.json'));d3=json.load(open('/home/claude/bt/d3.json'))
raw=dict(d3);raw.update(a3)
days={k:[dict(o=o,h=h,l=l,c=c,m=m) for o,h,l,c,m in v] for k,v in raw.items() if len(v)>=100}
DL=sorted(days)
RS=0.65*65
pdh=collections.defaultdict(float)
for mo in sorted({D[:7] for D in DL}):
    if mo<'2022-09': continue
    for t in E.run_month(days,DL,mo)[0]:
        if t.get('open'): continue
        pdh[t['D']]+=(t['pts']/2-E.COST_PTS*t['k'])/t['k']*t.get('lots',1)*RS
# check against bot_idx for overlap period
B=pickle.load(open('/tmp/bot_idx.pkl','rb'))['nifty'];bi=collections.defaultdict(float)
for t in B: bi[t['D']]+=t['rs']
print("PDH sanity 2023-10..: engine here Rs%+.0f vs bot_idx Rs%+.0f"%(sum(v for D,v in pdh.items() if D>='2023-10'),sum(bi.values())))
pickle.dump(dict(pdh),open('/tmp/pdh_2022.pkl','wb'))
