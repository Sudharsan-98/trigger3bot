exec(open('bot_plus_fc.py').read().split('print("from"')[0])
src=open('retest_family.py').read()
exec(src[src.index("def retest("):src.index("def report(")].replace("return -R/K-5","return (-R/K-5,t[j][4],t[st][4])").replace("return rr*R/K-5","return (rr*R/K-5,t[j][4],t[st][4])").replace("return (x[3]-ent)*s/K-5","return ((x[3]-ent)*s/K-5,x[4],t[st][4])").replace("return (t[-1][3]-ent)*s/K-5","return ((t[-1][3]-ent)*s/K-5,t[-1][4],t[st][4])"))
FC3=[dict(a,v=a['v']*3) for a in fc_trades()]
fcD={a['D'] for a in FC3}
def mk(name,fn,lots=1,skip_fc=False):
    T=[]
    for di in range(1,len(DL)):
        D=DL[di]
        if D[:7]<start: continue
        if skip_fc and D in fcD: continue
        t=five(days[D]);r=fn(di,D,t)
        if r: T.append(dict(D=D,v=r[0]*lots,xm=r[1],em=r[2],nm=name))
    return T
OR=lambda di,D,t:(lambda x:retest(t,t[0][0]/25000,max(z[1] for z in x),min(z[2] for z in x),570,630,wait=60))([z for z in t if z[4]<570])
PD=lambda di,D,t:(lambda p:retest(t,t[0][0]/25000,max(b['h'] for b in p),min(b['l'] for b in p),570,780,wait=60))(days[DL[di-1]])
summ(BOT+FC3,"Bot + FC3 (current)")
for nm,fn in (("OR15 retest",OR),("PDH/PDL retest",PD)):
    for lots in (1,2,3):
        for sk in (False,True):
            T=mk(nm,fn,lots,sk)
            summ(T,f"{nm} x{lots}{' (no FC days)' if sk else ''} only")
            summ(BOT+FC3+T,f"  Bot+FC3+{nm} x{lots}{' noFC' if sk else ''}")
