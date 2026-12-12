# Re-simulate every PDH-bot trade exit on 1-MIN data (same rules: SL, BE at 1R, lock +1R at 2R, target 3R, 60-min time stop, 15:12).
import json,gzip,csv,collections,sys
sys.path.insert(0,'/home/claude/trigger3bot'); import pdh_engine as E
a3=json.load(open('/home/claude/bt/a3.json'))
days={k:[dict(o=o,h=h,l=l,c=c,m=m) for o,h,l,c,m in v] for k,v in a3.items() if len(v)>=100}
DL=sorted(days)
M1=collections.defaultdict(list)
for D,m,o,h,l,c in list(csv.reader(gzip.open('/tmp/n1m.csv.gz','rt')))[1:]:
    M1[D].append((int(m),float(o),float(h),float(l),float(c)))
def exit1m(t):
    b=[x for x in M1[t['D']] if x[0]>=t['em']]
    if not b: return None
    s,e,R=t['side'],t['e'],t['R'];csl=t['sl'];t2=t['t2'];mx=0
    if t['nm']=='gapPE':
        for m,o,h,l,c in b:
            if (s<0 and h>=csl): return (csl-e)*s
            if (s<0 and l<=t2): return (t2-e)*s
            if m>=912: return (c-e)*s
        return (b[-1][4]-e)*s
    for n,(m,o,h,l,c) in enumerate(b):
        if (s>0 and l<=csl) or (s<0 and h>=csl): return (csl-e)*s
        mx=max(mx,h-e if s>0 else e-l)
        if mx>=R: csl=max(csl,e) if s>0 else min(csl,e)
        if mx>=2*R: lv=e+s*R; csl=max(csl,lv) if s>0 else min(csl,lv)
        if (s>0 and h>=t2) or (s<0 and l<=t2): return 3*R
        if n>=60 and mx<0.5*R: return (c-e)*s
        if m>=912: return (c-e)*s
    return (b[-1][4]-e)*s
rows=[]
for mo in sorted({D[:7] for D in DL}):
    if mo<'2023-10': continue
    for t in E.run_month(days,DL,mo)[0]:
        if t.get('open') or t['D'] not in M1: continue
        v1=exit1m(t)
        if v1 is None: continue
        rows.append((t['D'],(t['pts']/2-E.COST_PTS*t['k'])/t['k']*t.get('lots',1),(v1-E.COST_PTS*t['k'])/t['k']*t.get('lots',1)))
Y=collections.defaultdict(lambda:[0,0])
for D,a,b in rows: Y[D[:4]][0]+=a;Y[D[:4]][1]+=b
print("PDH bot trades",len(rows))
for y,(a,b) in sorted(Y.items()): print(f"  {y}: engine(3m) {a:+7.0f} | 1-min replay {b:+7.0f}")
print(f"  TOTAL engine {sum(a for _,a,_ in rows):+.0f} | 1-min {sum(b for *_,b in rows):+.0f} | trades with different result {sum(1 for _,a,b in rows if abs(a-b)>1)}")
