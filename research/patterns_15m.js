const fs=require('fs');const raw=JSON.parse(fs.readFileSync('/home/claude/bt/d3.json'));
const D={};for(const d of Object.keys(raw))D[d]=raw[d].map(([o,h,l,c,m])=>({o,h,l,c,m}));
const DL=Object.keys(D).sort().filter(d=>D[d].length>=100);
const a15=b=>{const o=[];for(const y of b){const k=555+Math.floor((y.m-555)/15)*15;let g=o[o.length-1];if(!g||g.s!==k){g={s:k,end:k+15,o:y.o,h:y.h,l:y.l,c:y.c};o.push(g)}else{g.h=Math.max(g.h,y.h);g.l=Math.min(g.l,y.l);g.c=y.c}}return o};
global.PAT=function(P){
 const res={};const add=(nm,d,pts)=>{const r=res[nm]=res[nm]||{n:0,w:0,t:0,Y:{},eq:0,pk:0,dd:0};r.n++;if(pts>0)r.w++;r.t+=pts;const y=d.slice(0,4);r.Y[y]=(r.Y[y]||0)+pts;r.eq+=pts;r.pk=Math.max(r.pk,r.eq);r.dd=Math.min(r.dd,r.eq-r.pk)};
 for(let i=21;i<DL.length;i++){const d=DL[i];if(d<P.from)continue;const b3=D[d],p=D[DL[i-1]];const k=b3[0].o/25000;
  const cl=DL.slice(i-20,i).map(x=>D[x].at(-1).c);const up=p.at(-1).c>cl.reduce((a,x)=>a+x,0)/20;
  const pb=a15(p),tb=a15(b3);const all=(P.prev?pb.slice(-P.prev):[]).concat(tb);const off=all.length-tb.length;
  const tol=P.tol*k,dep=P.dep*k;let busy=0,cnt=0;
  for(let j=off+2;j<all.length;j++){const r=all[j],pr=all[j-1];if(r.end>870||cnt>=2)break;if(r.end<busy)continue;
   const SH=[],SL=[];for(let x=1;x<j;x++){if(all[x].h>=all[x-1].h&&all[x].h>all[x+1].h)SH.push(x);if(all[x].l<=all[x-1].l&&all[x].l<all[x+1].l)SL.push(x)}
   const sig=[];const sh=SH.filter(x=>x>=j-P.lb),sl=SL.filter(x=>x>=j-P.lb);
   if(sh.length>=1){const a=sh.at(-1);const H1=all[a].h;const mid=all.slice(a+1,j);if(mid.length>=2){const lo=Math.min(...mid.map(z=>z.l));const hi=Math.max(...mid.map(z=>z.h));
      if(H1-lo>=dep&&hi<=H1+tol&&r.h>=H1-tol&&r.h<=H1+tol&&r.c<r.o&&r.c<H1-tol)sig.push(['dtRej',-1]);}}
   if(sl.length>=1){const a=sl.at(-1);const L1=all[a].l;const mid=all.slice(a+1,j);if(mid.length>=2){const hi=Math.max(...mid.map(z=>z.h));const lo=Math.min(...mid.map(z=>z.l));
      if(hi-L1>=dep&&lo>=L1-tol&&r.l<=L1+tol&&r.l>=L1-tol&&r.c>r.o&&r.c>L1+tol)sig.push(['dbRej',1]);}}
   if(sh.length>=2){const a=sh.at(-2),c=sh.at(-1);const H1=all[a].h,H2=all[c].h;if(Math.abs(H1-H2)<=tol&&c-a>=2){const top=Math.max(H1,H2);const neck=Math.min(...all.slice(a+1,c).map(z=>z.l));
      if(top-neck>=dep&&all.slice(c+1,j).every(z=>z.c<=top&&z.c>=neck)){if(r.c<neck&&pr.c>=neck)sig.push(['dtBrkDn',-1]);if(r.c>top&&pr.c<=top)sig.push(['dtBrkUp',1]);}}}
   if(sl.length>=2){const a=sl.at(-2),c=sl.at(-1);const L1=all[a].l,L2=all[c].l;if(Math.abs(L1-L2)<=tol&&c-a>=2){const bot=Math.min(L1,L2);const neck=Math.max(...all.slice(a+1,c).map(z=>z.h));
      if(neck-bot>=dep&&all.slice(c+1,j).every(z=>z.c>=bot&&z.c<=neck)){if(r.c>neck&&pr.c<=neck)sig.push(['dbBrkUp',1]);if(r.c<bot&&pr.c>=bot)sig.push(['dbBrkDn',-1]);}}}
   if(SH.length>=2&&SL.length>=1){const lh=all[SH.at(-1)].h<all[SH.at(-2)].h;const ls=all[SL.at(-1)].l;if(lh&&r.c<ls&&pr.c>=ls&&SL.at(-1)>=j-P.lb)sig.push(['LL',-1]);}
   if(SL.length>=2&&SH.length>=1){const hl=all[SL.at(-1)].l>all[SL.at(-2)].l;const hs=all[SH.at(-1)].h;if(hl&&r.c>hs&&pr.c<=hs&&SH.at(-1)>=j-P.lb)sig.push(['HH',1]);}
   for(const x of SH.slice(-3)){const lv=all[x].h;const bi=all.findIndex((z,q)=>q>x&&q<j&&z.c>lv);if(bi>0&&j-bi<=6&&j>bi+1&&r.l<=lv+tol&&r.c>lv&&r.c>r.o&&all.slice(bi+1,j).every(z=>z.c>lv)){sig.push(['pbUp',1]);break}}
   for(const x of SL.slice(-3)){const lv=all[x].l;const bi=all.findIndex((z,q)=>q>x&&q<j&&z.c<lv);if(bi>0&&j-bi<=6&&j>bi+1&&r.h>=lv-tol&&r.c<lv&&r.c<r.o&&all.slice(bi+1,j).every(z=>z.c<lv)){sig.push(['pbDn',-1]);break}}
   const s=sig.find(z=>P.set.includes(z[0]));if(!s)continue;const [nm,side]=s;
   if(P.trend==1&&((side==1)!=up))continue; if(P.trend==-1&&((side==1)==up))continue;
   const w=b3.filter(q=>q.m>=r.end&&q.m<r.end+60);
   for(const q of w){const qi=b3.indexOf(q);const pq=b3[qi-1];const rg=q.h-q.l;if(rg<=0||!pq)continue;
    const ok=side==1?(q.c>q.o&&q.c>pq.h&&q.c-q.o>=0.5*rg):(q.c<q.o&&q.c<pq.l&&q.o-q.c>=0.5*rg);if(!ok)continue;
    const e=q.c;let sl=side==1?r.l-15*k:r.h+15*k;let R=(e-sl)*side;if(R>80*k){const s5=b3.slice(Math.max(0,qi-4),qi+1);sl=side==1?Math.min(...s5.map(y=>y.l))-5:Math.max(...s5.map(y=>y.h))+5;R=(e-sl)*side}
    if(R<P.minR*k||R>100*k)break;
    let csl=sl,mx=0,nn=0,out=null,xt=null;const t2=e+side*P.tg*R;
    for(const y of b3){if(y.m<=q.m)continue;nn++;
     if(side==1?y.l<=csl+1:y.h>=csl-1){out=csl;xt=y.m;break}
     mx=Math.max(mx,side==1?y.h-e:e-y.l);if(mx>=R)csl=side==1?Math.max(csl,e):Math.min(csl,e);if(mx>=2*R){const lv=e+side*R;csl=side==1?Math.max(csl,lv):Math.min(csl,lv)}
     if(side==1?y.h>=t2+1:y.l<=t2-1){out=t2;xt=y.m;break}
     if(nn>=20&&mx<0.5*R){out=y.c;xt=y.m;break}
     if(y.m>=912){out=y.c;xt=y.m;break}}
    if(out==null){out=b3.at(-1).c;xt=b3.at(-1).m}
    add(nm,d,(out-e)*side/k-5);busy=xt+3;cnt++;break}
  }}
 const o=[];for(const nm in res){const r=res[nm];const ys=Object.keys(r.Y).sort();o.push(`${nm.padEnd(8)} n${r.n} w${Math.round(100*r.w/r.n)}% tot ${Math.round(r.t)} dd ${Math.round(r.dd)} pos ${ys.filter(y=>r.Y[y]>0).length}/${ys.length} | `+ys.map(y=>Math.round(r.Y[y])).join('/'))}return o.join('\n')};
const S=['dtRej','dbRej','dtBrkDn','dtBrkUp','dbBrkUp','dbBrkDn','LL','HH','pbUp','pbDn'];
for(const tr of [0,1]){console.log('trend',tr);for(const s of S)console.log(PAT({set:[s],tol:15,dep:40,lb:16,prev:8,minR:20,tg:3,trend:tr,from:'2015-03-01'}))}
