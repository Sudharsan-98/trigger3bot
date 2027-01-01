import random;R=random.Random(1)
import types,io,contextlib,datetime as dt,requests as rq,json,sys
import os
SRC=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','dhan','main.py'),encoding='utf-8').read()
IST=dt.timezone(dt.timedelta(hours=5.5))
class Resp:
    def __init__(s,c,d=None,t=''): s.status_code=c;s.ok=c<400;s._d=d;s.content=b'x' if d is not None else b'';s.text=t
    def json(s):
        if s._d is None: raise ValueError
        return s._d
CSV="SEM_EXM_EXCH_ID,SEM_INSTRUMENT_NAME,SEM_TRADING_SYMBOL,SEM_EXPIRY_DATE,SEM_STRIKE_PRICE,SEM_OPTION_TYPE,SEM_SMST_SECURITY_ID,SEM_LOT_UNITS\nNSE,OPTIDX,NIFTY-Jan2027-24950-CE,2027-01-05 14:30:00,24950.00000,CE,111,65.0\n"
class World:
    """price(t minutes) -> option price; sig(t) -> state.json tr"""
    def __init__(s,price,sig,cash=30000,mode='LIVE',t0=565,**f):
        s.T=dt.datetime(2027,1,1,0,0,tzinfo=IST)+dt.timedelta(minutes=t0);s.price=price;s.sig=sig;s.cash=cash;s.mode=mode;s.f=f;s.sup=[];s.pl=[];s.pos=0;s.minpos=0;s.tg=[];s.buys=0;s.pnl=0;s.n=100;s.cnt={};s.tags=set()
    def t(s): return s.T.hour*60+s.T.minute+s.T.second/60
    def hit(s,k):
        s.cnt[k]=s.cnt.get(k,0)+1;v=s.f.get(k);return v(s.cnt[k],s.t()) if v else False
    def step(s,sec):
        for _ in range(max(1,int(sec))): s.T+=dt.timedelta(seconds=1);s.match()
    def chg(s,q,px): s.pos+=q;s.pnl-=q*px;s.minpos=min(s.minpos,s.pos)
    def match(s):
        p=s.price(s.t())
        if s.f.get('hand') and s.t()>=s.f['hand'] and s.pos>0 and not s.cnt.get('h'): s.cnt['h']=1;s.chg(-s.pos,p)
        for o in s.sup:
            if o['orderStatus']=='PENDING' and p<=o['price'] and not s.f.get('nofill'): o['orderStatus']='TRADED';o['averageTradedPrice']=p;s.buys+=1;s.chg(o['q'],p);o['legDetails']=[dict(legName='TARGET_LEG',orderStatus='PENDING',price=o['tp']),dict(legName='STOP_LOSS_LEG',orderStatus='PENDING',price=o['sl'])]
            elif o['orderStatus']=='TRADED':
                L={g['legName']:g for g in o['legDetails']}
                for nme,ok in(('TARGET_LEG',lambda g:p>=g['price']),('STOP_LOSS_LEG',lambda g:p<=g['price'])):
                    g=L[nme]
                    if g['orderStatus']=='PENDING' and ok(g):
                        g['orderStatus']='TRADED';s.chg(-o['q'],p);o['orderStatus']='CLOSED'
                        for z in o['legDetails']:
                            if z is not g and z['orderStatus']=='PENDING': z['orderStatus']='CANCELLED'
                        break
        for o in s.pl:
            if o['orderStatus']=='PENDING' and p>=o['price'] and not s.hit('sellstuck'): o['orderStatus']='TRADED';o['averageTradedPrice']=p;s.chg(-o['quantity'],p)
    def get(s,u,**k):
        if 'scrip' in u: return Resp(200,None,CSV)
        if s.hit('github'): raise rq.ConnectionError()
        if 'info/refs' in u: return Resp(200,None,'003f'+format(abs(hash(json.dumps(s.sig(s.t()),sort_keys=True))),'040x')[-40:]+' refs/heads/dash-new')
        return Resp(200,dict(day='2027-01-01',tr=json.loads(json.dumps(s.sig(s.t())))))
    def post(s,u,json=None,**k): s.tg.append((s.T.strftime('%H:%M:%S'),json['text']));return Resp(200,{})
    def request(s,m,u,json=None,**k):
        p=u.split('/v2')[1];s.step(0.2)
        if m!='GET' and s.mode!='LIVE': raise SystemExit('order in TEST mode!')
        if m=='GET' and s.hit('getfail'): raise rq.ConnectionError()
        if p=='/fundlimit': return Resp(200,dict(availabelBalance=s.cash))
        if p=='/positions': return Resp(200,[dict(securityId='111',netQty=s.pos)] if s.buys and not s.hit('nopos') else [])
        if p=='/super/orders' and m=='GET' and not s.sup: return Resp(400,dict(errorCode='DH-907',errorMessage='no data'))
        if p=='/super/orders' and m=='GET': return Resp(200,[dict(o) for o in s.sup])
        if p=='/super/orders':
            if s.hit('reject'): return Resp(400,dict(errorCode='DH-906',errorMessage='Margin'))
            s.n+=1;o=dict(orderId=str(s.n),correlationId=json['correlationId'],orderStatus='PENDING',price=json['price'],q=json['quantity'],tp=json['targetPrice'],sl=json['stopLossPrice'],legDetails=[]);assert o['correlationId'] not in s.tags;s.tags.add(o['correlationId']);assert json['stopLossPrice']<json['price']<json['targetPrice'];s.sup.append(o)
            if s.hit('postlost'): raise rq.ConnectionError()
            if s.hit('post500'): return Resp(500,dict(errorCode='DH-908',errorMessage='x'))
            return Resp(200,dict(orderId=o['orderId']))
        if p.startswith('/super/orders/'):
            a=p.split('/');o=[z for z in s.sup if z['orderId']==a[3]][0]
            if m=='PUT':
                if s.hit('putfail'): return Resp(400,dict(errorCode='DH-905',errorMessage='bad'))
                g=[z for z in o['legDetails'] if z['legName']==json['legName']][0]
                if g['orderStatus']!='PENDING': return Resp(400,dict(errorCode='DH-906',errorMessage='no leg'))
                g['price']=json[dict(STOP_LOSS_LEG='stopLossPrice',TARGET_LEG='targetPrice')[json['legName']]];return Resp(200,{})
            if s.hit('delfail'): return Resp(400,dict(errorCode='DH-906',errorMessage='no'))
            if a[4]=='ENTRY_LEG':
                if o['orderStatus']=='PENDING': o['orderStatus']='CANCELLED';return Resp(202)
                return Resp(400,dict(errorCode='DH-906',errorMessage='done'))
            g=[z for z in o['legDetails'] if z['legName']==a[4]]
            if g and g[0]['orderStatus']=='PENDING': g[0]['orderStatus']='CANCELLED';return Resp(202)
            return Resp(400,dict(errorCode='DH-906',errorMessage='no leg'))
        if p=='/orders':
            s.n+=1;o=dict(orderId=str(s.n),correlationId=json['correlationId'],orderStatus='PENDING',price=json['price'],quantity=json['quantity']);assert json['transactionType']=='SELL';s.pl.append(o)
            if s.hit('selllost'): raise rq.ConnectionError()
            return Resp(200,dict(orderId=o['orderId']))
        k=p.split('/')[-1];o=[z for z in s.pl if k in(z['orderId'],z['correlationId'])]
        if not o: return Resp(404,dict(errorCode='DH-907',errorMessage='none'))
        if m=='DELETE':
            if o[0]['orderStatus']=='PENDING': o[0]['orderStatus']='CANCELLED'
            return Resp(202)
        return Resp(200,[dict(o[0])] if 'external' in p else dict(o[0]))
    def run(s,kill=None):
        m=types.ModuleType('a');m.__dict__['__name__']='a';exec(compile(SRC.replace('{{CLIENT_ID}}','1').replace('{{ACCESS_TOKEN}}','t').replace('{{TELEGRAM_TOKEN}}','t').replace('{{TELEGRAM_CHAT_ID}}','1').replace('MODE = "TEST"',f'MODE = "{s.mode}"'),'main','exec'),m.__dict__)
        m.now=lambda:s.T
        def sl(x):
            s.step(x)
            if kill and s.t()>=kill: raise KeyboardInterrupt
        m.time=types.SimpleNamespace(sleep=sl,time=lambda:s.T.timestamp());m.requests=types.SimpleNamespace(get=s.get,post=s.post,request=s.request,RequestException=rq.RequestException)
        b=io.StringIO()
        with contextlib.redirect_stdout(b):
            try: m.main()
            except KeyboardInterrupt: pass
        return b.getvalue()
def T(px=336,sl=261,tg=453,t_in=600,key='cl',**k): return dict(o=dict(k=24950,exp='2027-01-05',px=px),st='sent',key=key,side=1,closed=False,t_in=t_in,sl_px=sl,**({'tg_px':tg} if tg else {}),**k)
def sig(*ev):
    """ev: (minute, changes)"""
    def f(t):
        if t<ev[0][0]: return {}
        d=T(**ev[0][1])
        for a,c in ev[1:]:
            if t>=a: d.update(c)
        return {'cl':d}
    return f
up=lambda t:336+max(0,t-600)*1.0; flat=lambda t:336.0
C=dict(closed=True,out=400)
S={
'target hit at Dhan, bot later':World(up,sig((600.3,{}),(719,C))),
'bot sells':World(lambda t:336+max(0,t-600)*.5,sig((600.3,{}),(700,dict(C,out=386)))),
'SL moves then SL hit':World(lambda t:336+(t-600)*1 if t<680 else 416-(t-680)*3,sig((600.3,dict(tg=None)),(640,dict(sl_now=336.)),(660,dict(sl_now=370.)),(698,dict(C,out=365)))),
'price jumped 5%: 2nd try':World(lambda t:336*1.05,sig((600.3,{}),(700,dict(C,out=352)))),
'price jumped 15%: not bought':World(lambda t:336*1.15,sig((600.3,{}),(700,C))),
'no money':World(flat,sig((600.3,{}),(700,C)),cash=15000),
'refused by Dhan':World(flat,sig((600.3,{}),(700,C)),reject=lambda n,t:True),
'answer lost on buy':World(flat,sig((600.3,{}),(700,dict(C,out=336))),postlost=lambda n,t:True),
'500 on buy':World(flat,sig((600.3,{}),(700,dict(C,out=336))),post500=lambda n,t:True),
'answer lost on sell':World(flat,sig((600.3,{}),(700,dict(C,out=336))),selllost=lambda n,t:True),
'legs not cancelled for 1 min':World(flat,sig((600.3,{}),(700,dict(C,out=336))),delfail=lambda n,t:t<701),
'sell order stuck twice':World(flat,sig((600.3,{}),(700,dict(C,out=336))),sellstuck=lambda n,t:n<40),
'GitHub dead from 11:00':World(flat,sig((600.3,{}),(700,dict(C,out=336))),github=lambda n,t:t>660),
'Dhan GET fails 30%':World(up,sig((600.3,{}),(640,dict(sl_now=340.)),(690,dict(C,out=420))),getfail=lambda n,t:R.random()<.3),
'SL change refused':World(flat,sig((600.3,{}),(640,dict(sl_now=300.)),(690,dict(C,out=336))),putfail=lambda n,t:True),
'he sells by hand, price falls later':World(lambda t:336 if t<660 else max(20,336-(t-660)*3),sig((600.3,{}),(719,dict(C,out=170))),hand=640),
'he sells by hand, then target level':World(lambda t:336 if t<660 else 336+(t-660)*3,sig((600.3,{}),(719,C)),hand=640),
'positions list empty for 10 min':World(up,sig((600.3,{}),(690,dict(C,out=420))),nopos=lambda n,t:620<t<630),
'option under bot SL, bot holds':World(lambda t:336 if t<620 else (255 if t<640 else 255+(t-640)*2),sig((600.3,{}),(700,dict(C,out=375)))),
'bot dead, price crash':World(lambda t:336 if t<660 else max(20,336-(t-660)*3),sig((600.3,{}),(719,C)),github=lambda n,t:t>640),
'HOLD: target taken away, sold later by the bot':World(up,sig((600.3,{}),(640,dict(tg_px=None,sl_now=250.)),(800,dict(C,out=535)))),
'HOLD: new higher target hits at Dhan':World(up,sig((600.3,{}),(640,dict(tg_px=520.,sl_now=290.)),(800,dict(C,out=535)))),
'HOLD: SL lower than before, then hit, bot dead':World(lambda t:336 if t<660 else max(20,336-(t-660)*3),sig((600.3,{}),(620,dict(sl_now=300.)),(640,dict(tg_px=None,sl_now=230.)),(719,C)),github=lambda n,t:t>650),
'HOLD in the same minute as BUY':World(up,sig((600.3,dict(tg=None,sl_now=218.)),(800,dict(C,out=535)))),
'HOLD while target change fails 2 min':World(up,sig((600.3,{}),(640,dict(tg_px=None)),(800,dict(C,out=535))),putfail=lambda n,t:t<642),
'TEST mode':World(flat,sig((600.3,{}),(640,dict(sl_now=300.)),(690,dict(C,out=336))),mode='TEST'),
'late signal (bot seen 10 min later)':World(flat,sig((610,{}),(690,dict(C,out=336)))),
}
if __name__=='__main__':
    bad=0
    for k,w in S.items():
        o=w.run();ok=w.pos==0 and w.minpos>=0 and w.buys<=1 and not any(z['orderStatus']=='PENDING' for z in w.sup+w.pl);bad+=not ok
        print('OK ' if ok else 'BAD',f'{k:38}','buys',w.buys,'pnl',round(w.pnl),'end',w.T.strftime('%H:%M'),[a+' '+x for a,x in w.tg])
        if k=='TEST mode': print(o)
    # killed and started again while the trade is open, and during the buy
    for kl in(600.6,601,650,700.1):
        w=World(flat,sig((600.3,{}),(700,dict(C,out=336))));w.run(kill=kl);w.T+=dt.timedelta(seconds=40);w.run();ok=w.pos==0 and w.minpos>=0 and w.buys==1;bad+=not ok;print('OK ' if ok else 'BAD','restart at',kl,w.buys,w.pos,[x for _,x in w.tg])
    print('bad',bad)
