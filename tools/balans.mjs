// szybki symulator bez przeglądarki; node bal.mjs plik.html gier_na_parę [patch.js]
import {Worker,isMainThread,workerData,parentPort} from 'worker_threads';import fs from 'fs';import vm from 'vm';import os from 'os';import path from 'path';
export function load(file,patch){let h=fs.readFileSync(file,'utf8');if(patch)h=patch(h);const i=h.indexOf('<script>\n{'),js=h.slice(i+8,h.indexOf('</script>',i));
 const stub=new Proxy(function(){},{get:(t,k)=>k===Symbol.toPrimitive?()=>'':k===Symbol.iterator?function*(){}:k==='length'?0:['forEach','map','filter'].includes(k)?()=>[]:stub,set:()=>true,apply:()=>stub,has:()=>true});
 const c={console,Math,structuredClone,setTimeout:()=>0,clearTimeout(){},matchMedia:()=>({matches:false}),innerWidth:1600,innerHeight:900,addEventListener(){},localStorage:{getItem:()=>null,setItem(){}},navigator:{}};
 c.document=new Proxy({},{get:(t,k)=>k==='addEventListener'?()=>{}:k==='querySelectorAll'?()=>[]:stub});c.window=c;c.__norender=true;vm.createContext(c);vm.runInContext(fs.readFileSync(path.join(path.dirname(file),'data.js'),'utf8'),c);vm.runInContext('(function(Math,structuredClone){'+js+'\n})(Math,structuredClone)',c);return c.__sim()}
if(!isMainThread&&workerData.file){const{file,jobs,patch}=workerData;const f=patch?(await import(patch)).default:null;const s=load(file,f);const out=[];
 for(const[a,b,n]of jobs)for(let k=0;k<n;k++){const S=s.auto(a,b);const r=S.results.filter(x=>x.win);out.push([a,b,S.over,S.first,r[0]?r[0].win:null,r.length===2&&r[0].win===r[1].win?1:0])}parentPort.postMessage(out)}
else if(process.argv[1].endsWith('balans.mjs')){const[,,file,n,patch]=process.argv;const s=load(file,patch?(await import(path.resolve(patch))).default:null),ids=s.DECKTYPES.map(d=>d.id),W=Math.max(2,os.cpus().length-4);
 const pairs=[];for(const a of ids)for(const b of ids)if(a!==b)pairs.push([a,b]);const chunks=Array.from({length:W},()=>[]);const per=Math.ceil(+n/W);for(const c of chunks)for(const q of pairs)c.push([...q,per]);
 const R=(await Promise.all(chunks.map(jobs=>new Promise((ok,no)=>{const w=new Worker(new URL(import.meta.url),{workerData:{file,jobs,patch:patch&&path.resolve(patch)}});w.on('message',ok);w.on('error',no)})))).flat();
 const w={},m={};let f=0,fv=0,t0=0;for(const[a,b,o,fi,v1,two]of R){const A=o==='p'?1:o==='o'?0:.5;(w[a]=w[a]||[0,0])[0]+=A;w[a][1]++;(w[b]=w[b]||[0,0])[0]+=1-A;w[b][1]++;const k=a+'>'+b,k2=b+'>'+a;(m[k]=m[k]||[0,0])[0]+=A;m[k][1]++;(m[k2]=m[k2]||[0,0])[0]+=1-A;m[k2][1]++;f+=o===fi;fv+=v1===o;t0+=two}
 console.log('gier',R.length,'zaczynający',(100*f/R.length).toFixed(1),'1.głosowanie→mecz',(100*fv/R.length).toFixed(1),'2:0',(100*t0/R.length).toFixed(1));
 console.log(ids.map(d=>`${d} ${(100*w[d][0]/w[d][1]).toFixed(1)}`).join(' | '));
 const L=Object.entries(m).map(([k,x])=>[k,100*x[0]/x[1]]).sort((a,b)=>b[1]-a[1]).slice(0,6);console.log('najgorsze pary:',L.map(([k,v])=>k+' '+v.toFixed(0)).join(', '))}
