// najlepsze talie przeciw najlepszym. node tools/meta.mjs index.html [warianty.mjs nazwa] [--rund 2] [--json plik]
// 1) wszystkie pary klubów × legendy × style budowania, odsiewane w trzech etapach coraz dłuższymi seriami (bez „szczęściarzy”)
// 2) najlepsze talie poprawiane karta po karcie, 3) czołówka każda z każdą, 4) dla każdej szukana kontra w całym polu
import {Worker,isMainThread,workerData,parentPort} from 'worker_threads';import os from 'os';import path from 'path';import fs from 'fs';import {pathToFileURL} from 'url';
import {load} from './balans.mjs';
const opt=k=>{const i=process.argv.indexOf('--'+k);return i>0?process.argv[i+1]:null};
const wez=async(plik,war)=>{const f=war?(await import(pathToFileURL(path.resolve(war[0])))).default[war[1]]:null;if(war&&!f)throw Error('nie ma wariantu '+war[1]);
 return load(plik,h=>{h=h.replace('window.__sim=()=>({','window.__sim=()=>({CSP,SPI,');return f?f(h):h})};
const KRZYWE={std:[1,1,2,2,2,3,3,3,4,4,4,5,5,6],agro:[1,1,1,1,2,2,2,2,3,3,3,3,4,4],ciezka:[1,2,2,3,3,3,4,4,4,5,5,5,6,7]};
const wart=d=>d.atk+d.hp+(d.loko?2:0)+(d.pol||d.adv?1:0)+(d.role?2:0)+(d.ab&&d.ab!=='none'?.5:0)-(d.risk?1.5:0);
export function buduj(s,[A,B,leg,styl]){const D=s.D,l=[],sc=styl==='staty'?d=>d.atk+d.hp:wart,mp=d=>!d.spell&&!d.tb&&!d.tok,ok=d=>!s.deckOk(l,d,A);
 const L=D.find(d=>d.tb&&(d.star===leg||d.ab===leg));if(L)l.push(L.i);
 (KRZYWE[styl]||KRZYWE.std).forEach((c,k)=>{for(const kl of((styl==='rowno'?k%2:k%3===1)?[B,A]:[A,B]))for(const t of[0,1,2]){const P=D.filter(d=>mp(d)&&d.c===kl&&Math.abs(d.cost-c)<=t&&ok(d));if(P.length){l.push(P.reduce((a,b)=>sc(b)>sc(a)?b:a).i);return}}});
 for(const c of[A,B])for(const i of s.CSP)if(D[i].cl===c&&l.length<20&&ok(D[i]))l.push(i);
 for(const i of s.SPI)if(l.length<20&&D[i].spell!=='uchyl'&&ok(D[i]))l.push(i);
 for(const c of[A,B])for(const d of D.filter(d=>mp(d)&&d.c===c).sort((a,b)=>sc(b)-sc(a)))if(l.length<20&&ok(d))l.push(d.i);
 return{n:[A,B,leg,styl].join('+'),main:A,ids:l}}
export const legalna=(s,t)=>{const l=[];const r=t.ids.slice().sort((a,b)=>(s.D[a].spell?1:0)-(s.D[b].spell?1:0));for(const i of r){if(s.deckOk(l,s.D[i],t.main))return false;l.push(i)}return l.length===20};
if(!isMainThread){const s=await wez(workerData.plik,workerData.war);const kop=t=>({n:t.n,main:t.main,ids:t.ids.slice()});
 parentPort.on('message',({id,jobs})=>{const out=[];for(const[a,b,n,x,y]of jobs){let w=0;for(let k=0;k<n;k++){const S=k%2?s.auto(kop(b),kop(a)):s.auto(kop(a),kop(b)),ja=k%2?'o':'p';w+=S.over===ja?1:S.over==='p'||S.over==='o'?0:.5}out.push([x,y,w,n])}parentPort.postMessage({id,out})});parentPort.postMessage({gotow:1})}
else if(process.argv[1].endsWith('meta.mjs')){try{os.setPriority(19)}catch(e){}const plik=path.resolve(process.argv[2]),war=process.argv[3]&&!process.argv[3].startsWith('--')?[process.argv[3],process.argv[4]]:null,s=await wez(plik,war),D=s.D;
 const W=Array.from({length:Math.max(2,+opt("watki")||16)},()=>new Worker(new URL(import.meta.url),{workerData:{plik,war}}));await Promise.all(W.map(w=>new Promise((ok,no)=>{w.once('message',ok);w.once('error',no)})));
 const graj=jobs=>new Promise((ok,no)=>{const R=[];let i=0,w0=0;const K=Math.max(1,Math.min(60,Math.ceil(jobs.length/W.length/8)));for(const w of W){w.removeAllListeners('message');w.removeAllListeners('error');w.on('error',no);const daj=()=>{if(i<jobs.length){w.postMessage({jobs:jobs.slice(i,i+K)});i+=K}else if(++w0===W.length)ok(R)};w.on('message',m=>{R.push(...m.out);daj()});daj()}});
 const licz=async(T,pole,n)=>{const J=[];T.forEach((t,x)=>pole.forEach((o,y)=>{if(t.n!==o.n)J.push([t,o,n,x,y])}));const A=T.map(()=>[0,0]);for(const[x,,w,k]of await graj(J)){A[x][0]+=w;A[x][1]+=k}return T.map((t,x)=>({...t,p:A[x][0]/A[x][1]})).sort((a,b)=>b.p-a.p)};
 const para=t=>t.n.split('+').slice(0,2).sort().join('+'),rozne=(T,na,ile)=>{const c={},o=[];for(const t of T){const k=para(t);if((c[k]=(c[k]||0)+1)<=na)o.push(t);if(o.length>=ile)break}return o};
 const kl=[...new Set(D.filter(d=>!d.spell&&!d.tb&&!d.tok&&d.c&&d.c!=='niez.').map(d=>d.c))],lg=D.filter(d=>d.tb&&!d.spell&&!d.tok).map(d=>d.star||d.ab);
 const wid=new Set(),K=[];for(const a of kl)for(const b of kl)if(a!==b)for(const l of lg)for(const st of['std','agro','ciezka','rowno','staty']){const t=buduj(s,[a,b,l,st]);if(!legalna(s,t))continue;const h=a+t.ids.slice().sort((x,y)=>x-y).join();if(wid.has(h))continue;wid.add(h);K.push(t)}
 console.log('legalnych różnych talii:',K.length);
 let pole=[['PiS','Konfederacja_KP','nawrocki','std'],['PiS','Razem','tbzand','agro'],['PSL-TD','Lewica','walesa','std'],['PSL-TD','Centrum','kosiniak','rowno'],['Lewica','PSL-TD','grodzka','std'],['Polska2050','Centrum','kwasniewski','ciezka'],['KO','PSL-TD','walesa','rowno'],['Demokracja','Lewica','korwin','std']].map(x=>buduj(s,x)),szer=[];
 let P0=K;for(let r=0;r<(+opt('rund')||2);r++){let T=await licz(P0,pole,r?2:1);if(!r)for(const[nz,poz]of[['legendy',2],['kluby',0]]){const g={};for(const t of T)for(const k of poz?[t.n.split('+')[2]]:t.n.split('+').slice(0,2))(g[k]=g[k]||[]).push(t.p);console.log(nz+':',Object.entries(g).map(([k,v])=>[k,100*v.reduce((a,b)=>a+b)/v.length]).sort((a,b)=>b[1]-a[1]).map(([k,v])=>k+' '+v.toFixed(0)).join(', '))}
  T=await licz(T.slice(0,4000),pole,4);if(!r)P0=T;T=await licz(T.slice(0,800),pole,15);T=await licz(rozne(T,12,120),pole,70);szer=T;pole=rozne(T,2,12);console.log('runda',r+1,'czołówka:',pole.slice(0,4).map(t=>t.n+' '+(100*t.p).toFixed(0)).join(', '))}
 // karta po karcie: 2 rundy podmian w całej czołówce
 // mistrzowie z poprzednich przebiegów (--pula a.json,b.json) grają o miejsce w czołówce, żeby mocna talia nie umknęła przez los
 if(opt('pula')){const A=[];for(const p of opt('pula').split(','))for(const r of JSON.parse(fs.readFileSync(p,'utf8'))){const ids=r.ids.map(i=>s.byId.get(i));if(ids.some(i=>i==null))continue;const t={n:r.n.replace(/\*.*$/,'')+'~'+A.length,main:r.main,ids};if(legalna(s,t))A.push(t)}const T=await licz([...A,...pole],pole,40);pole=rozne(await licz(T.slice(0,40),pole,100),2,12);console.log('mistrzów w puli:',A.length,'w czołówce:',pole.filter(t=>t.n.includes('~')).length)}
 let best=pole.map(t=>({...t}));for(let g=0;g<2;g++)for(let q=0;q<best.length;q++){const b=best[q],[A,B]=b.n.split('+'),M=[],bylo=new Set();for(let z=0;z<400&&M.length<60;z++){const ids=b.ids.slice(),j=Math.floor(Math.random()*20);if(D[ids[j]].tb)continue;const P=D.filter(d=>!d.tok&&!d.tb&&!ids.includes(d.i)&&(d.spell?!d.zest:(d.c===A||d.c===B)&&Math.abs(d.cost-(D[ids[j]].cost||2))<=2));ids[j]=P[Math.floor(Math.random()*P.length)].i;const h=ids.join();if(bylo.has(h))continue;bylo.add(h);const t={n:b.n+'#'+M.length,main:b.main,ids};if(legalna(s,t))M.push(t)}
   const I=await licz(M,pole,6),F=await licz([...I.slice(0,8),b],pole,60);const n=F[0];if(n.n!==b.n)best[q]={n:b.n,main:n.main,ids:n.ids}}
 best=best.map(t=>({...t,n:t.n+'*'}));const F=best;
 const N=600,J=[];F.forEach((a,x)=>F.forEach((b,y)=>{if(x<y)for(let k=0;k<12;k++)J.push([a,b,N/12,x,y])}));const M=F.map(()=>F.map(()=>[0,0]));for(const[x,y,w,n]of await graj(J)){M[x][y][0]+=w;M[x][y][1]+=n;M[y][x][0]+=n-w;M[y][x][1]+=n}
 // kontra: najpierw całe pole (120) po 30 meczów, 8 najlepszych po 400
 const pr=(x,y)=>100*M[x][y][0]/M[x][y][1],R=[];for(let x=0;x<F.length;x++){const k1=await licz([...szer,...F.filter(t=>t.n!==F[x].n)],[F[x]],30),k2=await licz(k1.slice(0,8),[F[x]],400);const sr=F.map((_,y)=>y).filter(y=>y!==x).reduce((a,y)=>a+pr(x,y),0)/(F.length-1);R.push({n:F[x].n,main:F[x].main,sr,kontra:k2[0].n,kp:100*k2[0].p,ids:F[x].ids.map(i=>D[i].id),kontraIds:k2[0].ids.map(i=>D[i].id),kontraMain:k2[0].main})}
 R.sort((a,b)=>b.sr-a.sr);console.log('czołówka każda z każdą (600 na parę; * = poprawiona karta po karcie):');for(const r of R)console.log(' ',r.sr.toFixed(1),r.n.padEnd(42),'kontra wygrywa',r.kp.toFixed(0)+'%:',r.kontra);
 const v=R.map(r=>r.sr);console.log('rozpiętość',Math.min(...v).toFixed(1)+'–'+Math.max(...v).toFixed(1),'odch.',Math.sqrt(v.reduce((a,x)=>a+(x-50)**2,0)/v.length).toFixed(2),'najsłabsza kontra',Math.min(...R.map(r=>r.kp)).toFixed(0)+'%');
 if(opt('json'))fs.writeFileSync(opt('json'),JSON.stringify(R));process.exit(0)}
