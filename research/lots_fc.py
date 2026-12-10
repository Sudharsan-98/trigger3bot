exec(open('bot_plus_fc.py').read().split('print("from"')[0])
import statistics as st
FC=fc_trades()
# risk in 25k index pts
def risks():
    R=[]
    for D in DL:
        pass
botR=[]
for m in sorted({t['D'][:7] for t in BOT}):
    pass
print("FC trades",len(FC))
# streaks and per-lot stats
v=[a['v'] for a in FC]; print("FC avg",round(st.mean(v),1),"win%",round(100*sum(x>0 for x in v)/len(v)),"avg loss",round(st.mean([x for x in v if x<0]),1),"avg win",round(st.mean([x for x in v if x>0]),1))
b=[t['v']/max(1,1) for t in BOT]; print("BOT avg/trade",round(st.mean(b),1),"avg loss",round(st.mean([x for x in b if x<0]),1),"avg win",round(st.mean([x for x in b if x>0]),1))
s=0;w=0
for x in v:
    s=s+1 if x<0 else 0; w=max(w,s)
print("FC max losing streak",w)
for L in (1,2,3,4):
    F=[dict(a,v=a['v']*L) for a in FC]
    summ(BOT+F,f"Bot + FC x{L} lots")
