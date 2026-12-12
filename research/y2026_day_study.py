# 2026 deep study (1-min path, 5-min decisions). Part A: how each month's days behave.
import gzip,csv,collections
M1=collections.defaultdict(list)
for D,m,o,h,l,c in list(csv.reader(gzip.open('/tmp/n1m.csv.gz','rt')))[1:]:
    if D>='2025-12-01' and 555<=int(m)<=929: M1[D].append((int(m),float(o),float(h),float(l),float(c)))
DL=sorted(D for D in M1 if len(M1[D])>=300)
mon=collections.defaultdict(lambda:collections.defaultdict(list))
for i,D in enumerate(DL):
    if D<'2026-01-01': continue
    b=M1[D];p=M1[DL[i-1]];K=b[0][1]/25000
    H=max(x[2] for x in b);L=min(x[3] for x in b);O=b[0][1];C=b[-1][4]
    pdh=max(x[2] for x in p);pdl=min(x[3] for x in p);pc=p[-1][4]
    rng=(H-L)/K; pos=(C-L)/(H-L)
    hm=[x[0] for x in b if x[2]==H][0]; lm=[x[0] for x in b if x[3]==L][0]
    f5=[x for x in b if x[0]<560];f5h=max(x[2] for x in f5);f5l=min(x[3] for x in f5)
    h1=[x for x in b if x[0]<615];h1h=max(x[2] for x in h1);h1l=min(x[3] for x in h1)
    m=mon[D[:7]]
    m['range'].append(rng); m['oc'].append((C-O)/K); m['gap'].append((O-pc)/K)
    m['trend'].append(1 if (pos>0.8 or pos<0.2) else 0)
    m['hi_first_hr'].append(1 if hm<615 else 0); m['lo_first_hr'].append(1 if lm<615 else 0)
    m['hi_after2'].append(1 if hm>=840 else 0); m['lo_after2'].append(1 if lm>=840 else 0)
    m['f5_both'].append(1 if (H>f5h and L<f5l) else 0)
    m['h1_both'].append(1 if (max(x[2] for x in b if x[0]>=615)>h1h and min(x[3] for x in b if x[0]>=615)<h1l) else 0)
    m['pdh_touch'].append(1 if H>=pdh else 0); m['pdl_touch'].append(1 if L<=pdl else 0)
    m['inside_pd'].append(1 if (H<pdh and L>pdl) else 0)
print("month  days avgRange  O->C(avg) trendDay% | day-HIGH in 1st hr / after 2pm | day-LOW 1st hr / after 2pm | broke both sides of 1st 5m | of 1st hr | touched PDH | PDL | inside PD")
for mo,m in sorted(mon.items()):
    n=len(m['range']);a=lambda k:sum(m[k])/n
    print(f"{mo} {n:3}  {a('range'):6.0f}  {a('oc'):+7.0f}   {100*a('trend'):5.0f}%   |   {100*a('hi_first_hr'):3.0f}% / {100*a('hi_after2'):3.0f}%    |   {100*a('lo_first_hr'):3.0f}% / {100*a('lo_after2'):3.0f}%   |   {100*a('f5_both'):4.0f}%   |  {100*a('h1_both'):3.0f}%  |  {100*a('pdh_touch'):3.0f}%  | {100*a('pdl_touch'):3.0f}% | {100*a('inside_pd'):3.0f}%")
