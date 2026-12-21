// Talie hybrydowe i różnorodność meczów. node tools/hybrydy.mjs <index.html> hyb1|hyb2|var [gier]
import {Worker,isMainThread,workerData,parentPort} from 'worker_threads';import os from 'os';import fs from 'fs';import vm from 'vm';import path from 'path';
function load(file,patch){let h=fs.readFileSync(file,'utf8');if(patch)h=patch(h);const i=h.indexOf('<script>\n{'),js=h.slice(i+8,h.indexOf('</script>',i));
 const stub=new Proxy(function(){},{get:(t,k)=>k===Symbol.toPrimitive?()=>'':k===Symbol.iterator?function*(){}:k==='length'?0:['forEach','map','filter'].includes(k)?()=>[]:stub,set:()=>true,apply:()=>stub,has:()=>true});
 const c={console,Math,structuredClone,setTimeout:()=>0,clearTimeout(){},matchMedia:()=>({matches:false}),innerWidth:1600,innerHeight:900,addEventListener(){},localStorage:{getItem:()=>null,setItem(){}},navigator:{}};
 c.document=new Proxy({},{get:(t,k)=>k==='addEventListener'?()=>{}:k==='querySelectorAll'?()=>[]:stub});c.window=c;c.__norender=true;vm.createContext(c);vm.runInContext(fs.readFileSync(path.join(path.dirname(file),'data.js'),'utf8'),c);vm.runInContext(js,c);return c.__sim()}
const patch=h=>h.replace('window.__sim=()=>({','window.__sim=()=>({deckOk,buildDeck,mainClub,SPI,CSP,CURVE,')
 .replace("const oIds=buildDeck(oType);","const oIds=typeof oType==='string'?buildDeck(oType):oType.ids;").replace("o:oType==='mix'?mainClub(oIds):oType},voteView","o:typeof oType!=='string'?oType.main:oType==='mix'?mainClub(oIds):oType},voteView")
 .replace("(S.hist=S.hist||[]).unshift({o,d,s,k,pk});","(S.hist=S.hist||[]).unshift({o,d,s,k,pk});(S.full=S.full||[]).push([S.turn,o,d,k]);");
function hybryda(s,A,B,leg,pak){const D=s.D,list=[],sc=d=>d.atk+d.hp+(d.loko?2:0)+(d.pol||d.adv?1:0)+(d.pw||d.role?2:0)+(d.ab&&d.ab!=='none'?.5:0)-(d.risk?1.5:0);
 const L=leg?D.find(d=>d.star===leg):null;if(L)list.push(L.i);
 const sl=[1,1,2,2,2,3,3,3,4,4,4,5,5,6];
 sl.forEach((cost,k)=>{for(const c of(k%3===1?[B,A]:[A,B]))for(const tol of[0,1,2]){const pool=D.filter(d=>!d.spell&&!d.tb&&!d.tok&&d.c===c&&Math.abs(d.cost-cost)<=tol&&!s.deckOk(list,d,A));if(pool.length){list.push(pool.reduce((a,b)=>sc(b)>sc(a)?b:a).i);return}}});
 for(const k of pak||[]){const d=D.find(d=>d.spell===k);if(d&&list.length<20&&!s.deckOk(list,d,A))list.push(d.i)}
 for(const c of[A,B])for(const i of s.CSP.filter(i=>D[i].cl===c))if(list.length<20&&!s.deckOk(list,D[i],A))list.push(i);
 for(const i of s.SPI)if(list.length<20&&D[i].spell!=='uchyl'&&!s.deckOk(list,D[i],A))list.push(i);
 for(const c of[A,B,A])for(const d of D.filter(d=>!d.spell&&!d.tb&&!d.tok&&d.c===c).sort((a,b)=>sc(b)-sc(a)))if(list.length<20&&!s.deckOk(list,d,A))list.push(d.i);
 return{ids:list,n:A+'+'+B+(leg?'+'+leg:''),main:A}}
if(!isMainThread){const{file,jobs}=workerData;const s=load(file,patch),out=[];
 for(const j of jobs){
  if(j.t==='h'){let w=0;const spec=hybryda(s,j.A,j.B,j.leg,j.pak),os=j.O?hybryda(s,...j.O):null;for(let k=0;k<j.n;k++){const S=s.auto({...spec,ids:spec.ids.slice()},os?{...os,ids:os.ids.slice()}:j.opp);w+=S.over==='p'?1:S.over==='o'?0:.5}out.push({ids:spec.ids.map(i=>s.D[i].id),main:spec.main,k:spec.n+(j.pak?'+kontra':''),opp:os?os.n:j.opp,w,n:j.n,len:spec.ids.length,wl:spec.ids.filter(i=>s.D[i].loko==='wlok').length,lk:spec.ids.filter(i=>s.D[i].loko==='lok').length,st:spec.ids.reduce((a,i)=>a+s.D[i].atk+s.D[i].hp,0),sk:spec.ids.map(i=>s.D[i].n.split(' ').pop()+(s.D[i].spell?'*':''))})}
  else{const stale=j.fixed?{ids:s.buildDeck(j.a),n:j.a,main:j.a==='mix'?null:j.a}:null;
   for(let k=0;k<j.n;k++){const S=s.auto(stale?{...stale,ids:stale.ids.slice(),main:stale.main||undefined}:j.a);const P=(S.full||[]).filter(x=>x[1]==='p'&&x[3]!=='atk'&&x[2]!=null);const W=S.results.filter(x=>x.win).map(x=>x.win);
    out.push({a:j.a,jid:j.jid,fx:!!j.fixed,inDeck:[...new Set(P.map(x=>x[2]))].filter(i=>(stale?stale.ids:[]).includes(i)),turn:S.turn,over:S.over,open:P.slice(0,3).map(x=>x[2]),set:[...new Set(P.map(x=>x[2]))],atk:(S.full||[]).filter(x=>x[1]==='p'&&x[3]==='atk').length,W,leg:P.some(x=>s.D[x[2]].tb),fin:P.some(x=>s.D[x[2]].fin),bills:S.bills.map(b=>b.k),eff:S.bills.map(b=>b.eff)})}}}
 parentPort.postMessage(out)}
else{const[,,file,mode,nn]=process.argv,n=+nn||40;const s=load(file,patch),ids=s.DECKTYPES.map(d=>d.id),clubs=ids.filter(x=>x!=='mix');let jobs=[];
 const legOf=A=>{const z=s.D.find(d=>d.star&&(A==='PiS'?d.star==='duda':d.c===A));return z?z.star:null};
 if(mode==='hyb1')for(const A of clubs)for(const B of clubs)if(A!==B)for(const opp of ids)jobs.push({t:'h',A,B,leg:legOf(A),opp,n});
 if(mode==='hyb2'){const top=JSON.parse(fs.readFileSync(process.argv[5],'utf8'));const legs=s.D.filter(d=>d.star).map(d=>d.star);for(const[A,B]of top)for(const leg of legs)for(const opp of ids)jobs.push({t:'h',A,B,leg,opp,n})}
 if(mode==='hyb3'){const L=JSON.parse(fs.readFileSync(process.argv[5],'utf8'));for(const X of L)for(const Y of L)if(X!==Y)jobs.push({t:'h',A:X[0],B:X[1],leg:X[2],O:Y,n})}
 if(mode==='one'){for(const X of JSON.parse(fs.readFileSync(process.argv[5],'utf8')))for(const opp of ids)jobs.push({t:'h',A:X[0],B:X[1],leg:X[2],opp,n})}
 if(mode==='vs'){const T=JSON.parse(fs.readFileSync(process.argv[5],'utf8'));for(const O of T)for(const A of clubs)for(const B of clubs)if(A!==B&&!(A===O[0]&&B===O[1]))jobs.push({t:'h',A,B,leg:legOf(A),O,n,pak:process.env.PAK?process.env.PAK.split(','):undefined})}
 if(mode==='var')for(const a of ids)for(const fixed of[0,1])for(let k=0;k<8;k++)jobs.push({t:'v',a,fixed,jid:a+k,n:Math.ceil(n/8)});
 const Wn=Math.max(2,os.cpus().length-4),ch=Array.from({length:Wn},()=>[]);jobs.sort(()=>Math.random()-.5).forEach((j,i)=>ch[i%Wn].push(j));
 const R=(await Promise.all(ch.map(jobs=>new Promise((ok,no)=>{const w=new Worker(new URL(import.meta.url),{workerData:{file,jobs}});w.on('message',ok);w.on('error',no)})))).flat();
 fs.writeFileSync(process.argv[['hyb2','hyb3','one','vs'].includes(mode)?6:5]||'/dev/stdout',JSON.stringify(R))}
