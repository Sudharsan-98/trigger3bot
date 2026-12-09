const fs=require('fs');const raw=JSON.parse(fs.readFileSync('/home/claude/bt/a5.json'));
const D={};for(const d of Object.keys(raw))D[d]=raw[d].map(([o,h,l,c,m])=>({o,h,l,c,m})).filter(x=>x.m<=925);
const DL=Object.keys(D).sort().filter(d=>D[d].length>=60);
function run(P){const res={};const add=(nm,d,pts)=>{const r=res[nm]=res[nm]||{n:0,w:0,t:0,Y:{},eq:0,pk:0,dd:0};r.n++;if(pts>0)r.w++;r.t+=pts;const y=d.slice(0,4);r.Y[y]=(r.Y[y]||0)+pts;r.eq+=pts;r.pk=Math.max(r.pk,r.eq);r.dd=Math.min(r.dd,r.eq-r.pk)};
 for(let i=21;i<DL.length;i++){const d=DL[i];if(d<'2023-01-01')continue;const b=D[d];const k=b[0].o/25000;
  const cl=DL.slice(i-20,i).map(x=>D[x].at(-1).c);const up=D[DL[i-1]].at(-1).c>cl.reduce((a,x)=>a+x,0)/20;
  const all=D[DL[i-1]].slice(-P.prev).concat(b);const off=all.length-b.length;const tol=P.tol*k,dep=P.dep*k;let busy=0,cnt=0;
  for(let j=off+2;j<all.length;j++){const r=all[j],pr=all[j-1];if(r.m+5>870||cnt>=P.maxtr)break;if(r.m<busy)continue;
   const SH=[],SL=[];for(let x=1;x<j;x++){if(all[x].h>=all[x-1].h&&all[x].h>all[x+1].h)SH.push(x);if(all[x].l<=all[x-1].l&&all[x].l<all[x+1].l)SL.push(x)}
   const sh=SH.filter(x=>x>=j-P.lb),sl=SL.filter(x=>x>=j-P.lb);const ev=[];
   if(sh.length>=1){const a=sh.at(-1);const H1=all[a].h;const mid=all.slice(a+1,j);if(mid.length>=2){const lo=Math.min(...mid.map(z=>z.l)),hi=Math.max(...mid.map(z=>z.h));if(H1-lo>=dep&&hi<=H1+tol&&r.h>=H1-tol&&r.h<=H1+tol&&r.c<r.o&&r.c<H1-tol)ev.push(['DTrej',-1,H1])}}
   if(sl.length>=1){const a=sl.at(-1);const L1=all[a].l;const mid=all.slice(a+1,j);if(mid.length>=2){const hi=Math.max(...mid.map(z=>z.h)),lo=Math.min(...mid.map(z=>z.l));if(hi-L1>=dep&&lo>=L1-tol&&r.l<=L1+tol&&r.l>=L1-tol&&r.c>r.o&&r.c>L1+tol)ev.push(['DBrej',1,L1])}}
   if(sh.length>=2){const a=sh.at(-2),c=sh.at(-1);const H1=all[a].h,H2=all[c].h;if(Math.abs(H1-H2)<=tol&&c-a>=2){const top=Math.max(H1,H2);const neck=Math.min(...all.slice(a+1,c).map(z=>z.l));if(top-neck>=dep&&all.slice(c+1,j).every(z=>z.c<=top&&z.c>=neck)){if(r.c<neck&&pr.c>=neck)ev.push(['DTneck',-1,neck]);if(r.c>top&&pr.c<=top)ev.push(['DTbrkUp',1,top])}}}
   if(sl.length>=2){const a=sl.at(-2),c=sl.at(-1);const L1=all[a].l,L2=all[c].l;if(Math.abs(L1-L2)<=tol&&c-a>=2){const bot=Math.min(L1,L2);const neck=Math.max(...all.slice(a+1,c).map(z=>z.h));if(neck-bot>=dep&&all.slice(c+1,j).every(z=>z.c>=bot&&z.c<=neck)){if(r.c>neck&&pr.c<=neck)ev.push(['DBneck',1,neck]);if(r.c<bot&&pr.c>=bot)ev.push(['DBbrkDn',-1,bot])}}}
   if(SH.length>=2&&SL.length>=1){const lh=all[SH.at(-1)].h<all[SH.at(-2)].h;const ls=all[SL.at(-1)].l;if(lh&&r.c<ls&&pr.c>=ls&&SL.at(-1)>=j-P.lb)ev.push(['LL',-1,ls])}
   if(SL.length>=2&&SH.length>=1){const hl=all[SL.at(-1)].l>all[SL.at(-2)].l;const hs=all[SH.at(-1)].h;if(hl&&r.c>hs&&pr.c<=hs&&SH.at(-1)>=j-P.lb)ev.push(['HH',1,hs])}
   const s=ev.find(z=>P.set.includes(z[0]));if(!s)continue;const [nm,side]=s;
   if(P.trend==1&&((side==1)!=up))continue;
   if(j<off)continue;const e=r.c;let sl0=side==1?r.l-P.buf*k:r.h+P.buf*k;
   if(P.slmode==1){const w=all.slice(Math.max(0,j-3),j+1);sl0=side==1?Math.min(...w.map(z=>z.l))-P.buf*k:Math.max(...w.map(z=>z.h))+P.buf*k}
   const R=(e-sl0)*side;if(R<P.minR*k||R>P.maxR*k)continue;
   let csl=sl0,mx=0,nn=0,out=null,xt=null;const t2=e+side*P.tg*R;const bi=j-off;
   for(let q=bi+1;q<b.length;q++){const y=b[q];nn++;
    if(side==1?y.l<=csl+1:y.h>=csl-1){out=csl;xt=y.m;break}
    mx=Math.max(mx,side==1?y.h-e:e-y.l);if(P.be&&mx>=R)csl=side==1?Math.max(csl,e):Math.min(csl,e);if(P.be&&mx>=2*R){const lv=e+side*R;csl=side==1?Math.max(csl,lv):Math.min(csl,lv)}
    if(side==1?y.h>=t2+1:y.l<=t2-1){out=t2;xt=y.m;break}
    if(nn>=P.ts&&mx<0.5*R){out=y.c;xt=y.m;break}
    if(y.m>=910){out=y.c;xt=y.m;break}}
   if(out==null){out=b.at(-1).c;xt=b.at(-1).m}
   add(nm,d,(out-e)*side/k-5);busy=xt+5;cnt++}}
 const o=[];for(const nm in res){const r=res[nm];const ys=['2023','2024','2025','2026'];o.push(`${nm.padEnd(8)} n${r.n} w${Math.round(100*r.w/r.n)}% tot ${Math.round(r.t)} dd ${Math.round(r.dd)} | `+ys.map(y=>Math.round(r.Y[y]||0)).join('/'))}return o.join('\n')}
const S=['DTrej','DBrej','DTneck','DTbrkUp','DBneck','DBbrkDn','LL','HH'];
const base={tol:10,dep:25,lb:36,prev:24,maxtr:2,buf:5,minR:10,maxR:60,tg:3,be:1,ts:12,trend:0,slmode:0};
for(const [lab,X] of [['base',{}],['trend',{trend:1}],['tgt2',{tg:2}],['swingSL',{slmode:1}],['dep40',{dep:40,tol:12}]]){console.log('== '+lab);for(const s of S)console.log(run({...base,...X,set:[s]}))}
