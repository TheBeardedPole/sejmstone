// Sejmstone: serwer meczów gracz–gracz. Bez zależności: node serwer/serwer.mjs [port]
// Zasady liczy ta sama gra (index.html) uruchomiona w vm; przeglądarki wysyłają ruchy i dostają tylko to, co wolno im widzieć.
import http from 'http';import fs from 'fs';import path from 'path';import vm from 'vm';import crypto from 'crypto';import zlib from 'zlib';import {fileURLToPath} from 'url';
const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'),PORT=+(process.argv[2]||process.env.PORT||8790);
function load(){const h=fs.readFileSync(path.join(ROOT,'index.html'),'utf8'),i=h.indexOf('<script>\n{'),js=h.slice(i+8,h.indexOf('</script>',i));
 const stub=new Proxy(function(){},{get:(t,k)=>k===Symbol.toPrimitive?()=>'':k===Symbol.iterator?function*(){}:k==='length'?0:['forEach','map','filter'].includes(k)?()=>[]:stub,set:()=>true,apply:()=>stub,has:()=>true});
 const c={console,Math,structuredClone,setTimeout:()=>0,clearTimeout(){},matchMedia:()=>({matches:false}),innerWidth:1600,innerHeight:900,addEventListener(){},localStorage:{getItem:()=>null,setItem(){}},navigator:{}};
 c.document=new Proxy({},{get:(t,k)=>k==='addEventListener'?()=>{}:k==='querySelectorAll'?()=>[]:stub});c.window=c;c.__norender=true;c.__srv=true;vm.createContext(c);
 vm.runInContext(fs.readFileSync(path.join(ROOT,'data.js'),'utf8'),c);vm.runInContext(js,c);return c.__sim()}
const G=load(),DECKS=new Set([...G.DECKTYPES.map(d=>d.id),...Object.keys(G.BLOKI)]),MALE=new Set(G.SMALL);

// ---------- konta, ranking, diety, paczki ----------
// Gra jest darmowa: diet nie da się kupić, zdobywa się je tylko grą. Paczka nigdy nie daje karty, którą już masz.
const DANE=process.env.SEJMSTONE_DANE||path.join(ROOT,'serwer','dane');fs.mkdirSync(DANE,{recursive:true});
// Brak pliku to pierwszy start. Plik, który jest, ale nie da się go odczytać: konta i config zatrzymują serwer (inaczej pierwszy zapis skasowałby konta),
// a sesje i mecze odkładamy jako *.zepsuty i gramy dalej.
const czytaj=(n,d)=>{const f=path.join(DANE,n);try{const x=JSON.parse(fs.readFileSync(f,'utf8'));if(!x||typeof x!=='object'||Array.isArray(x)!==Array.isArray(d))throw new Error('zła zawartość');return x}
 catch(e){if(e.code==='ENOENT')return d;console.error(`Nie da się odczytać ${f}: ${e.message}`);
  if(n==='konta.json'||n==='config.json'){console.error('Serwer nie startuje. Przywróć plik z kopii (/var/backups/sejmstone) albo popraw jego uprawnienia.');process.exit(1)}
  try{fs.renameSync(f,f+'.zepsuty')}catch(x){console.error(x.message)}return d}};
let CFG=czytaj('config.json',null);if(!CFG){
 if(fs.existsSync(path.join(DANE,'konta.json'))){console.error('Są konta, ale brakuje config.json z sekretem, z którego powstają ich identyfikatory. Przywróć go z kopii.');process.exit(1)}
 CFG={sekret:crypto.randomBytes(32).toString('hex'),google_id:'',google_secret:'',baza:'',dev_login:!DANE.startsWith('/var/')};fs.writeFileSync(path.join(DANE,'config.json'),JSON.stringify(CFG,null,1),{mode:0o600})}
const KONTA=czytaj('konta.json',{}),SESJE=czytaj('sesje.json',{});let brudne=false;
const zapisz=()=>{if(!brudne)return;brudne=false;try{for(const[n,o]of[['konta.json',KONTA],['sesje.json',SESJE]]){const f=path.join(DANE,n);fs.writeFileSync(f+'.tmp',JSON.stringify(o),{mode:0o600});fs.renameSync(f+'.tmp',f)}}catch(e){brudne=true;console.error('zapis kont',e)}};
setInterval(zapisz,5000);process.on('SIGTERM',()=>{zapisz();zapiszMecze();process.exit(0)});process.on('SIGINT',()=>{zapisz();zapiszMecze();process.exit(0)});
const EKO={paczka:100,wPaczce:3,mecz:25,wygrana:25,mandatMecz:1,mandatWygrana:1,mandatLegenda:20,szanse:{legendary:5,epic:20,rare:75},K:32,start:1000,
 bot:{zaspany:{wygrana:20,przegrana:10,mandat:0},latwy:{wygrana:34,przegrana:17,mandat:1},trudny:{wygrana:34,przegrana:17,mandat:1},tydzDiety:700,tydzMandat:14}}; // paczka: z człowiekiem co 2 wygrane albo 4 mecze, z komputerem co 3 wygrane albo 6 meczów
// Kadencja: jedna droga na konto. Każdy mecz daje punkty, każdy krok ma z góry znaną nagrodę; klucz do małego klubu jest już w kroku 2.
const KAD={koszt:n=>n===1?1:n===2?2:5,klucze:[2,12,24],male:5,mandat:10,pkt:{wygrana:3,przegrana:2,botTrudny:3,botWygrana:2,bot:1,botTydz:42},
 typ:n=>KAD.klucze.includes(n)?'klucz':n===1?'paczka':n%10===0?'leg':n%5===3?'rare':n%5===0?'epic':n%5===2?'diety':'paczka'};
const kadProg=n=>{let s=0;for(let i=1;i<=n;i++)s+=KAD.koszt(i);return s};
const dzis=()=>new Date().toLocaleDateString('sv',{timeZone:'Europe/Warsaw'});
// limity z komputerem liczą się od poniedziałku do niedzieli
const tydzien=()=>{const d=new Date(dzis()+'T12:00:00Z');d.setUTCDate(d.getUTCDate()-(d.getUTCDay()+6)%7);return d.toISOString().slice(0,10)};
const botDzis=k=>{const t=tydzien();if(!k.bot||k.bot.d!==t)k.bot={d:t,diety:0,mandat:0,kad:0};return k.bot};
// Rangi: 10 szczebli po 3 gwiazdki. Mecz rankingowy: wygrana +1 gwiazdka, przegrana −1. Na trzech pierwszych szczeblach gwiazdek się nie traci,
// zdobytej rangi nie traci się nigdy. Na szczycie (Marszałek Sejmu) o kolejności decyduje ukryty ranking (k.r), ten sam, który dobiera rywali.
const RANGI=['Teczkowy','Asystent','Radny','Poseł','Szef komisji','Szef klubu','Wiceminister','Minister','Wicemarszałek','Marszałek Sejmu'],GW=3,GWMAX=(RANGI.length-1)*GW,BEZSTRAT=3;
const gwiazdki=k=>{if(k.gw==null)k.gw=Math.max(0,Math.min(GWMAX,(k.w||0)-(k.l||0)));return k.gw}; // stare konta: start z bilansu
const rangaI=k=>Math.min(RANGI.length-1,Math.floor(gwiazdki(k)/GW)),ranga=k=>RANGI[rangaI(k)],wRandze=k=>rangaI(k)===RANGI.length-1?0:gwiazdki(k)-rangaI(k)*GW;
function gwZmiana(k,win){const g=gwiazdki(k),i=rangaI(k);if(win)k.gw=Math.min(GWMAX,g+1);else if(i>=BEZSTRAT&&i<RANGI.length-1)k.gw=Math.max(i*GW,g-1);return{d:k.gw-g,awans:rangaI(k)>i}}
const PULA=G.D.filter(d=>!d.spell&&!d.tb&&!d.tok&&['rare','epic','legendary'].includes(d.rar)),LEG=G.D.filter(d=>d.tb&&!d.tok),ZEST=G.D.filter(d=>d.zest);
const DOZDOBYCIA=new Set([...PULA,...LEG,...ZEST].map(d=>d.id));
// zamknięte testy: gdy config ma "biala_lista": true, każdy adres /api/ poza kilkoma wymaga kodu z zaproszenia.json ({"KOD":"dla kogo"})
let ZAP={},zapM=0;const zapPlik=path.join(DANE,'zaproszenia.json');
const zaproszenia=()=>{try{const m=fs.statSync(zapPlik).mtimeMs;if(m!==zapM){zapM=m;ZAP=JSON.parse(fs.readFileSync(zapPlik,'utf8'))}}catch(e){ZAP={}}return ZAP};
const kodZ=x=>String(x||'').toUpperCase().replace(/[^A-Z0-9]/g,'').slice(0,16);
const wpuszczony=(req,u)=>!CFG.biala_lista||Object.hasOwn(zaproszenia(),kodZ(req.headers['x-zaproszenie']||u.searchParams.get('k')||ciastka(req).zk));
// adres gracza: ostatni wpis X-Forwarded-For dopisuje nasze proxy, wcześniejsze może wymyślić przeglądarka. IPv6 liczymy całą siecią /64, bo tyle dostaje jedno łącze
const adres=req=>{const a=String(req.headers['x-forwarded-for']||req.socket.remoteAddress||'').split(',').pop().trim().replace(/^::ffff:(?=\d+\.)/i,'');if(!a.includes(':'))return a;
 const[l,p='']=a.toLowerCase().split('::'),L=l?l.split(':'):[],P=p?p.split(':'):[];return[...L,...Array(Math.max(0,8-L.length-P.length)).fill('0'),...P].slice(0,4).map(x=>x.replace(/^0+(?=.)/,'')).join(':')};
const OPINIE=new Map(); // ile opinii z jednego adresu w ostatniej godzinie
function opinia(req,uid,b){const ip=adres(req),t=Date.now(),L=(OPINIE.get(ip)||[]).filter(x=>t-x<3600e3);
 const tekst=String(b.tekst||'').trim().slice(0,3000);if(tekst.length<5)return{blad:'Napisz choć kilka słów.'};if(L.length>=10)return{blad:'Za dużo opinii naraz. Spróbuj za godzinę.'};
 const f=path.join(DANE,'opinie.jsonl');try{if(fs.statSync(f).size>20e6)return{blad:'Skrzynka jest pełna.'}}catch(e){}
 L.push(t);OPINIE.set(ip,L);const k=uid&&KONTA[uid];
 fs.appendFileSync(f,JSON.stringify({kiedy:new Date().toISOString(),nick:k?k.nick:null,zap:zaproszenia()[kodZ(req.headers['x-zaproszenie'])]||null,rodzaj:String(b.rodzaj||'').slice(0,20),tekst,gdzie:String(b.gdzie||'').slice(0,300),ua:String(req.headers['user-agent']||'').slice(0,160)})+'\n',{mode:0o600});return{ok:true}}
const hmac=s=>crypto.createHmac('sha256',CFG.sekret).update(s).digest('hex');
const ciastka=req=>Object.fromEntries((req.headers.cookie||'').split(';').map(x=>x.trim().split('=')).filter(x=>x[0]));
const kto=req=>{const h=req.headers.authorization||'';const s=SESJE[h.startsWith('Bearer ')?h.slice(7):ciastka(req).ss];if(!s||!(s.do>Date.now())||!KONTA[s.uid])return null;if(s.do-Date.now()<80*864e5){s.do=Date.now()+90*864e5;brudne=true}return s.uid}; // kto gra, tego sesja się przedłuża
// nick: litery łacińskie (także polskie), cyfry, spacja, - i _. Zajętość sprawdzamy bez wielkości liter, ogonków i odstępów, żeby nikt nie udawał kogoś innego
const nickCzysty=x=>String(x||'').normalize('NFKC').replace(/[^\p{Script=Latin}0-9 _-]/gu,'').replace(/ +/g,' ').trim().slice(0,20).trim();
const nickKlucz=n=>n.normalize('NFD').replace(/[^\p{Script=Latin}0-9]/gu,'').toLowerCase().replace(/ł/g,'l');
function konto(uid,nick){if(!KONTA[uid]){let n=(nick||'Poseł').slice(0,20),k=1;const zajete=new Set(Object.values(KONTA).map(x=>nickKlucz(x.nick)));while(zajete.has(nickKlucz(k>1?n+k:n)))k++;
  KONTA[uid]={nick:k>1?n+k:n,r:EKO.start,w:0,l:0,d:0,diety:EKO.paczka,mandat:0,karty:[],od:Date.now()};brudne=true}return KONTA[uid]}
function sesja(uid){const t=token();SESJE[t]={uid,do:Date.now()+90*864e5};brudne=true;return t}
// strony, z których wolno grać na tym serwerze (i na które wraca logowanie)
const FRONTY=()=>[CFG.baza,...(CFG.fronty||[])].filter(Boolean);
const powrot=z=>{const F=FRONTY();if(!F.length)try{const a=new URL(z);return a.pathname.replace(/^\/+/,'/')+a.search}catch(e){return'/'} // bez „baza” w configu (lokalnie) wracamy na ten sam serwer
 return z&&F.some(f=>z===f||z.startsWith(f.replace(/\/$/,'')+'/')||z.startsWith(f+'?'))?z:(F[0]||'')+'/'};
const wroc=(res,req,t)=>{const z=powrot(decodeURIComponent(ciastka(req).zp||''));res.writeHead(302,{Location:z+'#ss='+t});res.end()};
const publiczne=(uid,k)=>({nick:k.nick,r:Math.round(k.r),ranga:ranga(k),ri:rangaI(k),gw:wRandze(k),gwMax:GW,w:k.w,l:k.l});
function ranking(){return Object.entries(KONTA).filter(([,k])=>k.w+k.l+k.d>0).sort((a,b)=>gwiazdki(b[1])-gwiazdki(a[1])||b[1].r-a[1].r).slice(0,50).map(([u,k],i)=>({m:i+1,...publiczne(u,k)}))}
// odcisk kolekcji: każda odebrana nagroda go zmienia, więc drugi klik i nieaktualna karta przeglądarki nie odbiorą następnej
const stanK=k=>`${k.karty.length}.${k.ks||0}`,nieakt=(uid,b)=>b.stan!=null&&b.stan!==stanK(KONTA[uid])?{blad:'Ta nagroda jest już odebrana. Konto odświeżone.',stary:true,ja:ja(uid)}:null;
function ja(uid){const k=KONTA[uid];const brak=PULA.filter(d=>!k.karty.includes(d.id));
 return{...publiczne(uid,k),bw:k.bw||0,bl:k.bl||0,stan:stanK(k),test:testuje(uid),testOk:!!TESTOK(),rangi:RANGI,bezStrat:BEZSTRAT,diety:k.diety,mandat:k.mandat,tyg:tygJest(k),karty:k.karty,doPaczek:brak.length,pula:PULA.length,legendy:LEG.filter(d=>!k.karty.includes(d.id)).map(d=>d.id),kad:kadStan(k),bot:{...botDzis(k)},eko:{para:PARA.nagrody,minMecz:MINMIN,minKart:MINKART,bot:EKO.bot,paczka:EKO.paczka,wPaczce:EKO.wPaczce,mandatLegenda:EKO.mandatLegenda,mandatMecz:EKO.mandatMecz,mandatWygrana:EKO.mandatWygrana,mecz:EKO.mecz,wygrana:EKO.wygrana,szanse:EKO.szanse}}}
function paczka(uid){const k=KONTA[uid];if(k.diety<EKO.paczka)return{blad:'Za mało diet.'};if(!PULA.some(d=>!k.karty.includes(d.id))){if(LEG.every(d=>k.karty.includes(d.id)))return{blad:'Masz już wszystkie karty.'};k.diety-=EKO.paczka;k.mandat+=KAD.male;brudne=true;return{info:`Ultralegenda +${KAD.male}`,ja:ja(uid)}}
 k.diety-=EKO.paczka;const out=losuj(k);brudne=true;return{karty:out,ja:ja(uid)}}
function losuj(k){let brak=PULA.filter(d=>!k.karty.includes(d.id));const out=[];
 for(let n=0;n<EKO.wPaczce&&brak.length;n++){const R=Object.entries(EKO.szanse).filter(([r])=>brak.some(d=>d.rar===r));let los=crypto.randomInt(R.reduce((a,x)=>a+x[1],0)),rar=R[0][0];for(const[r,w]of R){if(los<w){rar=r;break}los-=w}
  const P=brak.filter(d=>d.rar===rar),d=P[crypto.randomInt(P.length)];k.karty.push(d.id);out.push(d.id);brak=brak.filter(x=>x!==d)}
 return out}
function wezLegende(uid,id){const k=KONTA[uid],d=LEG.find(x=>x.id===id);if(!d)return{blad:'Nie ma takiej legendy.'};if(k.karty.includes(id))return{blad:'Tę legendę już masz.'};if(k.mandat<EKO.mandatLegenda)return{blad:'Za mało punktów legendy.'};
 k.mandat-=EKO.mandatLegenda;const dost=[id,...ZEST.filter(z=>z.leg===d.i).map(z=>z.id)];for(const x of dost)if(!k.karty.includes(x))k.karty.push(x);brudne=true;return{karty:dost,ja:ja(uid)}}
// ultralegenda tygodnia: raz w tygodniu (od poniedziałku) losowa z tych, których konto jeszcze nie ma, za darmo i ponad inne nagrody
const tygJest=k=>k.tyg!==tydzien()&&LEG.some(d=>!k.karty.includes(d.id));
function tygodniowa(uid){const k=KONTA[uid],P=LEG.filter(d=>!k.karty.includes(d.id));if(!P.length)return{blad:'Masz już wszystkie ultralegendy.'};if(!tygJest(k))return{blad:'Ultralegenda na ten tydzień jest już odebrana. Następna w poniedziałek.',ja:ja(uid)};
 k.tyg=tydzien();const d=P[crypto.randomInt(P.length)],dost=[d.id,...ZEST.filter(z=>z.leg===d.i).map(z=>z.id)];for(const x of dost)if(!k.karty.includes(x))k.karty.push(x);brudne=true;return{karty:dost,ja:ja(uid)}}
// kadencja: co dokładnie da krok n temu kontu (gdy nie ma już czego dać, nagroda zamienia się na diety albo punkty do legendy)
const RZAD={rare:['rare','epic','legendary'],epic:['epic','legendary','rare'],leg:['legendary']};
function kadKrok(k,n){const typ=KAD.typ(n),brak=PULA.filter(d=>!k.karty.includes(d.id));
 if(typ==='klucz'){const kl=[...MALE].filter(c=>LEG.some(d=>d.c===c)&&!LEG.some(d=>d.c===c&&k.karty.includes(d.id)));return kl.length?{typ,kluby:kl}:{typ:'mandat',ile:KAD.mandat}}
 if(typ==='paczka')return brak.length?{typ}:{typ:'mandat',ile:KAD.male};
 if(typ==='diety')return{typ:'mandat',ile:KAD.male};
 for(const r of RZAD[typ]){const P=brak.filter(d=>d.rar===r);if(P.length)return{typ:'wybor',rar:r,karty:P.map(d=>d.id)}}
 return{typ:'mandat',ile:typ==='leg'?KAD.mandat:KAD.male}}
function kadStan(k){const s=k.ks||0,p=k.kp||0,n=s+1;return{p,s,n,od:kadProg(s),do:kadProg(n),gotowe:p>=kadProg(n),teraz:kadKrok(k,n),plan:Array.from({length:8},(_,i)=>{const x=kadKrok(k,n+i);return{n:n+i,typ:x.typ==='wybor'?(x.rar==='legendary'?'leg':x.rar):x.typ,ile:x.ile,do:kadProg(n+i)}}),pkt:KAD.pkt}}
function kadOdbierz(uid,wybor){const k=KONTA[uid],n=(k.ks||0)+1;if((k.kp||0)<kadProg(n))return{blad:'To posiedzenie jeszcze trwa. Brakuje punktów.'};const x=kadKrok(k,n);let karty=[],info='';
 if(x.typ==='paczka')karty=losuj(k);
 else if(x.typ==='diety'){k.diety+=x.ile;info=`+${x.ile} diet`}
 else if(x.typ==='mandat'){k.mandat+=x.ile;info=`Ultralegenda +${x.ile}`}
 else if(x.typ==='wybor'){const id=x.karty.find(q=>String(q)===wybor);if(id==null)return{blad:'Wybierz kartę.'};k.karty.push(id);karty=[id]}
 else if(x.typ==='klucz'){if(!x.kluby.includes(wybor))return{blad:'Wybierz klub.'};for(const d of LEG.filter(d=>d.c===wybor))for(const id of[d.id,...ZEST.filter(z=>z.leg===d.i).map(z=>z.id)])if(!k.karty.includes(id)){k.karty.push(id);karty.push(id)}}
 k.ks=n;brudne=true;return{karty:karty.length?karty:undefined,info,ja:ja(uid)}}
// tryb testowy: przełącznik na koncie odblokowuje wszystkie karty; domyślnie dostępny, póki trwają zamknięte testy (albo gdy config ma "test_karty": true)
const TESTOK=()=>CFG.test_karty??!!CFG.biala_lista;
const testuje=uid=>!!(uid&&KONTA[uid]&&KONTA[uid].test&&TESTOK());
const maKlub=(uid,c)=>!MALE.has(c)||testuje(uid)||!!(uid&&LEG.some(d=>d.c===c&&KONTA[uid].karty.includes(d.id)));
const maKarty=(uid,t)=>testuje(uid)?null:typeof t==='string'?(maKlub(uid,t)?null:{n:'ultralegenda tego klubu. Jego gotową talię odblokujesz na 2. posiedzeniu Kadencji'}):(t.ids.map(i=>G.D[i]).find(d=>DOZDOBYCIA.has(d.id)&&!(uid&&KONTA[uid].karty.includes(d.id)))||null);
// rozliczenie meczu: raz, gdy jest wynik albo ktoś wyszedł po pierwszym głosowaniu
// dziennik meczów: jedna linia na mecz, czyta go serwer/deploy/porzucenia.sh (wzorce wychodzenia z meczów z tym samym rywalem)
const DZIENNIK=path.join(DANE,'mecze.jsonl');
function dziennik(m,zwyc){try{if(fs.existsSync(DZIENNIK)&&fs.statSync(DZIENNIK).size>50e6)return;const S=m.S,U=m.uid||{};
  fs.appendFileSync(DZIENNIK,JSON.stringify({kiedy:new Date().toISOString(),tryb:m.bot?'bot':m.rank?'rank':m.szuka?'tow':'stol',p:U.p||null,o:U.o||null,zwyc:zwyc||null,
   powod:m.bezczynny||m.powod==='bezruch'?'bezczynnosc':m.powod==='brak'?'rozlaczenie':m.porzucil?'wyjscie':'wynik',porzucil:m.bezczynny?null:m.porzucil||null,runda:S.round||0,glosowan:(S.results||[]).length,min:Math.round((Date.now()-(m.t0||m.ts))/6e4)})+'\n',{mode:0o600})}catch(e){console.error('dziennik',e)}}
// Mecz z człowiekiem: nagrodę dostaje każdy, kto naprawdę zagrał (mecz od 3 minut, co najmniej jedno głosowanie i 3 własne karty), za 6 meczów dziennie
// z tym samym rywalem; goście bez konta liczą się razem jako jeden rywal. Do rankingu liczą się 3 mecze dziennie z tym samym rywalem, a kolejne są towarzyskie.
// Gdy rywal odpadnie przed pierwszym głosowaniem, zostający nie zyskuje gwiazdki ani rankingu.
const PARA={nagrody:6,rank:3},MINMIN=+(process.env.MIN_MECZ??3),MINKART=3;
const paraDzis=(uid,ryw)=>{const k=KONTA[uid];if(!k.pary||k.pary.d!==dzis())k.pary={d:dzis(),x:{}};return k.pary.x[ryw||'gosc']??={n:0,r:0}};
const doRangi=m=>!!(m.szuka&&m.uid.p&&m.uid.o&&KONTA[m.uid.p]&&KONTA[m.uid.o]&&!testuje(m.uid.p)&&!testuje(m.uid.o));
const rankLimit=m=>doRangi(m)&&paraDzis(m.uid.p,m.uid.o).r>=PARA.rank;
function bezNagrody(m,s,uid,ryw,grane){if(!grane)return'Mecz skończył się przed pierwszym głosowaniem. Bez nagrody.';
 if(Date.now()-(m.t0||0)<MINMIN*6e4||m.zagr&&m.zagr[s]<MINKART)return`Bez diet i punktów: dostaje się je za mecz od ${MINMIN} minut, w którym zagrasz co najmniej ${MINKART} karty.`;
 if(paraDzis(uid,ryw).n>=PARA.nagrody)return ryw?`Bez diet i punktów: z tym samym rywalem nagrody są za ${PARA.nagrody} meczów dziennie.`:`Bez diet i punktów: z gośćmi bez konta nagrody są za ${PARA.nagrody} meczów dziennie. Zalogowany znajomy ma osobny limit.`;
 return''}
// wynik idzie na dysk od razu, razem z listą meczów bez tego jednego: po awarii ani się nie cofnie, ani nie policzy drugi raz
function rozlicz(m,zwyc){if(m.rozl||!m.S)return;rozlicz0(m,zwyc);zapisz();zapiszMecze()}
function rozlicz0(m,zwyc){m.rozl=true;dziennik(m,zwyc);
 if(m.bot){const k=KONTA[m.uid.p];if(!k||!m.S.over)return;const E=EKO.bot[m.bot],b=botDzis(k),win=zwyc==='p';
  const gral=win||!m.zagr||m.zagr.p>=MINKART; // przegrana płaci tylko temu, kto naprawdę grał
  const diety=!gral?0:Math.max(0,Math.min(win?E.wygrana:E.przegrana,EKO.bot.tydzDiety-b.diety)),mandat=Math.max(0,Math.min(win?E.mandat:0,EKO.bot.tydzMandat-b.mandat));
  const kad=!gral?0:Math.max(0,Math.min(!win||m.bot==='zaspany'?KAD.pkt.bot:m.bot==='trudny'?KAD.pkt.botTrudny:KAD.pkt.botWygrana,KAD.pkt.botTydz-(b.kad||0)));b.kad=(b.kad||0)+kad;k.kp=(k.kp||0)+kad;
   b.diety+=diety;b.mandat+=mandat;k.diety+=diety;k.mandat+=mandat;k.bw=(k.bw||0)+(win?1:0);k.bl=(k.bl||0)+(win?0:1);brudne=true;
   wyslij(m,'p',{nagroda:{diety,mandat,kad,bot:true,limit:b.diety>=EKO.bot.tydzDiety,bez:gral?'':`Bez nagrody: za przegraną dostajesz ją, gdy zagrasz co najmniej ${MINKART} karty.`}});return}const U=m.uid||{},grane=m.S.results&&m.S.results.length>0;
 const a=U.p&&KONTA[U.p],b=U.o&&KONTA[U.o];let dr={p:0,o:0};
 if(m.rank&&a&&b&&(zwyc==='p'||zwyc==='o')){const ea=1/(1+10**((b.r-a.r)/400)),sa=zwyc==='p'?1:0;dr.p=EKO.K*(sa-ea);dr.o=-dr.p;if(!grane)dr[zwyc]=0;a.r+=dr.p;b.r+=dr.o}
 for(const s of['p','o']){const k=U[s]&&KONTA[U[s]];if(!k)continue;const win=zwyc===s,rem=zwyc!=='p'&&zwyc!=='o';let gz={d:0,awans:false};const ryw=U[s==='p'?'o':'p'],para=paraDzis(U[s],ryw&&KONTA[ryw]?ryw:null),bez=bezNagrody(m,s,U[s],ryw&&KONTA[ryw]?ryw:null,grane),placi=!bez,rank=!!m.rank&&(grane||!win);if(m.rank)para.r++;if(placi)para.n++;if(rank){if(win)k.w++;else if(rem)k.d++;else k.l++;if(!rem)gz=gwZmiana(k,win)}
  const diety=placi?EKO.mecz+(win?EKO.wygrana:0):0,mandat=placi?EKO.mandatMecz+(win?EKO.mandatWygrana:0):0;const kad=placi?(win?KAD.pkt.wygrana:KAD.pkt.przegrana):0;k.kp=(k.kp||0)+kad;k.diety+=diety;k.mandat+=mandat;
   wyslij(m,s,{nagroda:{diety,mandat,kad,r:Math.round(dr[s]),ranga:ranga(k),gw:gz.d,awans:gz.awans,st:wRandze(k),gwMax:GW,szczyt:rangaI(k)===RANGI.length-1,rank,bez}})}
 brudne=true}
const KOLEJKA=[]; // mecze rankingowe czekające na drugiego gracza
// zamiana stron: gość jest na serwerze „o”, ale gra liczy i rysuje wszystko z miejsca „p”
const NIE=new Set(['k','t','s','n','g','eff','kind','msg','pk','screen','label']);
function swap(x,key){if(Array.isArray(x))return x.map(v=>swap(v,key));
 if(x&&typeof x==='object'){const o={};for(const k in x)o[k]=swap(x[k],k);if('p'in x&&'o'in x){const t=o.p;o.p=o.o;o.o=t}return o}
 if((x==='p'||x==='o')&&!NIE.has(key))return x==='p'?'o':'p';return x}
const RUCH=new Map(),LIMIT_MIN=+(process.env.LIMIT_MIN||300),LIMIT_STOLOW=+(process.env.LIMIT_STOLOW||1000); // żądania POST na minutę z jednego adresu; stoły naraz na całym serwerze
// stoły z ludźmi naraz: z jednego konta i (goście bez konta) z jednego adresu. Adres bywa wspólny dla wielu osób: akademik, sieć komórkowa, więc ma więcej miejsca
const STOLY={konto:3,adres:12,...JSON.parse(process.env.STOLY||'{}')};
const zajmuje=(m,s,uid,ip)=>!m.bot&&!!m.tok[s]&&!(m.S&&m.S.over&&!m.es[s])&&(uid?m.uid[s]===uid:!m.uid[s]&&!!m.ip&&m.ip[s]===ip);
// '' gdy wolno usiąść do kolejnego stołu. Najpierw znikają własne stoły, przy których nikt nie czeka
function zaDuzo(uid,ip){const max=uid?STOLY.konto:STOLY.adres,moje=()=>[...M.values()].filter(m=>zajmuje(m,'p',uid,ip)||zajmuje(m,'o',uid,ip));let L=moje();
 for(const m of L.filter(m=>!m.S&&!m.es.p).sort((a,b)=>a.ts-b.ts)){if(L.length<max)break;usun(m);L=moje()}
 return L.length<max?'':uid?`Masz już ${max} otwarte stoły. Dokończ albo zamknij któryś z nich.`:'Z tego adresu gra już za dużo gości naraz. Zaloguj się albo spróbuj za chwilę.'}
const M=new Map(),T=new Map(); // mecze wg kodu, gracze wg tokenu
const kod=()=>{const A='ABCDEFGHJKLMNPRSTUWXYZ23456789';let k;do{k=Array.from({length:5},()=>A[crypto.randomInt(A.length)]).join('')}while(M.has(k));return k};
const mainT=t=>typeof t.main==='string'&&t.main?t.main.slice(0,30):'';
// '' gdy talia jest dobra, inaczej dokładny powód dla gracza
function taliaBlad(t){if(typeof t==='string')return DECKS.has(t)?'':'Nie ma takiej talii.';
 if(!t||!Array.isArray(t.ids)||t.ids.length>60)return'Nie udało się odczytać talii.';
 if(t.w!==G.graWer()||!t.ids.every(i=>Number.isInteger(i)&&G.D[i]))return'Gra została zaktualizowana. Odśwież stronę i spróbuj jeszcze raz.';
 if(mainT(t)&&!DECKS.has(mainT(t))&&!G.D.some(d=>d.c===mainT(t)))return'Nie ma takiego klubu.';
 return G.deckBledy(t.ids,mainT(t)||undefined).map(b=>b.s).join(' ')}
const talia=t=>taliaBlad(t)?null:typeof t==='string'?t:{ids:[...t.ids],n:String(t.n||'Talia').slice(0,40),main:mainT(t)};
// Terlecki na sali: tura trwa G.CZAS sekund (plus chwila na animacje), potem serwer kończy ją sam
const NA_ANIMACJE=3500;
function zegarStop(m,kto,tura,ms){m.zt.h=setTimeout(()=>{if(M.get(m.kod)!==m||!m.S||m.S.screen!=='play'||m.S.turn!==tura||!m.zt||m.zt.tura!==tura)return;
  if(!(m.bot&&kto==='o'))return ruch(m,kto,'endTurn',['czas']);
  if(m.S.lic){m.zt.end+=500;return zegarStop(m,kto,tura,500)} // komputer nie traci czasu, gdy licytację rozstrzyga gracz
  if(m.prz===tura)return;clearTimeout(m.bt);m.bt=null;m.bn=0;wGrze(m,'p',S=>{G.czasMinal();G.endTurn()})},ms);m.zt.h.unref()}
function zegar(m){const S=m.S,jest=S&&S.screen==='play'&&!S.over&&['p','o'].some(o=>S.board[o].some(u=>!u.sil&&G.D[u.d].star==='terlecki'));
 if(!jest){if(m.zt){clearTimeout(m.zt.h);m.zt=null}return null}
 if(!m.zt||m.zt.tura!==S.turn){if(m.zt)clearTimeout(m.zt.h);const kto=S.cur,tura=S.turn,ms=G.CZAS*1000+NA_ANIMACJE;m.zt={tura,end:Date.now()+ms,h:null};
  zegarStop(m,kto,tura,ms+400)}
 return Math.max(0,m.zt.end-Date.now())}
// ---------- obecność i czas w meczu z człowiekiem ----------
// W sekundach. brak: tyle czekamy na rozłączonego, potem przegrywa (przed pierwszą turą meczu z wyszukiwania brak0 i bez wyniku).
// mull: wybór kart, potem zostaje ręka, jaka jest. tura: potem kończy się sama, a druga z rzędu bez żadnego ruchu to przegrana.
// lic: licytacja albo inwestycja, potem oferta 0. glos: wynik głosowania, odkąd pierwszy gracz kliknął dalej. pusto: przy stole nie ma nikogo, potem koniec bez wyniku.
const CZASY={brak:90,brak0:30,mull:90,tura:180,lic:45,glos:20,pusto:600,...JSON.parse(process.env.CZASY||'{}')};
const drugi=s=>s==='p'?'o':'p';
function limit(m){const S=m.S;if(m.bot||!S||S.over||m.rozl){m.lim=null;return null}
 const co=S.screen==='mull'?'mull':S.screen==='vote'?(m.ack.p||m.ack.o?'glos':''):S.screen==='play'?(S.lic?'lic':'tura'):'',k=co+S.turn;
 if(!co){m.lim=null;return null}if(!m.lim||m.lim.k!==k)m.lim={k,co,end:Date.now()+CZASY[co]*1000};return m.lim}
// zegar nieobecności biegnie tylko wtedy, gdy ktoś na nieobecnego czeka
function obecnosc(m){const p=!!m.es.p,o=!!m.es.o;if(m.bot||!m.S||m.S.over||m.rozl||p===o){m.brak=null;return null}
 const s=p?'o':'p';if(!m.brak||m.brak.s!==s)m.brak={s,end:Date.now()+(m.szuka&&m.S.screen==='mull'?CZASY.brak0:CZASY.brak)*1000};return m.brak}
const zostalo=x=>x?Math.max(0,x.end-Date.now()):null;
function zamknijPusty(m){for(const s of['p','o'])if(m.tok[s])PO.set(m.tok[s],{ts:Date.now(),txt:'Obaj gracze wyszli z sali na dłużej, więc mecz skończył się bez wyniku.'});m.bezczynny=true;m.rozl=true;dziennik(m,null);usun(m)}
function pilnuj(){for(const m of[...M.values()])if(!m.bot&&m.S&&!m.S.over&&!m.rozl)try{
 const b=obecnosc(m),t=Date.now();if(!m.es.p&&!m.es.o){m.lim=null;m.pusto??=t;if(t-m.pusto>CZASY.pusto*1000)zamknijPusty(m);continue}m.pusto=null;
 if(b&&t>=b.end){koniec(m,b.s,'brak');continue}
 const L=limit(m);if(!L||t<L.end)continue;m.lim=null;
 if(L.co==='mull'){for(const s of['p','o'])if(!m.got[s])ruch(m,s,'mull',[[]])}
 else if(L.co==='glos')dalej(m);
 else if(L.co==='lic'){if(m.S.lic.pal)wGrze(m,m.S.lic.by,()=>{G.inwestuj('p',0)});else licKoniec(m)}
 else{const s=m.S.cur;m.leni=m.leni||{p:0,o:0};m.leni[s]=m.ruszyl&&m.ruszyl[s]===m.S.turn?0:m.leni[s]+1;
  if(m.leni[s]>=2){koniec(m,s,'bezruch');continue}
  const e=ruch(m,s,'endTurn',[]);if(e){console.error('koniec tury po czasie',e);continue}
  wyslij(m,s,{info:'Czas minął, twoja tura się skończyła.'+(m.leni[s]?' Druga taka tura z rzędu, bez żadnego ruchu, to przegrana.':'')});wyslij(m,drugi(s),{info:'Rywalowi skończył się czas na turę.'})}
 }catch(e){console.error('pilnuj',e)}}
setInterval(pilnuj,1000);
function widok(m,side,fx,anim){const czas=zegar(m);const st=side==='p'?structuredClone(m.S):swap(m.S);
 st.hand.o=st.hand.o.map(()=>-1);st.deck.o=st.deck.o.map(()=>-1);st.deck.p=st.deck.p.slice().sort((a,b)=>a-b);st.sec.o=st.sec.o.map(()=>'?');if(st.hist)st.hist=st.hist.map(h=>h.o==='o'&&h.d!=null&&G.D[h.d]&&G.D[h.d].sec?{o:'o',d:null,s:'Utajnione'}:h);if(st.cdisc)st.cdisc.o={};if(st.skal)st.skal.o={};
 st.czas=czas;st.spec=null;st.mull=[];delete st.logo;if(st.cur!=='p'||st.screen!=='play')st.tm=null;st.sel=null;st.log=m.log[side].slice(0,40);
 if(anim&&st.screen==='vote')st.screen='voteanim';else if(st.screen==='vote'&&st.over)st.screen='over'; // ostatniego głosowania nikt nie musi potwierdzać
 const lm=limit(m);
 const czekam=m.S.screen==='mull'&&m.got[side]?'mull':(m.S.screen==='vote'||m.S.screen==='over')&&m.ack[side]&&m.S.screen==='vote'?'vote':'';
 if(m.S.screen==='mull'&&m.got[side])st.screen='mull';
 fx=(fx||[]).filter(e=>!(e&&e.t==='rosnie'&&e.o!=='p')); // rosnącą kartę z ręki albo talii widzi tylko jej właściciel
 const of=m.oferty||{},lic=!m.bot&&m.S.lic&&!m.S.lic.pal; // kto już dał ofertę, bez kwoty
 return{s:st,fx:fx||[],czekam,...(lic?{oferta:{ja:of[side]!=null,rywal:of[drugi(side)]!=null}}:{}),rywal:!!m.es[drugi(side)],limit:lm?{co:lm.co,ms:zostalo(lm)}:null,brak:zostalo(obecnosc(m))}}
function wyslij(m,side,o){const r=m.es[side];if(r)r.write('data: '+JSON.stringify(o)+'\n\n')}
// to samo zdanie w Przebiegu rywala, ale bez nazw kart, których rywal nie ma prawa znać
const dlaRywala=l=>l.replace(/^Utajnione: .* czeka w ukryciu\.$/,'Utajnione czeka w ukryciu.').replace(/^(Grant na badania|Czarna skrzynka): .*?( na rękę\.| za 0 kapitału\.)$/,'$1: wniosek formalny$2').replace(/^Marszałek: „.*” na rękę\.$/,'Marszałek: formuła na rękę.').replace(/^(.+): .+ trafia na rękę\.$/,'$1: legenda na rękę.');
// animacje z miejsca rywala: podpisy kart z drugiej strony, Utajnione bez nazwy, bez cudzego dobierania; zagr: karta, którą gracz właśnie zagrał z ręki
const ETYK={'Zgłaszasz wniosek formalny':'Rywal zgłasza wniosek formalny','Zagrywasz kartę dodatkową':'Rywal zagrywa kartę dodatkową','Twoje utajnione':'Utajnione rywala','Znajdujesz Celę':'Rywal znajduje Celę','Pełna ręka: karta przepada':'Rywal ma pełną rękę: karta przepada'};
for(const[a,b]of Object.entries(ETYK))ETYK[b]=a;
function fxRywala(fx,zagr){const L=swap(fx.filter(e=>e.t!=='draw')).map(e=>e.t!=='card'?e:e.label==='Utajnione'?{t:'sec'}:ETYK[e.label]?{...e,label:ETYK[e.label],ms:/^(Zgłaszasz|Zagrywasz kartę)/.test(e.label)?1700:e.ms}:e);
 if(zagr!=null&&!G.D[zagr].spell){const k=L.findIndex(e=>e.t==='play'||e.t==='legenda');if(k>=0&&L[k].t==='play')L.splice(k,0,{t:'card',d:zagr,label:'Rywal zagrywa',ms:1500})}
 return L}
function rozeslij(m,fxP,fxO,anim){m.ts=Date.now();if(m.bot)m.czFx=m.ts+G.czasFx(fxP,m.S.cur==='o'?G.tempoP(m.tempo)[2]:1);wyslij(m,'p',widok(m,'p',fxP,anim));wyslij(m,'o',widok(m,'o',fxO,anim))}
// wykonaj coś w grze z miejsca gracza `side`; zwraca błąd albo null
function wGrze(m,side,f,bot){const przed=m.S,st=side==='p'?structuredClone(m.S):swap(m.S);st.log=[];m.zagr0=null;G.setS(st);G.takeFx();let blad=null;
 try{blad=f(G.S)||null}catch(e){console.error('błąd ruchu',e);G.setS(null);m.S=przed;return'Ten ruch się nie udał.'}
 const po=G.S,fx=G.takeFx(),nowe=po.log.slice().reverse(),nowe2=(po.logo||[]).slice().reverse();G.setS(null);
 if(typeof blad==='string'){m.S=przed;return blad}
 nowe.forEach((l,i)=>{m.log[side].unshift(l);if(!m.bot)m.log[side==='p'?'o':'p'].unshift(dlaRywala(nowe2[i]??l))});
 po.log=[];po.logo=[];m.S=side==='p'?po:swap(po);const anim=m.S.screen==='voteanim';if(anim)m.S.screen='vote';if(m.S.screen==='vote'||m.S.screen==='over')m.ack={p:false,o:false};
 const zagr=m.zagr0;m.zagr0=null;if(zagr!=null&&m.zagr)m.zagr[side]++;{const fr=m.bot?[]:fxRywala(fx,zagr);rozeslij(m,side==='p'?fx:fr,side==='p'?fr:fx,anim)}if(m.S.over)rozlicz(m,m.S.over);if(m.bot)botPobudka(m);return null}
// komputer gra po stronie „o” na serwerze: po jednym ruchu naraz, z przerwą, żeby strona zdążyła pokazać animacje
function botPobudka(m){if(m.bt||M.get(m.kod)!==m||!m.S||m.S.over)return;
 if(m.S.screen==='vote'){m.ack.o=true;return}
 if(m.S.screen!=='play'||m.S.cur!=='o'||m.S.lic)return;
 m.bt=setTimeout(()=>{m.bt=null;if(M.get(m.kod)!==m||!m.S||m.S.screen!=='play'||m.S.cur!=='o'||m.S.lic)return;
  G.setSkill(1,G.POZIOMY[m.bot][1]);G.setPatrzy(false,m.bot==='trudny');wGrze(m,'p',S=>{if((m.bn=(m.bn||0)+1)>60||!G.aiAct('o')){m.bn=0;G.endTurn()}});G.setSkill(1,1);G.setPatrzy(false,false)},m.prz===m.S.turn?0:Math.max(m.bn?G.tempoP(m.tempo)[1]:700,(m.czFx||0)-Date.now()+G.tempoP(m.tempo)[0]))} // tak samo jak w meczu liczonym w przeglądarce (aiTurn)
function ruch(m,side,a,args){args=Array.isArray(args)?args:[];const S0=m.S,moja=S0.cur===side&&S0.screen==='play';
 if(a==='mull'){if(S0.screen!=='mull'||m.got[side])return'Karty już wybrane.';const idx=[...new Set((args[0]||[]).filter(Number.isInteger))];
  const e=wGrzeCicho(m,side,S=>{const h=S.hand.p;if(idx.some(k=>k<0||k>=h.length))return'Zły wybór kart.';const back=idx.map(k=>h[k]);S.hand.p=h.filter((_,k)=>!idx.includes(k));S.deck.p.push(...back);G.shuf(S.deck.p);for(let k=0;k<back.length;k++)G.draw('p')});
  if(e)return e;m.got[side]=true;if(m.got.p&&m.got.o)return wGrze(m,'p',S=>{G.giveCoin();S.screen='play';G.startTurn(S.first)});rozeslij(m);return null}
 // mecz z komputerem: tempo jego ruchów i „Przewiń”, czyli reszta jego tury bez czekania
 if(a==='tempo'){if(m.bot)m.tempo=args[0]===2?2:1;return null}
 if(a==='przewin'){if(m.bot&&S0.screen==='play'&&S0.cur==='o'&&m.prz!==S0.turn){m.prz=S0.turn;clearTimeout(m.bt);m.bt=null;botPobudka(m)}return null}
 if(a==='closeVote'){if(S0.screen!=='vote'&&S0.screen!=='over')return null;if(S0.screen==='over')return null;m.ack[side]=true;
  if(m.bot)m.ack.o=true;if(m.ack.p&&m.ack.o)return dalej(m);rozeslij(m);return null}
 // licytacja: w meczu z człowiekiem licytują obaj, także poza swoją turą; kto nie zdąży (CZASY.lic), daje 0
 if(a==='bid'&&S0.screen==='play'&&S0.lic){const n=Math.max(0,Math.min(5,S0.max[side]+(S0.max[side]<10?1:0)+S0.bonus[side],args[0]|0));
  if(S0.lic.pal){if(S0.lic.by!==side)return'To nie twoja inwestycja.';return wGrze(m,side,S=>{G.inwestuj('p',n)})}
  if(m.bot)return wGrze(m,'p',S=>{G.rozstrzygnij(S.lic.by,n,G.ofertaAI('o'))});
  m.oferty=m.oferty||{};if(m.oferty[side]!=null)return'Oferta już złożona.';m.oferty[side]=n;if(m.oferty.p!=null&&m.oferty.o!=null)return licKoniec(m);rozeslij(m);return null}
 if(!moja)return'Teraz nie twoja tura.';
 return wGrze(m,side,S=>{const U=id=>Number.isInteger(id)?G.findU(id):null;
  if(a!=='resolveAb'&&S.tm&&S.tm.kind==='ab')S.tm=null;
  switch(a){
   case'play':{let hi=args[0];const o=args[1]||{};if(Number.isInteger(o.d)&&S.hand.p[hi]!==o.d)hi=S.hand.p.indexOf(o.d); // gracz mógł ułożyć rękę po swojemu: liczy się karta, nie miejsce
    if(!Number.isInteger(hi)||hi<0||hi>=S.hand.p.length)return'Nie ma takiej karty.';if(S.lic)return'Najpierw licytacja.';m.zagr0=S.hand.p[hi];return G.play('p',hi,{repl:Number.isInteger(o.repl)?o.repl:null,tgt:Number.isInteger(o.tgt)?o.tgt:null})}
   case'debate':{const x=U(args[0]),y=U(args[1]);if(!x||!y||!S.board.p.includes(x)||!S.board.o.includes(y))return'Zły cel.';if(!G.targets('atk','p').includes(y))return'Tego posła nie można teraz zaatakować.';return G.debate('p',x,y)}
   case'speech':{const x=U(args[0]);if(!x||!S.board.p.includes(x))return'Zły poseł.';return G.speech('p',x)}
   case'usePower':return G.usePower('p',Number.isInteger(args[0])?args[0]:undefined);
   case'resolveAb':{const tm=S.tm;if(!tm||tm.kind!=='ab'||tm.uid!==args[0]||!tm.valid.includes(args[1]))return'Zły cel.';S.tm=null;return G.resolveAb('p',U(args[0]),U(args[1]))}
   case'bid':return'Nie ma licytacji.';
   case'endTurn':S.tm=null;if(args[0]==='czas'&&m.zt&&Date.now()>=m.zt.end)G.czasMinal();if(S.lic&&!m.bot){const of=m.oferty||{},inny=side==='p'?'o':'p';m.oferty=null;if(S.lic.pal)S.lic=null;else G.rozstrzygnij(S.lic.by,of[side]??0,of[inny]??0)}G.endTurn();return null;
   default:return'Nieznany ruch.'}})}
function licKoniec(m){const of=m.oferty||{};m.oferty=null;return wGrze(m,'p',S=>{if(S.lic&&!S.lic.pal)G.rozstrzygnij(S.lic.by,of.p??0,of.o??0)})}
function wGrzeCicho(m,side,f){const st=side==='p'?structuredClone(m.S):swap(m.S);G.setS(st);let e=null;try{e=f(G.S)||null}catch(x){console.error(x);e='Ten ruch się nie udał.'}const po=G.S;G.takeFx();G.setS(null);if(!e)m.S=side==='p'?po:swap(po);return e}
function dalej(m){return wGrze(m,'p',S=>{if(S.over){S.screen='over';return}S.screen='play';G.startTurn(S.cur==='p'?'o':'p')})}
// kolejka: łączymy tylko graczy, których strumień jest otwarty, więc nikt nie trafia na kogoś, kto zamknął kartę
function paruj(m){if(!KOLEJKA.includes(m)||!m.es.p)return;const rk=x=>x&&KONTA[x]?KONTA[x].r:EKO.start,U=m.uid.p,r=rk(U);
 const x=KOLEJKA.filter(q=>q!==m&&q.es.p&&(!U||q.uid.p!==U)).sort((x,y)=>(!!x.uid.p!==!!U)-(!!y.uid.p!==!!U)||Math.abs(rk(x.uid.p)-r)-Math.abs(rk(y.uid.p)-r))[0];if(!x)return;
 for(const q of[x,m])KOLEJKA.splice(KOLEJKA.indexOf(q),1);const g=T.get(m.tok.p);M.delete(m.kod);
 x.talie.o=m.talie.p;x.tok.o=m.tok.p;x.uid.o=U;(x.ip??={}).o=m.ip&&m.ip.p||null;x.es.o=m.es.p;g.m=x;g.side='o';start(x)}
const wKolejce=(tk,uid,t,es,ip)=>({kod:kod(),szuka:true,talie:{p:t,o:null},S:null,es:{p:es||null,o:null},tok:{p:tk},uid:{p:uid},ip:{p:ip||null},ts:Date.now()});
// rewanż: ten sam stół, te same talie, gdy zgodzą się obaj
// emotka: samo hasło idzie do rywala, najwyżej jedna na 2,5 sekundy i 60 na mecz
const EMOTKI=new Set(['we','wy','br','zd','pr','gr']);
function emotka(m,s,k){if(m.bot||!m.S||m.S.over||m.S.screen!=='play'||!EMOTKI.has(k))return false;const e=((m.emo??={})[s]??={t:0,n:0}),t=Date.now();if(t-e.t<2500||e.n>=60)return false;e.t=t;e.n++;wyslij(m,drugi(s),{emo:k});return true}
function rewanz(m,s){const i=drugi(s);if(m.bot||!m.S||!m.S.over)return'Rewanż jest możliwy dopiero po meczu.';if(!m.tok[i]||!m.es[i])return'Rywala już tu nie ma.';
 if(!(T.get(m.tok[i]).v>=2))return'Rywal ma starszą wersję strony i nie może przyjąć rewanżu.';
 m.rew=m.rew||{};m.rew[s]=true;if(m.rew.p&&m.rew.o){start(m);return null}wyslij(m,s,{rewanz:'ja'});wyslij(m,i,{rewanz:'rywal'});return null}
function start(m){if(m.zt)clearTimeout(m.zt.h);Object.assign(m,{emo:null,rozl:false,porzucil:null,powod:null,rew:null,oferty:null,zt:null,lim:null,brak:null,leni:{p:0,o:0},ruszyl:{},zagr:{p:0,o:0}});if(m.szuka)m.rank=doRangi(m)&&!rankLimit(m);start0(m);
 if(m.szuka&&rankLimit(m))for(const s of['p','o'])wyslij(m,s,{info:`Ten mecz jest towarzyski: z tym samym rywalem do rankingu liczą się ${PARA.rank} mecze dziennie.`})}
function start0(m){G.setS(null);G.PODST.p=true;G.PODST.o=m.bot!=='trudny';G.newGame(m.talie.p,m.talie.o);G.PODST.p=G.PODST.o=false;const S=G.S;S.gracze={p:m.uid.p&&KONTA[m.uid.p]?publiczne(m.uid.p,KONTA[m.uid.p]):null,o:m.uid.o&&KONTA[m.uid.o]?publiczne(m.uid.o,KONTA[m.uid.o]):null};S.tryb=m.bot?'bot':m.rank?'rank':m.szuka?'tow':'stol';G.takeFx();G.setS(null);S.log=[];m.S=S;m.log={p:[],o:[]};m.got={p:false,o:!!m.bot};m.ack={p:false,o:false};m.t0=Date.now();rozeslij(m)}
// ---------- http ----------
const MIME={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.webp':'image/webp','.mp3':'audio/mpeg','.png':'image/png','.svg':'image/svg+xml','.css':'text/css','.json':'application/json','.woff2':'font/woff2','.jpg':'image/jpeg'};
let ORIGIN='*';
const json=(res,o,kod=200)=>{res.writeHead(kod,{'Content-Type':'application/json','Cache-Control':'no-store','Access-Control-Allow-Origin':ORIGIN,'Vary':'Origin'});res.end(JSON.stringify(o))};
const body=req=>new Promise((ok,no)=>{let b='';req.on('data',d=>{b+=d;if(b.length>20000){no(new Error('za duże'));req.destroy()}});req.on('end',()=>{try{ok(b?JSON.parse(b):{})}catch(e){no(e)}})});
const token=()=>crypto.randomBytes(18).toString('base64url');
// nieprzewidziany błąd: najpierw zapis kont i meczów, potem wyjście z kodem 1 (usługa ma Restart=on-failure, więc wstanie sama)
process.on('uncaughtException',e=>{console.error(e);if(e&&e.syscall==='listen')process.exit(1);try{zapisz()}catch(x){console.error(x)}try{zapiszMecze()}catch(x){console.error(x)}process.exit(1)});
http.createServer(async(req,res)=>{let u;try{u=new URL(req.url,'http://x')}catch(e){return json(res,{blad:'Zły adres.'},400)}{const og=req.headers.origin,F=FRONTY().map(f=>new URL(f).origin);ORIGIN=!F.length?'*':og&&F.includes(og)?og:F[0]}
 try{
  if(req.method==='OPTIONS'){res.writeHead(204,{'Access-Control-Allow-Origin':ORIGIN,'Vary':'Origin','Access-Control-Allow-Headers':'Content-Type, Authorization, X-Zaproszenie','Access-Control-Allow-Methods':'POST, GET','Access-Control-Max-Age':'600'});return res.end()}
  if(u.pathname==='/api/ping')return json(res,{ok:true,mecze:M.size,szuka:KOLEJKA.filter(m=>m.es.p).length,ludzie:[...M.values()].reduce((n,m)=>n+(!m.bot&&m.S&&!m.S.over?!!m.es.p+!!m.es.o:0),0),zamkniete:!!CFG.biala_lista,wstep:wpuszczony(req,u)});
  if(u.pathname.startsWith('/api/')&&!['/api/zdarzenia','/api/callback'].includes(u.pathname)&&!wpuszczony(req,u))return json(res,{blad:'Trwają zamknięte testy. Potrzebny jest kod zaproszenia.',zamkniete:true},403);
  if(u.pathname==='/api/stol'){const g=T.get(u.searchParams.get('t'));if(!g)return json(res,{blad:'Nie ma takiego stołu.',brak:true,czemu:(PO.get(u.searchParams.get('t'))||{}).txt},404);return json(res,{ok:true,gra:!!g.m.S,over:!!(g.m.S&&g.m.S.over),bot:g.m.bot||''})}
  if(u.pathname==='/api/zdarzenia'){const g=T.get(u.searchParams.get('t'));if(!g)return json(res,{blad:'Nie ma takiego stołu.'},404);const m=g.m;g.v=+u.searchParams.get('v')||1; // wersja strony: starsze karty nie znają rewanżu ani powrotu do kolejki
   res.writeHead(200,{'Content-Type':'text/event-stream','Cache-Control':'no-store, no-transform','Connection':'keep-alive','X-Accel-Buffering':'no','Access-Control-Allow-Origin':ORIGIN});res.write(': ok\n\n');
   if(m.es[g.side])try{m.es[g.side].write('data: {"przejete":true}\n\n');m.es[g.side].end()}catch(e){}m.es[g.side]=res;obecnosc(m);
   if(m.S)wyslij(m,g.side,widok(m,g.side));wyslij(m,drugi(g.side),{rywal:true});
   req.on('close',()=>{const m=g.m;if(m.es[g.side]===res){m.es[g.side]=null;wyslij(m,drugi(g.side),{rywal:false,brak:zostalo(obecnosc(m))})}});paruj(m);return}
  if(u.pathname==='/api/ja'){const uid=kto(req);return json(res,{konto:uid?ja(uid):null,ranking:ranking(),google:!!CFG.google_id,dev:!!CFG.dev_login})}
  if(u.pathname==='/api/devlogin'){if(!CFG.dev_login)return json(res,{blad:'Wyłączone.'},403);const n=nickCzysty(u.searchParams.get('nick')||'Tester')||'Tester';const uid=hmac('dev|'+n).slice(0,24);konto(uid,n);res.setHeader('Set-Cookie',`zp=${encodeURIComponent(u.searchParams.get('z')||'')}; Path=/; Max-Age=60`);req.headers.cookie=`zp=${encodeURIComponent(u.searchParams.get('z')||'')}`;return wroc(res,req,sesja(uid))}
  if(u.pathname==='/api/login'){if(!CFG.google_id)return json(res,{blad:'Logowanie przez Google nie jest jeszcze ustawione.'},503);const st=token();res.setHeader('Set-Cookie',[`zk=${kodZ(u.searchParams.get('k'))}; Path=/; HttpOnly; SameSite=Lax; Max-Age=600`,`st=${st}; Path=/; HttpOnly; SameSite=Lax; Max-Age=600`,`zp=${encodeURIComponent(u.searchParams.get('z')||'')}; Path=/; HttpOnly; SameSite=Lax; Max-Age=600`]);
   res.writeHead(302,{Location:'https://accounts.google.com/o/oauth2/v2/auth?'+new URLSearchParams({client_id:CFG.google_id,redirect_uri:CFG.google_redirect||CFG.baza+'/api/callback',response_type:'code',scope:'openid',state:'sejmstone.'+st,prompt:'select_account'})});return res.end()}
  if(u.pathname==='/api/callback'){const st=ciastka(req).st;if(!st||'sejmstone.'+st!==u.searchParams.get('state')||!u.searchParams.get('code'))return json(res,{blad:'Logowanie nie powiodło się.'},400);
   const r=await fetch('https://oauth2.googleapis.com/token',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({code:u.searchParams.get('code'),client_id:CFG.google_id,client_secret:CFG.google_secret,redirect_uri:CFG.google_redirect||CFG.baza+'/api/callback',grant_type:'authorization_code'})}).then(x=>x.json());
   let sub=null;try{sub=JSON.parse(Buffer.from(r.id_token.split('.')[1],'base64url').toString()).sub}catch(e){}if(!sub)return json(res,{blad:'Logowanie nie powiodło się.'},400);
   if(CFG.biala_lista&&!Object.hasOwn(zaproszenia(),kodZ(ciastka(req).zk)))return json(res,{blad:'Trwają zamknięte testy. Potrzebny jest kod zaproszenia.'},403);
   const uid=hmac('google|'+sub).slice(0,24);konto(uid).zap=kodZ(ciastka(req).zk)||undefined;return wroc(res,req,sesja(uid))}
  if(req.method!=='POST')return plik(u.pathname,req,res);
  {const ip=adres(req),t=Date.now(),x=RUCH.get(ip);if(!x||t-x.t>60e3)RUCH.set(ip,{t,n:1});else if(++x.n>LIMIT_MIN)return json(res,{blad:'Za dużo naraz. Odczekaj chwilę.'},429)}
  const b=await body(req);
  const UID=kto(req);
  const IP=adres(req);
  if(['/api/bot','/api/szukaj','/api/nowy'].includes(u.pathname)&&M.size>=LIMIT_STOLOW)return json(res,{blad:'Serwer jest pełny, spróbuj za chwilę.'});
  if(u.pathname==='/api/wyloguj'){const h=req.headers.authorization||'';delete SESJE[h.slice(7)];brudne=true;return json(res,{ok:true})}
  if(u.pathname==='/api/opinia')return json(res,opinia(req,UID,b));
  if(u.pathname==='/api/bot'){if(!UID)return json(res,{blad:'Mecze o nagrody są po zalogowaniu.'});const t=talia(b.talia);if(!t)return json(res,{blad:taliaBlad(b.talia)});const brak=maKarty(UID,t);if(brak)return json(res,{blad:`Nie masz jeszcze karty: ${brak.n}.`});
   for(const g of[...T.values()])if(g.m.bot&&g.m.uid.p===UID)koniec(g.m,'p');
   const poziom=Object.hasOwn(G.POZIOMY,b.poziom)?b.poziom:'latwy',inne=[...DECKS].filter(x=>x!=='mix'&&x!==t&&(poziom==='trudny'?!G.BLOKI[x]:!MALE.has(x))),tk=token();
   // tryb testowy: komputer gra jedną z wyrównanych talii testowych (inną niż talia gracza)
   const tt=testuje(UID)?(G.TESTTALIE||[]).filter(x=>x.n!==(t&&t.n)).map(x=>({n:x.n,main:x.main,ids:x.ids.map(id=>G.byId.get(id))})).filter(x=>x.ids.every(i=>Number.isInteger(i))):[];
   const m={kod:kod(),bot:poziom,tempo:b.tempo===2?2:1,talie:{p:t,o:tt.length?tt[crypto.randomInt(tt.length)]:inne[crypto.randomInt(inne.length)]},S:null,es:{p:null,o:null},tok:{p:tk},uid:{p:UID},ts:Date.now()};M.set(m.kod,m);T.set(tk,{m,side:'p'});json(res,{t:tk,kod:'komputer',bot:poziom});start(m);return}
  if(u.pathname==='/api/nick'){if(!UID)return json(res,{blad:'Najpierw się zaloguj.'});const n=nickCzysty(b.nick);if(n===KONTA[UID].nick)return json(res,{ja:ja(UID)});if(n.length<3||!nickKlucz(n))return json(res,{blad:'Nick musi mieć co najmniej 3 znaki: litery łacińskie, cyfry, spacje, - albo _.'});
   if(Object.entries(KONTA).some(([x,k])=>x!==UID&&nickKlucz(k.nick)===nickKlucz(n)))return json(res,{blad:'Ten nick jest zajęty.'});KONTA[UID].nick=n;brudne=true;return json(res,{ja:ja(UID)})}
  if(u.pathname==='/api/test'){if(!UID)return json(res,{blad:'Najpierw się zaloguj.'});if(!TESTOK())return json(res,{blad:'Tryb testowy jest wyłączony.'});KONTA[UID].test=!!b.on;brudne=true;return json(res,{ja:ja(UID)})}
  if(u.pathname==='/api/paczka'){if(!UID)return json(res,{blad:'Najpierw się zaloguj.'});return json(res,nieakt(UID,b)||paczka(UID))}
  if(u.pathname==='/api/kadencja'){if(!UID)return json(res,{blad:'Najpierw się zaloguj.'});return json(res,nieakt(UID,b)||kadOdbierz(UID,b.wybor==null?null:String(b.wybor)))}
  if(u.pathname==='/api/tydzien'){if(!UID)return json(res,{blad:'Najpierw się zaloguj.'});return json(res,nieakt(UID,b)||tygodniowa(UID))}
  if(u.pathname==='/api/legenda'){if(!UID)return json(res,{blad:'Najpierw się zaloguj.'});return json(res,nieakt(UID,b)||wezLegende(UID,String(b.id)))}
  if(u.pathname==='/api/nowy'||u.pathname==='/api/dolacz'||u.pathname==='/api/szukaj'){const t0=talia(b.talia);if(t0){const brak=maKarty(UID,t0);if(brak)return json(res,{blad:UID?`Nie masz jeszcze karty: ${brak.n}.`:'Tą talią zagrasz po zalogowaniu. Talie podstawowe są dla każdego.'})}}
  if(u.pathname==='/api/szukaj'){const t=talia(b.talia);if(!t)return json(res,{blad:taliaBlad(b.talia)});
   if(UID)for(const g of[...T.values()])if(g.m.uid&&g.m.uid[g.side]===UID&&!g.m.S&&g.m.szuka)koniec(g.m,g.side);
   const za=zaDuzo(UID,IP);if(za)return json(res,{blad:za});const tk=token(),m=wKolejce(tk,UID,t,null,IP);M.set(m.kod,m);T.set(tk,{m,side:'p'});KOLEJKA.push(m);return json(res,{t:tk,kod:'szukanie',szuka:true})}
  if(u.pathname==='/api/nowy'){const t=talia(b.talia);if(!t)return json(res,{blad:taliaBlad(b.talia)});const za=zaDuzo(UID,IP);if(za)return json(res,{blad:za});
   const m={kod:kod(),talie:{p:t,o:null},S:null,es:{p:null,o:null},tok:{},uid:{p:UID},ip:{p:IP},ts:Date.now()};const tk=token();m.tok.p=tk;M.set(m.kod,m);T.set(tk,{m,side:'p'});return json(res,{t:tk,kod:m.kod})}
  if(u.pathname==='/api/dolacz'){const m=M.get(String(b.kod||'').toUpperCase());if(!m)return json(res,{blad:'Nie ma stołu o takim kodzie.'});if(m.talie.o||m.szuka)return json(res,{blad:'Ten stół jest już zajęty.'});if(UID&&m.uid.p===UID)return json(res,{blad:'Nie możesz grać przeciwko sobie.'});
   const t=talia(b.talia);if(!t)return json(res,{blad:taliaBlad(b.talia)});const za=zaDuzo(UID,IP);if(za)return json(res,{blad:za});if(M.get(m.kod)!==m)return json(res,{blad:'Nie ma stołu o takim kodzie.'});m.talie.o=t;m.uid.o=UID;(m.ip??={}).o=IP;const tk=token();m.tok.o=tk;T.set(tk,{m,side:'o'});json(res,{t:tk,kod:m.kod});start(m);return}
  const g=T.get(b.t);if(!g)return json(res,{blad:'Nie ma takiego stołu.'});
  if(u.pathname==='/api/ruch'){if(!g.m.S)return json(res,{blad:'Rywal jeszcze nie dołączył.'});const a=String(b.a),tura=g.m.S.turn,e=ruch(g.m,g.side,a,b.args);if(!e&&!['mull','closeVote'].includes(a)){(g.m.ruszyl??={})[g.side]=tura;if(g.m.leni)g.m.leni[g.side]=0}return json(res,e?{blad:e}:{ok:true})}
  if(u.pathname==='/api/emotka')return json(res,emotka(g.m,g.side,String(b.k))?{ok:true}:{ok:false});
  if(u.pathname==='/api/rewanz'){const e=rewanz(g.m,g.side);return json(res,e?{blad:e}:{ok:true})}
  if(u.pathname==='/api/wyjdz'){koniec(g.m,g.side);return json(res,{ok:true})}
  json(res,{blad:'Nie ma takiego adresu.'},404)
 }catch(e){console.error(e);try{json(res,{blad:'Błąd serwera.'},500)}catch(x){}}}).listen(PORT,process.env.HOST||'127.0.0.1',()=>console.log('Sejmstone PvP: http://localhost:'+PORT));
const PO=new Map(); // co powiedzieć graczowi, który wraca do meczu, gdy już go nie ma: token -> {txt,ts}
function usun(m){const qi=KOLEJKA.indexOf(m);if(qi>=0)KOLEJKA.splice(qi,1);for(const s of['p','o']){const r=m.es[s];m.es[s]=null;if(r)try{r.end()}catch(e){}if(m.tok[s])T.delete(m.tok[s])}if(m.zt)clearTimeout(m.zt.h);if(m.bt)clearTimeout(m.bt);M.delete(m.kod)}
// side schodzi z meczu; powod: '' wyszedł sam, 'brak' nie wrócił po rozłączeniu, 'bezruch' dwie tury bez ruchu
function koniec(m,side,powod=''){const inny=drugi(side),gra=!m.bot&&!!m.S,wyg=gra&&(m.S.results||[]).length?' Wygrywasz.':'';
 // po meczu wychodzi tylko on: rywal zostaje na ekranie wyniku
 if(gra&&m.S.over){const r=m.es[side];T.delete(m.tok[side]);m.tok[side]=null;m.es[side]=null;m.rew=null;if(r)r.end();if(m.tok[inny]&&m.es[inny])wyslij(m,inny,{rywal:false,wyszedl:true});else usun(m);return}
 // przed pierwszą turą mecz jeszcze się nie liczy; kto został z wyszukiwania, wraca do kolejki
 if(gra&&m.S.screen==='mull'){m.rozl=true;if(powod)PO.set(m.tok[side],{ts:Date.now(),txt:'Nie było cię, więc mecz się nie zaczął. Nic nie tracisz.'});
  const g=T.get(m.tok[inny]),r=m.es[inny],co=powod?'Rywal nie pojawił się na sali.':'Rywal wyszedł, zanim mecz się zaczął.';
  if(m.szuka&&g&&r&&g.v>=2){const n=wKolejce(m.tok[inny],m.uid[inny],m.talie[inny],r,m.ip&&m.ip[inny]);m.tok[inny]=null;m.es[inny]=null;usun(m);g.m=n;g.side='p';M.set(n.kod,n);KOLEJKA.push(n);wyslij(n,'p',{szukaj:true,info:co+' Szukamy dalej.'});paruj(n);return}
  wyslij(m,inny,{koniec:co+' Bez wyniku.'});usun(m);return}
 if(m.S&&!m.S.over){m.porzucil=side;m.powod=powod;rozlicz(m,inny)}
 wyslij(m,inny,{koniec:(powod==='brak'?'Rywal nie wrócił na salę.':powod==='bezruch'?'Rywal przestał grać.':'Rywal wyszedł z gry.')+wyg,wygrana:!!wyg});
 if(powod){const txt=powod==='brak'?`Nie było cię dłużej niż ${CZASY.brak} sekund, więc ten mecz przegrywasz.`:'Dwie tury z rzędu bez żadnego ruchu: ten mecz przegrywasz.';PO.set(m.tok[side],{ts:Date.now(),txt});wyslij(m,side,{koniec:txt,przegrana:true})}
 usun(m)}
// pliki gry: znacznik wersji (ETag) i odpowiedź 304, tekst spakowany gzipem raz na wersję; obrazy, dźwięki i pismo mogą poleżeć godzinę u gracza
const SPAK=new Map(),TEKST=/^\.(html|js|svg|css|json)$/;
function plik(p,req,res){if(p==='/')p='/index.html';const f=path.normalize(path.join(ROOT,decodeURIComponent(p))),x=path.extname(f),nie=()=>json(res,{blad:'Nie ma takiego pliku.'},404);
 if(!f.startsWith(ROOT+path.sep)||/(^|\/)(\.|tools\/|serwer\/)/.test(path.relative(ROOT,f))||!MIME[x])return nie();
 fs.stat(f,(e,s)=>{if(e||!s.isFile())return nie();const t=TEKST.test(x),v=`W/"${s.size.toString(36)}-${Math.round(s.mtimeMs).toString(36)}"`,H={'Content-Type':MIME[x],'Cache-Control':t?'no-cache':'public, max-age=3600, stale-while-revalidate=604800',ETag:v};
  if(t)H.Vary='Accept-Encoding';if(String(req.headers['if-none-match']||'').split(/,\s*/).includes(v)){res.writeHead(304,H);return res.end()}
  const gz=t&&/\bgzip\b/.test(req.headers['accept-encoding']||''),daj=d=>{H['Content-Length']=d.length;res.writeHead(200,H);res.end(d)};
  if(gz)H['Content-Encoding']='gzip';const c=gz&&SPAK.get(f);if(c&&c.v===v)return daj(c.d);
  fs.readFile(f,(e,d)=>{if(e)return nie();if(!gz)return daj(d);zlib.gzip(d,{level:6},(e,d)=>{if(e)return json(res,{blad:'Błąd serwera.'},500);SPAK.set(f,{v,d});daj(d)})})})}
setInterval(()=>{const t=Date.now();for(const m of[...M.values()]){for(const s of['p','o'])if(m.es[s])m.es[s].write(': .\n\n');const nikt=!m.es.p&&!m.es.o;
 m.nikt=nikt?m.nikt||t:0; // szukający, który zniknął, nie wraca do kolejki po dwóch minutach; założony stół czeka dziesięć, bo kod wysyła się z innej aplikacji
 if(t-m.ts>2*3600e3||(!m.S||m.S.over&&!m.bot)&&nikt&&t-m.nikt>(m.szuka&&!m.S?2:10)*60e3){ // dwie godziny ciszy: nikt nie grał, więc bez wyniku
  if(m.S&&!m.S.over&&!m.rozl&&!m.bot){m.bezczynny=true;m.rozl=true;dziennik(m,null)}for(const s of['p','o'])wyslij(m,s,m.S&&m.S.over?{rywal:false,wyszedl:true}:{koniec:'Od dwóch godzin nic się tu nie działo, więc zamykamy stół. Bez wyniku.'});usun(m)}}
 for(const[k,x]of PO)if(t-x.ts>24*3600e3)PO.delete(k);for(const[ip,x]of RUCH)if(t-x.t>60e3)RUCH.delete(ip)},20000);
// ---------- mecze przeżywają restart serwera (wdrożenie): stan na dysk przy wyłączeniu i co kilkanaście sekund ----------
const MECZE=path.join(DANE,'mecze.json');
function zapiszMecze(){try{const a=[...M.values()].filter(m=>!m.S||!m.S.over&&!m.rozl).map(m=>({kod:m.kod,bot:m.bot,rank:m.rank,szuka:m.szuka,talie:m.talie,S:m.S,tok:m.tok,uid:m.uid,ts:m.ts,t0:m.t0,log:m.log,got:m.got,ack:m.ack,bn:m.bn||0,zagr:m.zagr,leni:m.leni,oferty:m.oferty,ip:m.ip}));
  if(!a.length){if(fs.existsSync(MECZE))fs.unlinkSync(MECZE);return}fs.writeFileSync(MECZE+'.tmp',JSON.stringify(a),{mode:0o600});fs.renameSync(MECZE+'.tmp',MECZE)}catch(e){console.error('zapis meczów',e)}}
{let n=0;for(const x of czytaj('mecze.json',[])){try{if(!x||!x.kod||!x.S&&!(x.talie&&x.talie.p)||!x.tok||!x.tok.p||M.has(x.kod)||Date.now()-x.ts>2*3600e3)continue;
   const m={...x,es:{p:null,o:null},uid:x.uid||{},log:x.log||{p:[],o:[]},got:x.got||{p:true,o:true},ack:x.ack||{p:false,o:false}};M.set(m.kod,m);T.set(m.tok.p,{m,side:'p'});if(m.tok.o)T.set(m.tok.o,{m,side:'o'});if(!m.S&&m.szuka)KOLEJKA.push(m);if(m.bot)botPobudka(m);if(m.S)n++}catch(e){console.error('wczytanie meczu',e)}}
 if(n)console.log('Wznowione mecze: '+n)}
setInterval(zapiszMecze,15000);
