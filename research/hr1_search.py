# First-hour (9:15-10:15) range: break/retest/stop-hunt entries, many SL/TG/filters. 1-min path, decisions at 5m/15m close,
# entry = open of the next 1-min bar after the signal candle closes (market). Same-bar SL&TG -> SL. Cost 5 (25k pts).
import gzip,csv,collections,itertools,pickle
M1=collections.defaultdict(list)
for D,m,o,h,l,c in list(csv.reader(gzip.open('/tmp/n1m.csv.gz','rt')))[1:]:
    if 555<=int(m)<=929: M1[D].append((int(m),float(o),float(h),float(l),float(c)))
DL=sorted(D for D in M1 if len(M1[D])>=300)
dayH={D:max(x[2] for x in M1[D]) for D in DL};dayL={D:min(x[3] for x in M1[D]) for D in DL};dayC={D:M1[D][-1][4] for D in DL}
def agg(b,step):
    g=collections.OrderedDict()
    for m,o,h,l,c in b:
        k=555+(m-555)//step*step
        if k in g: x=g[k];x[2]=max(x[2],h);x[3]=min(x[3],l);x[4]=c
        else: g[k]=[k,o,h,l,c]
    return [x for x in g.values()]
def events(i):
    D=DL[i];b=M1[D];K=b[0][1]/25000
    hr=[x for x in b if x[0]<615];H=max(x[2] for x in hr);L=min(x[3] for x in hr);O=b[0][1];C1=hr[-1][4]
    avg=sum(dayH[DL[k]]-dayL[DL[k]] for k in range(i-20,i))/20
    pc=dayC[DL[i-1]]
    info=dict(D=D,K=K,H=H,L=L,rr=(H-L)/avg,gap=(O-pc)/K,hrcol=1 if C1>O else -1,hrpos=(C1-L)/max(1e-9,H-L))
    ev=[]
    for step,tag in ((5,'5m'),(15,'15m')):
        f=[x for x in agg(b,step) if x[0]>=615]
        # T1 first close beyond
        for x in f:
            if x[0]+step>840: break
            s=1 if x[4]>H else -1 if x[4]<L else 0
            if s:
                body=abs(x[4]-x[1])/max(1e-9,x[2]-x[3])
                ev.append(dict(t='BRK'+tag,s=s,em=x[0]+step,cdl=(x[3] if s>0 else x[2]),body=body,colok=(x[4]-x[1])*s>0)); break
    f5=[x for x in agg(b,5) if x[0]>=615]
    # T3 break then retest + 5m confirmation close back beyond level (within 60 min of break)
    for j,x in enumerate(f5):
        if x[0]+5>840: break
        s=1 if x[4]>H else -1 if x[4]<L else 0
        if not s: continue
        lv=H if s>0 else L;touched=False
        for y in f5[j+1:j+13]:
            if y[0]+5>870: break
            if (y[4]-lv)*s< -0.25*(H-L): break             # fell deep back inside -> give up
            if (s>0 and y[3]<=lv+5*K) or (s<0 and y[2]>=lv-5*K): touched=True
            if touched and (y[4]-lv)*s>0 and (y[4]-y[1])*s>0:
                ev.append(dict(t='RETEST',s=s,em=y[0]+5,cdl=(y[3] if s>0 else y[2]),body=0,colok=True)); break
        break
    # T4 stop hunt: first break one side (5m close beyond), then a 5m close back beyond the OPPOSITE side? too rare -> use: close back inside range past mid
    for j,x in enumerate(f5):
        if x[0]+5>840: break
        s=1 if x[4]>H else -1 if x[4]<L else 0
        if not s: continue
        for y in f5[j+1:j+13]:
            if y[0]+5>870: break
            mid=(H+L)/2
            if (y[4]-(L if s>0 else H))*s<0 or False: pass
            if (s>0 and y[4]<H and y[4]<y[1] and y[4]<H-0.3*(H-L)) or (s<0 and y[4]>L and y[4]>y[1] and y[4]>L+0.3*(H-L)):
                ext=max(z[2] for z in f5[j:f5.index(y)+1]) if s>0 else min(z[3] for z in f5[j:f5.index(y)+1])
                ev.append(dict(t='HUNTREV',s=-s,em=y[0]+5,cdl=ext,body=0,colok=True)); break
        break
    return info,ev
def sim(b,em,s,sl,tg,K,be):
    nx=[x for x in b if x[0]>=em]
    if not nx: return None
    ent=nx[0][1];R=(ent-sl)*s
    if R<8*K or R>120*K: return None
    tgp=ent+s*tg*R if tg else None;csl=sl
    for m,o,h,l,c in nx:
        if (s>0 and l<=csl) or (s<0 and h>=csl): return ((csl-ent)*s)/K-5,R/K
        if tgp and ((s>0 and h>=tgp) or (s<0 and l<=tgp)): return tg*R/K-5,R/K
        if be and ((s>0 and h>=ent+R) or (s<0 and l<=ent-R)): csl=max(csl,ent) if s>0 else min(csl,ent)
        if m>=912: return (c-ent)*s/K-5,R/K
    return (nx[-1][4]-ent)*s/K-5,R/K
ALL=[]
for i in range(21,len(DL)):
    info,ev=events(i);b=M1[DL[i]]
    for e in ev:
        H,L,K,s=info['H'],info['L'],info['K'],e['s']
        SLS={'mid':(H+L)/2,'other':(L-3*K if s>0 else H+3*K),'cdl':(e['cdl']-3*K if s>0 else e['cdl']+3*K)}
        if e['t']=='HUNTREV': SLS={'cdl':(e['cdl']+3*K if s<0 else e['cdl']-3*K)}
        for slm,sl in SLS.items():
            for tg in (1,1.5,2,3,None):
                for be in (False,True):
                    if tg==1 and be: continue
                    r=sim(b,e['em'],s,sl,tg,K,be)
                    if r: ALL.append(dict(info,**e,slm=slm,tg=tg,be=be,v=r[0],R=r[1]))
pickle.dump(ALL,open('/tmp/hr1_all.pkl','wb'))
print("rows",len(ALL))
