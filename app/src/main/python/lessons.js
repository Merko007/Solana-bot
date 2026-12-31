// Vzdelávacia časť: lekcie, nákresy grafov, testy a slovník. Funguje aj bez internetu.
const UP="#3fbf7f", DOWN="#f0716b", BLUE="#3987e5", GOLD="#c98500", GREY="#93a0b4";

// nákres sviečkového grafu: candles=[[otvorenie,maximum,minimum,zatvorenie],...]
function sketch(candles,o={}){
  const W=340, H=o.volume?230:190, R=o.lines?74:8, T=14, B=o.volume?58:14;
  const all=candles.flatMap(c=>[c[1],c[2]]).concat((o.lines||[]).map(l=>l.v));
  const lo=Math.min(...all), hi=Math.max(...all), pad=(hi-lo)*0.1;
  const y=v=>T+(hi+pad-v)/(hi-lo+2*pad)*(H-T-B), step=(W-R-8)/candles.length, x=i=>4+step*(i+0.5);
  let s=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${o.label||"Nákres grafu"}">`;
  candles.forEach(([op,h,l,c],i)=>{
    const col=c>=op?UP:DOWN, w=Math.min(step*0.64,22);
    s+=`<line x1="${x(i)}" x2="${x(i)}" y1="${y(h)}" y2="${y(l)}" stroke="${col}" stroke-width="1.5"/>`;
    s+=`<rect x="${x(i)-w/2}" y="${y(Math.max(op,c))}" width="${w}" height="${Math.max(Math.abs(y(op)-y(c)),2)}" fill="${col}"/>`;
    if(o.volume){const v=o.volume[i]/Math.max(...o.volume)*40;
      s+=`<rect x="${x(i)-w/2}" y="${H-4-v}" width="${w}" height="${v}" fill="${col}" opacity=".55"/>`;}
  });
  for(const l of o.lines||[])
    s+=`<line x1="0" x2="${W-R}" y1="${y(l.v)}" y2="${y(l.v)}" stroke="${l.c}" stroke-dasharray="5 4"/><text x="${W-R+4}" y="${y(l.v)+4}" style="fill:${l.c}">${l.n}</text>`;
  if(o.curve) s+=`<polyline fill="none" stroke="${GOLD}" stroke-width="2" points="${o.curve.map((v,i)=>x(i)+","+y(v)).join(" ")}"/>`;
  for(const m of o.marks||[])
    s+=`<text x="${x(m.i)}" y="${y(m.v)+(m.below?16:-7)}" text-anchor="middle" style="fill:${m.c||GREY};font-weight:700">${m.t}</text>`;
  return s+"</svg>";
}
// z postupnosti cien urobí sviečky
const path=(p,wick=1.2)=>p.slice(1).map((c,i)=>[p[i],Math.max(p[i],c)+wick,Math.min(p[i],c)-wick,c]);
const fig=(svg,text)=>`<figure class="fig">${svg}<figcaption>${text}</figcaption></figure>`;

const LESSONS=[
{id:"burza",group:"Základy",title:"Ako funguje burza",min:6,
body:()=>`
<p>Burza je miesto, kde sa stretáva kupujúci s predávajúcim. Cena nie je „pevná“: je to suma posledného uskutočneného obchodu. Keď je viac ochotných kupovať ako predávať, cena rastie, a naopak.</p>
<h3>Dva druhy kryptoburzy</h3>
<p><b>Centralizovaná burza (CEX)</b>, napríklad Kraken. Firma drží tvoje peniaze a mince, overuje totožnosť a vedie <b>knihu objednávok</b>. Výhoda: eurá, podpora, jednoduchosť. Nevýhoda: musíš firme veriť.</p>
<p><b>Decentralizovaná burza (DEX)</b>, na Solane napríklad Raydium alebo Orca. Obchoduješ priamo zo svojej peňaženky proti <b>fondu likvidity</b>: je v ňom zásoba dvoch mincí a cena sa počíta z ich pomeru. Výhoda: nikto ti mince nedrží. Nevýhoda: chybu nikto nevráti a je tu veľa podvodných mincí.</p>
<h3>Kniha objednávok</h3>
<table><tr><td class="down">Predávam za 101 €</td><td>3 ks</td></tr><tr><td class="down">Predávam za 100,5 €</td><td>1 ks</td></tr><tr><td class="up">Kupujem za 99,5 €</td><td>2 ks</td></tr><tr><td class="up">Kupujem za 99 €</td><td>5 ks</td></tr></table>
<p>Rozdiel medzi najlepšou ponukou predaja (100,5) a kúpy (99,5) je <b>spread</b>. Je to skrytý náklad.</p>
<h3>Druhy príkazov</h3>
<ul><li><b>Market:</b> kúp alebo predaj hneď za to, čo je v ponuke. Rýchle, ale cena môže byť horšia.</li>
<li><b>Limit:</b> iba za tvoju cenu alebo lepšiu. Nemusí sa vykonať vôbec.</li>
<li><b>Stop-loss:</b> keď cena klesne na zvolenú úroveň, predaj. Pri prudkom páde sa môže vykonať oveľa nižšie.</li></ul>
<h3>Likvidita a sklz</h3>
<p><b>Likvidita</b> hovorí, koľko sa dá kúpiť alebo predať bez veľkého pohnutia ceny. <b>Sklz (slippage)</b> je rozdiel medzi cenou, ktorú si videl, a cenou, za ktorú sa obchod naozaj vykonal. Pri malej minci môže byť 5, 10 aj viac percent.</p>`,
quiz:[{q:"Čo je spread?",a:["Poplatok za výber peňazí","Rozdiel medzi najlepšou cenou kúpy a predaja","Zmena ceny za 24 hodín"],ok:1,why:"Je to skrytý náklad: keby si kúpil a hneď predal, prídeš oň."},
{q:"Ktorý príkaz zaručí cenu, ale nie vykonanie?",a:["Market","Limit"],ok:1,why:"Limit sa vykoná iba za tvoju cenu alebo lepšiu."}]},

{id:"krypto",group:"Základy",title:"Kryptomeny, Solana a peňaženka",min:6,
body:()=>`
<p><b>Blockchain</b> je verejná účtovná kniha, ktorú spoločne vedie veľa počítačov. Zapísanú transakciu prakticky nejde zrušiť.</p>
<ul><li><b>Coin</b> je vlastná mena siete (SOL na Solane, BTC na Bitcoine).</li>
<li><b>Token</b> je mena vytvorená na cudzej sieti. Na Solane ho vie za pár minút vytvoriť ktokoľvek.</li>
<li><b>Stablecoin</b> (USDC, USDT) sa snaží držať hodnotu 1 dolára. Ani to nie je zaručené.</li>
<li><b>Memecoin</b> je token bez skutočného využitia. Cenu drží iba záujem ľudí. Väčšina z nich skončí takmer na nule.</li></ul>
<h3>Peňaženka</h3>
<p>Peňaženka (napr. Phantom) neobsahuje mince, ale <b>kľúče</b>, ktorými ich ovládaš. <b>Seed fráza</b> (12 alebo 24 slov) obnoví celú peňaženku.</p>
<p class="warn">Kto má tvoju seed frázu, má tvoje peniaze. Nikdy ju nikam nepíš, nefoť a nikomu neposielaj, ani „podpore“.</p>
<h3>Adresa mince</h3>
<p>Meno mince si môže dať hocikto. Desiatky tokenov sa môžu volať rovnako. Jedinečná je iba <b>adresa (mint)</b>. Vždy porovnaj adresu, nie meno.</p>
<h3>Poplatky na Solane</h3>
<p>Sieťový poplatok je malý (zlomky centu), pri preťažení sa pripláca za prednosť. Väčšie náklady bývajú poplatok burzy, spread a sklz.</p>`,
quiz:[{q:"Niekto z „podpory“ pýta tvoju seed frázu. Čo urobíš?",a:["Pošlem ju, ak je to oficiálny účet","Nikdy ju nepošlem","Pošlem iba polovicu slov"],ok:1,why:"Skutočná podpora ju nikdy nepotrebuje. Je to krádež."},
{q:"Podľa čoho spoznáš pravý token?",a:["Podľa mena","Podľa obrázka","Podľa adresy (mint)"],ok:2,why:"Meno aj obrázok sa dajú skopírovať."}]},

{id:"sviecky",group:"Čítanie grafov",title:"Sviečkový graf",min:7,
body:()=>`
<p>Jedna <b>sviečka</b> ukazuje, čo sa stalo s cenou za jedno časové obdobie. Má štyri údaje: otvorenie, maximum, minimum a zatvorenie.</p>
${fig(sketch([[10,24,4,19],[19,24,4,10]],{label:"Zelená a červená sviečka",marks:[{i:0,v:24,t:"rastová",c:UP},{i:1,v:24,t:"klesajúca",c:DOWN}]}),"Telo je medzi otvorením a zatvorením. Tenké čiary (knôty) ukazujú maximum a minimum. Zelená skončila vyššie, ako začala, červená nižšie.")}
<h3>Časový rámec</h3>
<p>Na grafe 5m je jedna sviečka 5 minút, na 1D jeden deň. <b>Najprv sa pozri na dlhší rámec</b> (kam smeruje trh), potom na kratší (kedy vstúpiť). Krátke rámce sú plné šumu.</p>
<h3>Čo hovoria tvary</h3>
${fig(sketch([[14,16,4,15],[10,22,9,11],[8,20,6,19],[13,19,7,13.2]],{label:"Kladivo, padajúca hviezda, silná sviečka, doji",marks:[{i:0,v:16,t:"kladivo"},{i:1,v:22,t:"hviezda"},{i:2,v:20,t:"silná"},{i:3,v:19,t:"doji"}]}),"Kladivo: predajcovia tlačili dole, kupujúci cenu vrátili. Padajúca hviezda: opak. Silná sviečka: jedna strana vyhrala. Doji: nerozhodnosť.")}
<p>Jedna sviečka nie je signál. Význam má iba na dôležitom mieste (podpora, odpor) a s potvrdením ďalšou sviečkou.</p>
<h3>Objem</h3>
<p>Stĺpce pod grafom ukazujú, koľko sa zobchodovalo. Rast s veľkým objemom je dôveryhodnejší ako rast, pri ktorom takmer nikto neobchoduje.</p>
<h3>Logaritmická mierka</h3>
<p>Pri minci, ktorá urobila +1000 %, zapni <b>log</b>: rovnaká vzdialenosť potom znamená rovnaké percento.</p>`,
quiz:[{q:"Sviečka má dlhý spodný knôt a malé telo hore. Čo sa stalo?",a:["Cena padla a kupujúci ju vrátili hore","Nikto neobchodoval","Cena iba rástla"],ok:0,why:"Spodný knôt ukazuje, kam cena klesla a odkiaľ sa vrátila."},
{q:"Na grafe 1h predstavuje jedna sviečka",a:["jednu minútu","jednu hodinu","jeden deň"],ok:1,why:"Časový rámec určuje dĺžku jednej sviečky."}]},

{id:"trend",group:"Čítanie grafov",title:"Trend, podpora a odpor",min:7,
body:()=>`
<p><b>Rastový trend</b> tvoria stále vyššie vrcholy a vyššie dná. <b>Klesajúci</b> nižšie vrcholy a nižšie dná. Keď ani jedno, je to <b>bočný pohyb</b>.</p>
${fig(sketch(path([10,16,13,21,17,26,22,31]),{label:"Rastový trend",marks:[{i:2,v:13,t:"vyššie dno",below:true},{i:4,v:28,t:"vyšší vrchol",c:UP}]}),"Kým sa dná zvyšujú, trend trvá. Prvé nižšie dno je varovanie.")}
<h3>Podpora a odpor</h3>
<p><b>Podpora</b> je cena, pri ktorej pád opakovane zastal. <b>Odpor</b> je strop, cez ktorý sa rast nevedel dostať. Nie sú to presné čiary, skôr pásma.</p>
${fig(sketch(path([14,21,15,22,14.5,21.5,16,27,23,29]),{label:"Prelomenie odporu",lines:[{v:22,n:"odpor",c:DOWN},{v:14,n:"podpora",c:UP}],marks:[{i:6,v:28,t:"prielom",c:BLUE}]}),"Po prelomení odporu sa z neho často stáva podpora. Nie vždy: ak sa cena hneď vráti pod čiaru, bol to falošný prielom.")}
<p>V grafe mince v tejto aplikácii si čiary môžeš nakresliť sám nástrojom na úrovne a trend.</p>`,
quiz:[{q:"Vrcholy aj dná sú stále nižšie. Aký je to trend?",a:["Rastový","Klesajúci","Bočný"],ok:1,why:"Kupovať proti klesajúcemu trendu znamená „chytať padajúci nôž“."},
{q:"Čo je odpor?",a:["Cena, nad ktorú sa rast opakovane nedostal","Poplatok burzy","Najnižšia cena dňa"],ok:0,why:"Pri odpore býva veľa predajcov."}]},

{id:"indikatory",group:"Čítanie grafov",title:"Indikátory: EMA, RSI, MACD, ATR",min:8,
body:()=>`
<p>Indikátor je výpočet z minulých cien a objemu. <b>Nepredpovedá budúcnosť</b>, iba prehľadne ukazuje, čo sa už stalo. Preto vždy mešká.</p>
<h3>EMA – kĺzavý priemer</h3>
<p>Priemerná cena s väčšou váhou na posledné sviečky. EMA20 je rýchla, EMA50 pomalšia. Keď je EMA20 nad EMA50 a cena nad oboma, trend je skôr rastový.</p>
${fig(sketch(path([10,12,11,15,14,18,17,22,21,26]),{label:"Cena nad kĺzavým priemerom",curve:[10,10.6,11.6,12.7,14.2,15.4,17,18.6,20.6]}),"Žltá čiara je kĺzavý priemer. V trende sa od neho cena často odrazí.")}
<h3>RSI (14)</h3>
<p>Číslo od 0 do 100, ktoré porovnáva silu nedávnych rastov a poklesov. Nad 70 sa hovorí „prekúpené“, pod 30 „prepredané“. V silnom trende môže byť nad 70 dlho, takže samo to nie je dôvod predať.</p>
<h3>MACD</h3>
<p>Rozdiel EMA12 a EMA26 a jeho priemer EMA9 (signálna čiara). Prekríženie nahor naznačuje, že rast naberá silu, nadol že slabne. V bočnom trhu dáva veľa falošných signálov.</p>
<h3>ATR (14)</h3>
<p>Priemerný rozkmit ceny za sviečku. Neukazuje smer, ale <b>nervozitu</b>. Používa sa na stop: napríklad 2× ATR pod nákupnú cenu, aby ťa nevyhodil bežný šum.</p>
<p>Nepridávaj desať indikátorov. Väčšina meria to isté.</p>`,
quiz:[{q:"RSI je 80. Čo to určite znamená?",a:["Cena hneď padne","Nedávne rasty boli silné, pád ale istý nie je","Treba kúpiť viac"],ok:1,why:"Prekúpené neznamená, že sa rast skončil."},
{q:"Na čo sa hodí ATR?",a:["Na určenie vzdialenosti stopu","Na zistenie, či je token podvod","Na výpočet dane"],ok:0,why:"Ukazuje bežný rozkmit ceny."}]},

{id:"kupit",group:"Obchodovanie",title:"Kedy sa oplatí kúpiť",min:8,
body:()=>`
<p>Istý signál neexistuje. Dobrý nákup je taký, kde <b>vopred vieš</b>, prečo kupuješ, kde priznáš chybu a kde vyberieš zisk.</p>
<h3>Postup 1: návrat v rastovom trende</h3>
${fig(sketch(path([10,14,13,19,24,21,20,23,28,31]),{label:"Nákup po návrate k podpore",lines:[{v:17.5,n:"stop",c:DOWN},{v:31,n:"cieľ",c:UP}],marks:[{i:6,v:19,t:"kúpa",c:BLUE,below:true}]}),"Trend rastie, cena sa vráti k predošlému vrcholu alebo priemeru, zastaví sa a prvá zelená sviečka to potvrdí.")}
<h3>Postup 2: prielom s objemom</h3>
${fig(sketch(path([14,19,15,19.5,16,20,19,26,25,28]),{label:"Prielom s objemom",volume:[3,4,3,4,3,5,4,14,9],lines:[{v:20.5,n:"odpor",c:DOWN}],marks:[{i:6,v:27,t:"kúpa",c:BLUE}]}),"Cena zavrie nad odporom a objem je výrazne vyšší. Bez objemu je prielom často falošný.")}
<h3>Kontrolný zoznam pred nákupom</h3>
<ul><li>Aký je trend na dlhšom rámci?</li><li>Je likvidita dosť veľká, aby som vedel predať?</li><li>Sú vypnuté práva vytvárať a zmrazovať tokeny (mint a freeze authority)?</li><li>Nedrží pár peňaženiek väčšinu mince?</li><li>Kde dám stop a kde cieľ?</li><li>Je možný zisk aspoň dvojnásobok možnej straty?</li><li>Koľko prídem, ak padne na nulu?</li></ul>
<h3>Kedy nekupovať</h3>
<ul><li>Cena práve vystrelila o desiatky percent a ty sa bojíš, že to zmeškáš (FOMO).</li><li>Nevieš, prečo kupuješ.</li><li>Chceš rýchlo získať späť stratu.</li></ul>`,
quiz:[{q:"Minca vzrástla za hodinu o 300 %. Čo je rozumné?",a:["Kúpiť hneď, kým rastie","Nenaháňať ju; počkať alebo vynechať","Vložiť všetko"],ok:1,why:"Po takom raste býva prudký pád a stop by bol príliš ďaleko."},
{q:"Čo musíš vedieť skôr, než klikneš na kúpiť?",a:["Kde predám so stratou aj so ziskom","Koľko ľudí o minci píše","Nič, uvidím"],ok:0,why:"Plán sa robí pred nákupom, kým nerozhodujú emócie."}]},

{id:"predat",group:"Obchodovanie",title:"Kedy predať",min:7,
body:()=>`
<p>O výsledku rozhoduje predaj. Priprav si ho pri nákupe.</p>
<h3>Stop-loss</h3>
<p>Cena, pri ktorej priznáš, že si sa mýlil. Daj ho tam, kde nápad prestáva platiť (pod podporu alebo posledné dno). <b>Neposúvaj ho nižšie</b>, keď sa k nemu cena blíži.</p>
<h3>Cieľ a delený predaj</h3>
<p>Môžeš predať časť pri prvom cieli a zvyšok nechať bežať. Napríklad polovicu pri +20 %.</p>
<h3>Posuvný stop (trailing)</h3>
<p>Stop sa posúva hore za cenou, nikdy dole. Pri posune 5 %: nákup 100, vrchol 150, predaj pri 142,5.</p>
${fig(sketch(path([10,13,16,15,20,25,29,27,23,19]),{label:"Posuvný stop",curve:[9,11,13.5,13.5,17,22,26,26,26],marks:[{i:7,v:29,t:"predaj",c:BLUE}]}),"Žltá čiara je posuvný stop. Stúpa s cenou a pri obrate ukončí obchod.")}
<h3>Znaky slabnutia</h3>
<ul><li>Nižší vrchol a potom prelomené posledné dno.</li><li>Cena rastie, objem klesá.</li><li>Dlhé horné knôty pri odpore.</li><li>Z fondu náhle mizne likvidita: odíď hneď, ak sa ešte dá.</li></ul>`,
quiz:[{q:"Cena sa blíži k tvojmu stopu. Čo urobíš?",a:["Posuniem stop nižšie","Nechám ho platiť","Dokúpim za dvojnásobok"],ok:1,why:"Posúvanie stopu mení malú stratu na veľkú."},
{q:"Posuvný stop 5 %, vrchol 200. Kde predáš?",a:["190","195","150"],ok:0,why:"200 − 5 % = 190."}]},

{id:"riziko",group:"Peniaze a hlava",title:"Riadenie rizika",min:9,
body:()=>`
<p>Toto je najdôležitejšia lekcia. Aj dobrý obchodník má veľa stratových obchodov; prežije, lebo sú malé.</p>
<h3>Koľko kúpiť</h3>
<p>Riskuj na jeden obchod najviac 1 až 2 % účtu.</p>
<p class="formula">suma = (účet × riziko) ÷ vzdialenosť stopu</p>
<p>Účet 500 €, riziko 1 % = 5 €. Stop je 10 % pod nákupom: kúpiš za 5 ÷ 0,10 = <b>50 €</b>.</p>
<h3>Straty sa doháňajú ťažko</h3>
<table><tr><td>Strata 10 %</td><td>treba +11 %</td></tr><tr><td>Strata 25 %</td><td>treba +33 %</td></tr><tr><td>Strata 50 %</td><td>treba +100 %</td></tr><tr><td>Strata 90 %</td><td>treba +900 %</td></tr></table>
<h3>Pomer zisku a rizika (R:R)</h3>
<p>Ak riskuješ 5 € a cieľ je 10 €, pomer je 1:2. Vtedy stačí vyhrať viac ako tretinu obchodov, aby si bol pred poplatkami v pluse.</p>
<p class="formula">očakávaný výsledok = úspešnosť × priemerný zisk − (1 − úspešnosť) × priemerná strata</p>
<p>40 % × 10 € − 60 % × 5 € = +1 € na obchod. Po odpočítaní poplatkov a sklzu môže byť aj záporný.</p>
<h3>Ďalšie poistky</h3>
<ul><li><b>Denný limit straty:</b> po jeho dosiahnutí dnes končíš.</li>
<li><b>Korelácia:</b> päť memecoinov na Solane je takmer jedna veľká stávka, padajú spolu.</li>
<li><b>Kellyho vzorec</b> f* = W − (1 − W) ÷ R: W je úspešnosť, R pomer priemerného zisku a straty. Ak vyjde nula alebo menej, stratégia nezarába a nemáš staviť nič.</li>
<li><b>VaR 99 %:</b> odhad straty, ktorú by jeden deň zo sto nemal prekročiť. Je to odhad, skutočný pád môže byť horší.</li></ul>`,
quiz:[{q:"Účet 1000 €, riziko 2 %, stop 5 % pod nákupom. Za koľko kúpiš?",a:["20 €","400 €","1000 €"],ok:1,why:"(1000 × 0,02) ÷ 0,05 = 400 €."},
{q:"Po strate 50 % potrebuješ na vyrovnanie",a:["+50 %","+100 %","+25 %"],ok:1,why:"Z polovice sa musíš zdvojnásobiť."}]},

{id:"hlava",group:"Peniaze a hlava",title:"Náklady a psychológia",min:6,
body:()=>`
<h3>Náklady jedného obchodu</h3>
<p>Príklad na DEX s malou mincou: poplatok 0,3 % pri kúpe aj predaji a sklz 1,5 % v oboch smeroch je spolu asi <b>3,6 %</b>. Minca musí o toľko vzrásť, aby si bol na nule. Kto obchoduje desaťkrát denne, platí to desaťkrát.</p>
<h3>Najčastejšie chyby</h3>
<ul><li><b>FOMO:</b> strach, že niečo zmeškáš. Vedie ku kúpe na vrchole.</li>
<li><b>Pomsta trhu:</b> po strate vsadíš viac, aby si ju dostal späť.</li>
<li><b>Držanie straty:</b> „veď sa vráti“. Veľa mincí sa nevráti nikdy.</li>
<li><b>Skorý výber zisku:</b> zisk predáš hneď, stratu držíš. Výsledok je záporný aj pri veľkej úspešnosti.</li>
<li><b>Prílišné obchodovanie:</b> viac obchodov nie je viac zisku.</li></ul>
<h3>Obchodný denník</h3>
<p>Ku každému obchodu si zapíš dôvod nákupu, stop, cieľ a výsledok. Po 30 až 50 obchodoch uvidíš, čo ti funguje. V záložke Výsledky máš svoje tréningové obchody.</p>
<p>Nikdy neobchoduj s peniazmi, ktoré potrebuješ na život, ani s požičanými. Ak obchoduješ, aby si zaplátal dlhy, alebo nevieš prestať, prestaň a porozprávaj sa s niekým, komu veríš, alebo s odborníkom na závislosti.</p>`,
quiz:[{q:"Po troch stratách chceš vsadiť dvojnásobok. Je to",a:["dobrý spôsob, ako to vrátiť","pomsta trhu, lepšie je spraviť prestávku"],ok:1,why:"Väčšia stávka v emóciách zvyčajne stratu prehĺbi."},
{q:"Poplatky a sklz spolu 3,6 %. Minca vzrástla o 3 % a predáš. Výsledok?",a:["Zisk","Malá strata"],ok:1,why:"Rast nepokryl náklady."}]},

{id:"podvody",group:"Bezpečnosť",title:"Podvody, ktorým sa vyhnúť",min:7,
body:()=>`
<ul><li><b>Rug pull:</b> tvorca vyberie likviditu a mincu už nie je komu predať.</li>
<li><b>Honeypot:</b> dá sa kúpiť, ale nedá sa predať.</li>
<li><b>Mint authority:</b> tvorca môže vyrobiť ďalšie tokeny a zriediť tvoj podiel. <b>Freeze authority:</b> môže ti tokeny zmraziť.</li>
<li><b>Pump and dump:</b> skupina cenu umelo vyženie, propaguje ju a predá tým, čo prídu neskoro.</li>
<li><b>Falošné kópie:</b> token s rovnakým menom ako známy.</li>
<li><b>Phishing:</b> falošná stránka alebo aplikácia pýta seed frázu či podpis transakcie.</li>
<li><b>„Garantovaný zisk“:</b> signálové skupiny, „správcovia účtov“, roboty sľubujúce istý denný výnos. Istý výnos neexistuje.</li>
<li><b>Dodatočný poplatok za výber:</b> „zarobil si, ale najprv pošli daň“. Peniaze už neuvidíš.</li></ul>
<h3>Ako sa chrániť</h3>
<ul><li>Skontroluj adresu, likviditu, rozdelenie držiteľov a práva tokenu (napr. cez RugCheck). Dobré skóre ale nie je záruka.</li>
<li>Na skúšanie nových mincí použi oddelenú peňaženku s malou sumou.</li>
<li>Poskytovateľa služieb v EÚ si over v registri podľa nariadenia MiCA.</li></ul>`,
quiz:[{q:"Niekto garantuje 5 % zisk denne. Čo to je?",a:["Výhodná ponuka","Takmer určite podvod"],ok:1,why:"5 % denne by z malej sumy za pár rokov urobilo majetok väčší ako svetová ekonomika."},
{q:"Čo je honeypot?",a:["Token, ktorý sa nedá predať","Odmena za držanie","Druh burzy"],ok:0,why:"Cena rastie, lebo nikto nemôže predať."}]},

{id:"zarobit",group:"Ako sa dá zarobiť",title:"Spôsoby zárobku a ich riziká",min:10,
body:()=>`
<p>Každý spôsob má riziko. Kde je vyšší možný výnos, je aj väčšia možná strata. Väčšina ľudí, ktorí často obchodujú na krátke obdobie, peniaze stráca.</p>
<h3>1. Dlhodobé držanie</h3><p>Kúpiš a držíš roky. Málo práce a poplatkov. Riziko: aj veľké mince vedia spadnúť o 70 % a viac.</p>
<h3>2. Pravidelný nákup (DCA)</h3><p>Napríklad 20 € každý mesiac bez ohľadu na cenu. Nekúpiš všetko na vrchole. Ak aktívum dlhodobo klesá, stratíš aj tak.</p>
<h3>3. Staking</h3><p>SOL sa dá delegovať validátorovi a dostávať odmenu, rádovo jednotky percent ročne. Cena SOL môže klesnúť oveľa viac.</p>
<h3>4. Swing trading</h3><p>Držíš dni až týždne, rozhoduješ podľa trendu. Chce plán, stop a trpezlivosť.</p>
<h3>5. Denný obchod a memecoiny</h3><p>Najväčšie pohyby aj najväčšie straty. Súťažíš s automatmi, ktoré sú rýchlejšie ako ty.</p>
<h3>6. Arbitráž</h3><p>Kúpa lacnejšie na jednej burze a predaj drahšie na druhej. Rozdiely sú malé, poplatky ich často zjedia a robia to hlavne rýchle programy.</p>
<h3>7. Basis obchod (cash and carry)</h3><p>Kúpiš SOL a rovnako veľkú sumu shortuješ na futures. Pohyb ceny sa vyruší a zarába sadzba financovania. Sadzba môže byť záporná, short sa dá zlikvidovať a burza môže zlyhať. Nie je to „bez rizika“.</p>
<h3>8. Poskytovanie likvidity</h3><p>Vložíš dve mince do fondu a dostávaš časť poplatkov. Keď sa ich ceny rozídu, máš menej, než keby si ich iba držal (dočasná strata, impermanent loss).</p>
<h3>Ako začať rozumne</h3>
<ol><li>Prejdi lekcie a urob testy.</li><li>Trénuj v záložke Tréning s virtuálnymi peniazmi aspoň niekoľko týždňov.</li><li>Ak budeš po 50 obchodoch v mínuse aj nanečisto, so skutočnými peniazmi nezačínaj.</li><li>Ak začneš, tak so sumou, o ktorú môžeš celú prísť.</li></ol>`,
quiz:[{q:"Je basis obchod bez rizika?",a:["Áno","Nie"],ok:1,why:"Sadzba sa mení, short sa dá zlikvidovať, burza môže zlyhať."},
{q:"Čo robiť, keď si v tréningu dlhodobo v mínuse?",a:["Prejsť na skutočné peniaze, tam to pôjde","Nezačínať so skutočnými a zistiť prečo"],ok:1,why:"Skutočné obchodovanie je ťažšie: pridá sa sklz a emócie."}]},

{id:"pokrocile",group:"Ako sa dá zarobiť",title:"Pokročilé: futures, páka, opcie",min:8,
body:()=>`
<h3>Futures a short</h3><p><b>Long</b> zarába na raste, <b>short</b> na poklese. Futures sú zmluvy na cenu, mincu pri nich nemusíš vlastniť. Pri večných (perpetual) futures si strany medzi sebou platia <b>financovanie</b>.</p>
<h3>Páka</h3><p>Pri páke 10× obchoduješ za desaťnásobok vkladu. Stačí pohyb asi o 10 % proti tebe a vklad je preč (<b>likvidácia</b>), v praxi aj o niečo skôr. Začiatočníci by páku nemali používať.</p>
<h3>Opcie</h3><p>Právo (nie povinnosť) kúpiť (<b>call</b>) alebo predať (<b>put</b>) za dohodnutú cenu do dohodnutého času. Kupujúci môže prísť o celú prémiu, predávajúci aj o oveľa viac, než dostal.</p>
<h3>Rýchlosť na Solane</h3><p>Profesionáli používajú vlastné RPC servery, dátové prúdy (Geyser) a balíky transakcií cez Jito s „tipom“ za prednosť. <b>MEV</b> znamená zarábanie na poradí transakcií, napríklad sendvičový útok: niekto nakúpi tesne pred tebou a predá tesne po tebe. Nastav si preto rozumný limit sklzu.</p>`,
quiz:[{q:"Páka 10× a cena ide 10 % proti tebe. Čo sa stane?",a:["Stratíš 1 % vkladu","Prídeš prakticky o celý vklad"],ok:1,why:"Strata sa násobí pákou."},
{q:"Short zarába, keď cena",a:["rastie","klesá"],ok:1,why:"Short je stávka na pokles."}]},

{id:"dane",group:"Bezpečnosť",title:"Dane na Slovensku",min:5,
body:()=>`
<p>Stav známy v decembri 2026, pre fyzickú osobu mimo podnikania. Pravidlá sa menia, pred podaním priznania ich over na financnasprava.sk alebo u daňového poradcu.</p>
<ul><li>Zdaniteľný je predaj za eurá, <b>aj výmena za inú kryptomenu</b>, tovar či službu. Samotná kúpa a držanie nie.</li>
<li>Základom je príjem mínus preukázané výdavky. Stratu nemožno preniesť do ďalšieho roka.</li>
<li>Sadzby dane sú 19, 25, 30 a 35 % podľa výšky celého základu dane.</li>
<li>Platia sa aj zdravotné odvody (za rok 2026 spravidla 16 %).</li>
<li>Držanie dlhšie ako rok od dane neoslobodzuje.</li>
<li>Poskytovatelia kryptoslužieb začínajú údaje o obchodoch hlásiť daňovým úradom.</li></ul>
<p>Zapisuj si dátum, sumu a poplatok každého nákupu a predaja. Tréningové obchody v tejto aplikácii sa nezdaňujú.</p>`,
quiz:[{q:"Vymeníš SOL za iný token. Z pohľadu dane je to",a:["nič, eurá som nevidel","zdaniteľná udalosť"],ok:1,why:"Aj výmena sa považuje za predaj."}]}
];

const WORDS=`Airdrop|Rozdanie tokenov zadarmo. Falošné airdropy sú častý podvod.
Altcoin|Každá kryptomena okrem Bitcoinu.
Arbitráž|Zárobok na rozdiele ceny toho istého na dvoch miestach.
ATH|Doterajšie cenové maximum (all-time high).
ATR|Priemerný rozkmit ceny za sviečku.
Ask|Najnižšia cena, za ktorú niekto predáva.
Basis trade|Spot nákup a rovnako veľký short, zarába na financovaní.
Bear market|Dlhší klesajúci trh („medvedí“).
Bid|Najvyššia cena, za ktorú niekto kupuje.
Blockchain|Verejná účtovná kniha vedená mnohými počítačmi.
Bonding curve|Vzorec, podľa ktorého cena novej mince rastie s počtom predaných kusov.
Bull market|Dlhší rastový trh („býčí“).
CEX|Centralizovaná burza, ktorú prevádzkuje firma.
DCA|Pravidelný nákup za rovnakú sumu.
DEX|Decentralizovaná burza na blockchaine.
Drawdown|Pokles účtu od jeho vrcholu.
DYOR|„Urob si vlastný prieskum.“
EMA|Kĺzavý priemer s väčšou váhou na nové ceny.
FDV|Hodnota, keby boli v obehu všetky tokeny.
FOMO|Strach, že zmeškáš príležitosť.
Financovanie|Platba medzi longmi a shortmi pri večných futures.
FUD|Šírenie strachu a neistoty.
Futures|Zmluva na cenu aktíva, umožňuje short a páku.
Gas|Poplatok za transakciu na blockchaine.
HODL|Držať a nepredávať.
Holder|Držiteľ mince.
Honeypot|Token, ktorý sa dá kúpiť, ale nie predať.
Impermanent loss|Strata poskytovateľa likvidity pri rozídení cien.
Jito|Služba na Solane na posielanie balíkov transakcií s prednosťou.
Kniha objednávok|Zoznam čakajúcich ponúk na kúpu a predaj.
Korelácia|Ako veľmi sa dve ceny hýbu spolu (−1 až 1).
KYC|Overenie totožnosti na burze.
Likvidácia|Nútené uzavretie pozície s pákou po strate vkladu.
Likvidita|Koľko sa dá obchodovať bez veľkého pohnutia ceny.
Limitný príkaz|Obchod iba za zvolenú alebo lepšiu cenu.
Long|Pozícia, ktorá zarába na raste.
MACD|Indikátor sily trendu z dvoch priemerov.
Market cap|Cena × počet tokenov v obehu.
Market príkaz|Okamžitý obchod za aktuálne ponuky.
MEV|Zárobok na poradí transakcií v bloku.
MiCA|Nariadenie EÚ o trhoch s kryptoaktívami.
Mint|Adresa tokenu; aj vytváranie nových tokenov.
Objem (volume)|Koľko sa zobchodovalo za obdobie.
Opcia|Právo kúpiť alebo predať za dohodnutú cenu.
Páka (leverage)|Obchodovanie s násobkom vlastného vkladu.
Paper trading|Obchodovanie nanečisto s virtuálnymi peniazmi.
Peňaženka|Aplikácia alebo zariadenie s kľúčmi k minciam.
Podpora|Cenové pásmo, kde pád opakovane zastal.
Pool|Fond likvidity na DEX.
Pozícia|Otvorený, ešte neuzavretý obchod.
Pump and dump|Umelé vyhnanie ceny a následný výpredaj.
RPC|Server, cez ktorý aplikácia komunikuje s blockchainom.
Resistance (odpor)|Cenové pásmo, cez ktoré sa rast nevie dostať.
RSI|Číslo 0 až 100 o sile nedávnych pohybov.
R:R|Pomer možného zisku a rizika.
Rug pull|Tvorca vyberie likviditu a zmizne.
Satoshi|Stomilióntina bitcoinu.
Seed fráza|12 alebo 24 slov na obnovu peňaženky. Nikomu nedávať.
Short|Pozícia, ktorá zarába na poklese.
Slippage (sklz)|Rozdiel medzi čakanou a skutočnou cenou.
Sniper|Program, ktorý kupuje nové mince v prvých sekundách.
Spot|Obchod so skutočnou mincou, bez futures.
Spread|Rozdiel medzi bid a ask.
Stablecoin|Token viazaný na menu, najčastejšie dolár.
Staking|Uzamknutie alebo delegovanie mincí za odmenu.
Stop-loss|Predaj pri dosiahnutí ceny, kde priznáš chybu.
Swap|Výmena jedného tokenu za druhý.
Take-profit|Predaj na vybratie zisku.
Trailing stop|Stop, ktorý sa posúva hore za cenou.
VaR|Odhad najväčšej bežnej straty za obdobie.
Volatilita|Ako prudko sa cena mení.
Whale|Držiteľ s veľkým množstvom mince.`.split("\n").map(x=>x.split("|")).sort((a,b)=>a[0].localeCompare(b[0],"sk"));

let done={};
try{done=JSON.parse(localStorage.getItem("lekcie")||"{}")||{};}catch(e){}

function learnPage(part){
  const i=LESSONS.findIndex(l=>l.id===part);
  if(part==="hra") return `<a class="back" href="#ucenie">← Všetky lekcie</a><div id="game">${gameHtml()}</div>`;
  if(part==="slovnik")
    return `<a class="back" href="#ucenie">← Všetky lekcie</a><div class="card"><h2>Slovník pojmov</h2><input id="find" placeholder="Hľadaj pojem, napr. spread" aria-label="Hľadaj pojem"><dl id="words">${WORDS.map(([a,b])=>`<div class="word"><dt>${a}</dt><dd>${b}</dd></div>`).join("")}</dl></div>`;
  if(i<0){
    const n=LESSONS.filter(l=>done[l.id]).length;
    let h=`<div class="hero"><span class="mute">Tvoj pokrok</span><div class="big">${n} z ${LESSONS.length}</div><div class="bar"><i style="width:${n/LESSONS.length*100}%"></i></div><p class="mute">Lekcia je hotová, keď v teste odpovieš správne na všetky otázky.</p></div>
      <a class="lesson card" href="#ucenie/hra"><span>🎮 Hra na grafoch: kúpiť, počkať či predať?</span><span>→</span></a>`;
    for(const g of [...new Set(LESSONS.map(l=>l.group))])
      h+=`<div class="card"><h2>${g}</h2>${LESSONS.filter(l=>l.group===g).map(l=>`<a class="lesson" href="#ucenie/${l.id}"><span>${done[l.id]?"✅":"📘"} ${l.title}</span><span class="mute">${l.min} min</span></a>`).join("")}</div>`;
    return h+`<div class="card"><h2>Slovník</h2><a class="lesson" href="#ucenie/slovnik"><span>📖 Odborné výrazy</span><span class="mute">${WORDS.length}</span></a></div>
      <p class="mute">Vzdelávací obsah, nie investičné poradenstvo. Zisk nikto nemôže zaručiť.</p>`;
  }
  const l=LESSONS[i], next=LESSONS[i+1];
  return `<a class="back" href="#ucenie">← Všetky lekcie</a><article class="card text"><h2>${l.title}</h2>${l.body()}</article>${calcHtml(l.id)}${l.id==="riziko"?calcHtml("riziko2"):""}
  <div class="card" id="quiz" data-id="${l.id}"><h2>Otestuj sa</h2>${l.quiz.map((q,n)=>`<div class="q" data-q="${n}"><p><b>${q.q}</b></p>${q.a.map((a,k)=>`<button type="button" class="pick" data-a="${k}">${a}</button>`).join("")}<p class="mute why"></p></div>`).join("")}</div>
  ${next?`<a class="lesson card" href="#ucenie/${next.id}"><span>Ďalej: ${next.title}</span><span>→</span></a>`:`<a class="lesson card" href="#hlavne"><span>Vyskúšaj si to v Tréningu</span><span>→</span></a>`}`;
}

document.addEventListener("click",e=>{
  const b=e.target.closest("#quiz [data-a]");
  if(!b) return;
  const box=b.closest("#quiz"), l=LESSONS.find(x=>x.id===box.dataset.id), block=b.closest(".q"), q=l.quiz[block.dataset.q], good=+b.dataset.a===q.ok;
  block.querySelectorAll("button").forEach(x=>x.classList.remove("good","bad"));
  b.classList.add(good?"good":"bad");
  block.querySelector(".why").textContent=good?"✓ Správne. "+q.why:"✗ Skús to znova.";
  if(box.querySelectorAll("button.good").length===l.quiz.length){
    done[l.id]=1;
    try{localStorage.setItem("lekcie",JSON.stringify(done));}catch(err){}
  }
});
document.addEventListener("input",e=>{
  if(e.target.id!=="find") return;
  const t=e.target.value.trim().toLocaleLowerCase("sk");
  document.querySelectorAll("#words .word").forEach(w=>w.hidden=!w.textContent.toLocaleLowerCase("sk").includes(t));
});
