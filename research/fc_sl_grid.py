import gzip,csv,collections,sys
sys.path.insert(0,'.'); import fc_engine as F
d=collections.defaultdict(list)
for D,m,o,h,l,c in list(csv.reader(gzip.open('/tmp/n1m.csv.gz','rt')))[1:]:
    if D>='2023-01-01' and 555<=int(m)<=929: d[D].append(dict(o=float(o),h=float(h),l=float(l),c=float(c),m=int(m),step=1))
DL=[D for D in sorted(d) if len(d[D])>=300]
res=[]
for buf in (5,10,15,20,30,40):
    for rr in (1,1.5,2,3):
        F.BUF=buf;F.RR=rr;F.MAX_R=buf+15+20
        Y=collections.defaultdict(float);n=0;w=0
        for D in DL:
            r=F.fc_day(d[D],step=1)
            if r and r['state']=='closed':
                v=r['pts']/r['K']-5;Y[D[:4]]+=v;n+=1;w+=v>0
        a=Y['2023']+Y['2024']+Y['2025']
        res.append((buf,rr,n,w/n,a,Y['2026'],sum(v>0 for v in Y.values())))
F.BUF=5;F.RR=3;F.MAX_R=60
print("SL beyond level | target | trades | win% | 2023-25 | 2026 | +years/4")
for buf,rr,n,wr,a,b,py in res:
    print(f"  {buf:3} pts       |  {rr}R   | {n:4} | {wr:4.0%} | {a:+6.0f} | {b:+5.0f} | {py}/4")
