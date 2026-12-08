// PDH/PDL backtest engine (JS, same rules as pdh_engine.py) + 2 tested additions (NOT yet in the bot)
// Usage: fV = new Function('days','DL','agg','return '+<this function source>)(days, DL, agg)
// Final settings: {oneSL:false,partial:false,be:1,maxtr:2,n:20,noBD:true,minR:35k,near:30k,nearRej:50k,buf:15k,maxR:100k,
//   capR:80k,fcNear:30k,last:870,ts:1,vf:1,fo:40k,chop:4,room:1,mom2:1,bncL:1,nearL:15k,sx:1}
// Additions: range-high rejection  -> {sr:1, srZ:1, srMin:1, srRej:1}  with window.__ZMAP[D] = consolidation range (see notes.md)
//            multi-day-high false break -> {mhFB:1}  (mhN default 5)
module.exports = function(from,to,Q0){const Q={near:30,nearRej:50,W:20,strong:0.5,buf:15,maxR:100,capR:80,last:870,maxtr:3,bigM:2.5,minBody:0.3,rise:2,fcM:2.5,fcNear:30,tol:10,partial:true,oneSL:true,retest:true,...(Q0||{})};const out=[];
 for(let i=21;i<DL.length;i++){const D=DL[i];if(D<from||D>to)continue;
  const p=days[DL[i-1]];const H=Math.max(...p.map(r=>r.h)),L=Math.min(...p.map(r=>r.l));const b3=days[D];const pc=p[p.length-1].c;
  const cl=DL.slice(i-(Q.n||20),i).map(d=>days[d][days[d].length-1].c);const up=pc>cl.reduce((a,x)=>a+x,0)/cl.length;
  const b15=agg(b3,15);const LV=[];if(Q.srZ){for(const z of (window.__ZMAP[D]||[]))if(z.n>=(Q.srMin||3)&&Math.abs(z.mid-H)>15&&Math.abs(z.mid-L)>15)LV.push(z.mid)}else if(Q.sr){for(let q=2;q<=(Q.srN||5);q++){const dd=days[DL[i-q]];if(!dd)continue;for(const v of [Math.max(...dd.map(r=>r.h)),Math.min(...dd.map(r=>r.l))])if(Math.abs(v-H)>(Q.srGap||15)&&Math.abs(v-L)>(Q.srGap||15))LV.push(v)}}let MH=-1e9,ML=1e9;if(Q.mhFB||Q.mlFB){for(let q=2;q<=(Q.mhN||5);q++){const dd=days[DL[i-q]];if(!dd)continue;MH=Math.max(MH,...dd.map(r=>r.h));ML=Math.min(ML,...dd.map(r=>r.l))}if(Math.abs(MH-H)<=15||MH<=H)MH=null;if(Math.abs(ML-L)<=15||ML>=L)ML=null}const rg_=d=>{const b=days[d];return (Math.max(...b.map(x=>x.h))-Math.min(...b.map(x=>x.l)))/b[0].o*100};const atr5=DL.slice(i-5,i).map(rg_).reduce((a,x)=>a+x,0)/5;const dop=b3[0].o;const pb=agg(p,15);let busy=0,cnt=0;const dead={};
  for(let j=0;j<b15.length;j++){const r=b15[j];const prev=j>0?b15[j-1].c:r.o;
   if(r.end>Q.last||cnt>=Q.maxtr)break;if(r.end<busy)continue;
   const hist=pb.concat(b15.slice(0,j));const avg=hist.slice(-20).reduce((a,z)=>a+Math.abs(z.c-z.o),0)/Math.min(20,hist.length);
   const big=z=>z&&Math.abs(z.c-z.o)>Q.bigM*avg;const sig=[];
   if(prev<=H&&r.c>H)sig.push(['brkUp',1,H,up?0:1]);
   if(Q.bdW&&!up&&prev>=L&&r.c<L)sig.push(['brkDn',-1,L,0]);if(Q.bncL&&!up&&r.h>=L-(Q.nearL||Q.near)&&r.c<L&&prev<L&&r.c<r.o)sig.push(['bncL',-1,L,0]);if(!Q.noBD&&prev>=L&&r.c<L)sig.push(['brkDn',-1,L,up?1:0]);
   if(r.h>=H-Q.nearRej&&r.c<H&&prev<H&&r.c<r.o&&(j<1||r.h>=Math.max(...b15.slice(Math.max(0,j-Q.rise),j).map(z=>z.h))))sig.push(['rejH',-1,H,0]);
   if(Q.rejL&&(up||!Q.gateM)&&r.l<=L+Q.nearRej&&r.c>L&&prev>L&&r.c>r.o&&(j<1||r.l<=Math.min(...b15.slice(Math.max(0,j-Q.rise),j).map(z=>z.l))))sig.push(['rejL',1,L,0]);
   if(Q.peGate&&up){for(let q=sig.length-1;q>=0;q--)if(sig[q][0]=='rejH')sig.splice(q,1)}
   if(up&&r.l<=H+Q.near&&r.c>H&&prev>H&&r.c>r.o)sig.push(['bncH',1,H,0]);
   {const f=b15[0];const pavg=pb.slice(-20).reduce((a,z)=>a+Math.abs(z.c-z.o),0)/Math.min(20,pb.length);
    if(Q.fcG&&(up||!Q.gateM)&&j>=2&&Math.abs(f.c-f.o)>Q.fcM*pavg&&f.c>f.o){const FH=f.h;const wd=Math.min(r.o,r.c)-r.l,bd=Math.abs(r.c-r.o);if(r.l<=FH+Q.fcNear&&r.c>FH&&prev>FH&&(r.c>r.o||wd>=bd))sig.unshift(['bncFC',1,FH,0]);}
    if(j>=2&&Math.abs(f.c-f.o)>Q.fcM*pavg&&f.c<f.o&&!(Q.peGate&&up)){const FL=f.l;const wu=r.h-Math.max(r.o,r.c),bd=Math.abs(r.c-r.o);if(r.h>=FL-Q.fcNear&&r.c<FL&&prev<FL&&(r.c<r.o||wu>=bd))if(!Q.fcRed||r.c<r.o)sig.unshift(['rejFC',-1,FL,0]);}}
   if(Q.sr&&!sig.length&&LV.length){const ab=LV.filter(v=>v>r.c),be=LV.filter(v=>v<r.c);const cu=LV.filter(v=>prev<=v&&r.c>v),cd=LV.filter(v=>prev>=v&&r.c<v);if(Q.srBrk&&cu.length)sig.push(['srBrk',1,Math.max(...cu),up?0:1]);else if(Q.srDn&&cd.length&&!up)sig.push(['srDn',-1,Math.min(...cd),0]);else if(Q.srRej&&ab.length){const R=Math.min(...ab);if(r.h>=R-Q.nearRej&&prev<R&&r.c<r.o&&(j<1||r.h>=Math.max(...b15.slice(Math.max(0,j-Q.rise),j).map(z=>z.h))))sig.push(['srRej',-1,R,0])}if(!sig.length&&Q.srBnc&&be.length){const S=Math.max(...be);if((up||!Q.srBncUp)&&r.l<=S+Q.near&&prev>S&&r.c>r.o)sig.push(['srBnc',1,S,0])}}if(!sig.length&&Q.mhFB&&MH&&j>=1&&b15.slice(0,j).some(z=>z.c>MH)&&r.c<MH&&r.c<r.o)sig.push(['mhFB',-1,MH,0]);if(!sig.length&&Q.mlFB&&ML&&j>=1&&b15.slice(0,j).some(z=>z.c<ML)&&r.c>ML&&r.c>r.o)sig.push(['mlFB',1,ML,0]);if(Q.rb&&!sig.length&&j>=Q.rbj){const pr=b15.slice(0,j);const hi=Math.max(...pr.map(z=>z.h)),lo=Math.min(...pr.map(z=>z.l));const cx=lv=>pr.filter(z=>z.h>=lv&&z.l<=lv).length;const ch=Math.max(cx(H),cx(L));if(ch>=Q.rb){if(r.c<lo&&r.c<r.o&&(!Q.rbT||!up))sig.push(['rb',-1,lo,0]);else if(r.c>hi&&r.c>r.o&&(!Q.rbT||up))sig.push(['rb',1,hi,0])}}if(!sig.length)continue;
   if(Math.abs(r.c-r.o)<Q.minBody*avg&&!sig[0][0].endsWith('FC'))continue;
   let [nm,side,X,needRT]=sig[0];if(Q.peUp&&side==-1){const c2=DL.slice(i-Q.peUp,i).map(d=>days[d][days[d].length-1].c);const u2=pc>c2.reduce((a,x)=>a+x,0)/c2.length;if(u2&&(!Q.peOnly||nm==Q.peOnly))continue}if(Q.vf&&up&&(nm=='bncH'||nm=='rejH')&&atr5<0.9&&!(Q.gapVf&&nm=='bncH'&&j<=(Q.gapJ||1)&&dop>H))continue;if(Q.mom1&&j>=1&&(b15[j-1].c-b15[j-1].o)*side<0&&nm.endsWith('FC'))continue;if(Q.mom2&&j>=2&&(b15[j-1].c-b15[j-1].o)*side<0&&(b15[j-2].c-b15[j-2].o)*side<0)continue;if(Q.fcChop&&nm.endsWith('FC')){let cx=0;for(let u=1;u<j;u++){const z=b15[u];if(z.h>=H&&z.l<=H||z.h>=L&&z.l<=L)cx++}if(cx>=Q.fcChop)continue}if(Q.chop&&!nm.endsWith('FC')&&nm!='rb'){let cx=0;for(let u=0;u<j;u++){const z=b15[u];if(z.h>=X&&z.l<=X)cx++}if(cx>=Q.chop)continue}if(!Q.retest&&needRT){if(side==1)continue;needRT=0}
   const lk=nm+'@'+Math.round(X);if(Q.oneSL&&dead[Math.round(X)])continue;
   const gapEx=Q.gapX&&nm=='bncH'&&j<=(Q.gapJ||1)&&dop>H;if(!nm.endsWith('FC')&&!(Q.rbBig&&nm=='rb')&&!gapEx&&(big(r)||big(b15[j-1])))continue;
   const w=b3.filter(q=>q.m>=r.end&&q.m<r.end+3*Q.W);let touched=!needRT;
   for(let k=0;k<w.length;k++){const q=w[k];const qi=b3.indexOf(q);const pq=b3[qi-1];const rg=q.h-q.l;if(rg<=0)continue;
    if(needRT){if((X-q.c)*side>15)break;if(side==1?q.l<=X+Q.tol:q.h>=X-Q.tol)touched=true}
    if(!touched)continue;
    const ok=side==1?(q.c>q.o&&q.c>pq.h&&(q.c-q.o)>=Q.strong*rg):(q.c<q.o&&q.c<pq.l&&(q.o-q.c)>=Q.strong*rg);if(!ok)continue;
    const z=b15.filter(z=>z.end<=q.m+3).pop();const e=q.c;let sl=side==1?z.l-Q.buf:z.h+Q.buf;let R=(e-sl)*side;
    if(R>Q.capR){const s5=b3.slice(Math.max(0,qi-4),qi+1);sl=side==1?Math.min(...s5.map(y=>y.l))-5:Math.max(...s5.map(y=>y.h))+5;R=(e-sl)*side}
    if(R<(Q.minR||5)||R>Q.maxR)break;if(Q.ecut&&q.m+3>Q.ecut)break;if(Q.fo&&(e-dop)*side<Q.fo)break;if(Q.vw){const bb=b3.slice(0,qi+1);const vw=bb.reduce((a,y)=>a+(y.h+y.l+y.c)/3,0)/bb.length;if((e-vw)*side<Q.vw*R)break}if(Q.hl){const bb=b3.slice(0,qi+1);const lo=Math.min(...bb.map(y=>y.l)),hi=Math.max(...bb.map(y=>y.h));const pos=(e-lo)/(hi-lo||1);if(side==-1?pos>Q.hl:pos<1-Q.hl)break}if(Q.room){const opp=side==-1?L:H;const dist=(e-opp)*side*-1;if(dist>0&&dist<Q.room*R)break}
    const t1=e+side*1.5*R,t2=e+side*3*R;let half=false,p1=0,csl=sl,pts=null,xt=null,mx=0;
    let nn=0,tsp=null,tsx=null;for(const y of b3){if(y.m<=q.m)continue;nn++;
     if(side==1?y.l<=csl+(Q.sx||0):y.h>=csl-(Q.sx||0)){pts=half?p1+(csl-e)*side:2*(csl-e)*side;xt=y.m;break}
     if(Q.partial&&!half&&(side==1?y.h>=t1:y.l<=t1)){half=true;p1=1.5*R;csl=e}mx=Math.max(mx,side==1?y.h-e:e-y.l);if(Q.be&&mx>=R)csl=side==1?Math.max(csl,e):Math.min(csl,e);if(Q.be&&mx>=2*R){const lv=e+side*R;csl=side==1?Math.max(csl,lv):Math.min(csl,lv)}
     if(side==1?y.h>=t2+(Q.sx||0):y.l<=t2-(Q.sx||0)){pts=(half?p1:3*R)+3*R;xt=y.m;break}
     if(Q.ts&&tsp===null&&nn>=20&&mx<0.5*R){tsp=2*(y.c-e)*side;tsx=y.m;if(!Q.lb){pts=tsp;xt=y.m;break}}if(y.m>=912){pts=(half?p1:(y.c-e)*side)+(y.c-e)*side;xt=y.m;break}}
    if(pts===null){const y=b3[b3.length-1];pts=(half?p1:(y.c-e)*side)+(y.c-e)*side;xt=y.m}
    if(tsp!==null&&Q.lb){if(pts===null||xt>tsx){pts=tsp}}out.push({D,nm,side,pts,rt:needRT,e,R:Math.round(R),em:q.m+3,xm:xt+3,up});busy=xt+3;cnt++;if(pts<0)dead[Math.round(X)]=1;break}
  }}return out};
