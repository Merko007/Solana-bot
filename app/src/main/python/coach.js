// Sprievodca: vysvetlenie mince, mini test, rozhodovanie pred nákupom a predajom, kalkulačky a hra.
const money=x=>(x<0?"−":"")+Math.abs(x).toFixed(2).replace(".",",")+" €";
const dollars=x=>"$"+Math.round(x).toLocaleString("sk-SK");
const item=(mark,title,value,text)=>`<details class="fact"><summary><span>${mark} ${title}</span><b>${value}</b></summary><p>${text}</p></details>`;

// ---------- vysvetlenie mince ----------
function coinFacts(r){
  const f=r.facts||{}, ratio=f.volume/(r.liquidity||1), out=[];
  out.push(item(r.liquidity>=f.minLiq?"🟢":"🔴","Likvidita",dollars(r.liquidity),
    `Peniaze vo fonde, proti ktorému obchoduješ. Čím menej, tým väčší sklz a tým ľahšie sa cena zmanipuluje. Tréningové pravidlo chce aspoň ${dollars(f.minLiq)}. Príklad: pri likvidite 10 000 $ vie jeden nákup za 1 000 $ pohnúť cenou o desiatky percent.`));
  out.push(item(f.volume>=f.minVol?"🟢":"🔴","Objem za 24 h",dollars(f.volume),
    `Za koľko sa obchodovalo. Je to ${ratio.toFixed(1)}-násobok likvidity. Bez objemu sa ťažko predáva. Veľmi vysoký násobok (nad 20) môže byť aj umelé „točenie“ tými istými peniazmi.`));
  if(f.age!==null) out.push(item(f.age>=24?"🟢":f.age>=2?"🟡":"🔴","Vek fondu",f.age<48?Math.round(f.age)+" h":Math.round(f.age/24)+" dní",
    "Nové mince majú najväčšie pohyby a aj najviac podvodov. Väčšina rug pullov sa stane v prvých hodinách a dňoch."));
  out.push(item(f.buys>f.sells?"🟢":"🔴","Nákupy a predaje za 1 h",`${f.buys} : ${f.sells}`,
    "Počet obchodov, nie suma. Veľa malých nákupov môže prebiť jeden obrovský predaj, preto to nestačí ako jediný dôvod."));
  out.push(item(Math.abs(r.change)<50?"🟡":"🔴","Zmena za 24 h",(r.change>0?"+":"")+r.change.toFixed(1)+" %",
    r.change>100?"Po takom raste mnohí vyberajú zisk. Príklad: kto kúpi po +300 % a cena sa vráti na polovicu, stratí 50 %.":r.change<-30?"Silný pád. „Lacné“ nie je to isté ako „oplatí sa“: minca, ktorá spadla o 90 %, môže spadnúť o ďalších 90 %.":"Pohyb za deň. Sám osebe nehovorí, čo príde."));
  if(f.rsi!==null&&f.rsi!==undefined) out.push(item(f.rsi>70?"🔴":f.rsi<30?"🟡":"🟢","RSI (14)",f.rsi.toFixed(0),
    "Sila nedávnych pohybov od 0 do 100. Nad 70 „prekúpené“ (riziko ochladenia), pod 30 „prepredané“. Nie je to záruka obratu."));
  if(f.trend!==null&&f.trend!==undefined) out.push(item(f.trend?"🟢":"🔴","Krátky trend",f.trend?"rastie":"nerastie",
    "Rastie = cena je nad kĺzavým priemerom EMA9 a ten nad EMA21 (5-minútové sviečky). Otvor graf a over si to aj na 1h."));
  return `<h3>Rozbor mince <span class="mute">ťukni na riadok</span></h3>${out.join("")}
  <h3>Prečo kúpiť</h3>${r.pro.map(t=>`<p class="up">✓ ${esc(t)}</p>`).join("")||'<p class="mute">Nič výrazné.</p>'}
  <h3>Prečo nekúpiť</h3>${r.con.map(t=>`<p class="down">✗ ${esc(t)}</p>`).join("")||'<p class="mute">Pravidlá nenašli prekážku. Riziko straty celej sumy ostáva.</p>'}`;
}

// ---------- plán nákupu ----------
function tradeResult(c,amount,ratio){          // výsledok, keď je trhová cena ratio × nákupná
  const sold=amount*ratio*(1-c.slip);
  return sold*(1-c.fee)-c.net-amount-(amount*c.fee+c.net);
}
function planText(c,amount,equity,free){
  if(!(amount>=1)) return '<p class="mute">Zadaj sumu a ukážem ti, čo sa môže stať.</p>';
  const stop=tradeResult(c,amount,1-c.stop), take=tradeResult(c,amount,1+c.stop*c.reward);
  const even=(amount*(1+c.fee)+2*c.net)/(amount*(1-c.slip)*(1-c.fee))*(1+c.slip)-1;
  const share=equity>0?-stop/equity*100:0, rr=take/-stop;
  return `<table>${tr("Na nule si až po raste o",(even*100).toFixed(1)+" %")}
    ${tr(`Ak klesne na stop (−${(c.stop*100).toFixed(0)} %)`,`<span class="down">${money(stop)}</span>`)}
    ${tr(`Ak dosiahne cieľ (+${(c.stop*c.reward*100).toFixed(0)} %)`,`<span class="up">+${money(take)}</span>`)}
    ${tr("Ak padne na nulu",`<span class="down">${money(-amount-amount*c.fee-c.net)}</span>`)}
    ${tr("Zisk k riziku",rr.toFixed(1)+" : 1")}</table>
    <p class="${share>2?"down":"mute"}">Na stope prídeš o ${share.toFixed(1)} % účtu.${share>2?" To je viac ako odporúčané 1 až 2 %, zváž menšiu sumu.":" To je v rozumnej hranici."}</p>
    <p class="mute">${free?"Máš zapnuté „predávam sám“: stop ani cieľ za teba nikto nevykoná.":"Stop ani cieľ nie sú zaručené: pri prudkom páde sa predá aj oveľa nižšie."}</p>`;
}

// ---------- mini test o minci ----------
function coinQuiz(r){
  const f=r.facts||{}, c=last&&last.costs, q=[];
  q.push({q:`Kúpil by si teraz ${r.name}?`,a:["Áno, s plánom a malou sumou","Nie, počkám alebo vynechám"],ok:r.yes?0:1,
    why:r.yes?"Pravidlá nenašli prekážku. Stále len s vopred určeným stopom.":"Proti: "+r.con.join("; ")+"."});
  q.push({q:`Likvidita je ${dollars(r.liquidity)}. Je to podľa tréningového pravidla dosť?`,a:["Áno","Nie"],ok:r.liquidity>=f.minLiq?0:1,
    why:`Hranica je ${dollars(f.minLiq)}. Pri nízkej likvidite sa zle predáva.`});
  if(c){const loss=Math.round(50*c.stop*100)/100;
    q.push({q:`Kúpiš za 50 € a cena klesne o ${(c.stop*100).toFixed(0)} %. Koľko stratíš bez poplatkov?`,a:[money(loss*2),money(loss),money(loss/5)],ok:1,
      why:`50 € × ${(c.stop*100).toFixed(0)} % = ${money(loss)}. Poplatky a sklz stratu ešte zväčšia.`});}
  if(f.rsi!==null&&f.rsi!==undefined) q.push({q:`RSI je ${f.rsi.toFixed(0)}. Čo to znamená?`,a:["Nedávne rasty boli veľmi silné","Nedávne poklesy boli veľmi silné","Ani jeden extrém"],
    ok:f.rsi>70?0:f.rsi<30?1:2,why:"Nad 70 prevládali rasty, pod 30 poklesy."});
  q.push({q:`Za hodinu bolo ${f.buys} nákupov a ${f.sells} predajov. Čo je pravda?`,a:["Cena určite porastie","Je to iba jeden z údajov, nie istota"],ok:1,
    why:"Jeden veľký predaj prebije stovky malých nákupov."});
  return q;
}
let quizzes={};
function quizHtml(id,list){
  quizzes[id]=list;
  return `<div class="miniq" data-quiz="${id}">${list.map((q,n)=>`<div class="q" data-q="${n}"><p><b>${esc(q.q)}</b></p>${q.a.map((a,k)=>`<button type="button" class="pick" data-a="${k}">${esc(a)}</button>`).join("")}<button type="button" data-verify disabled>Skontrolovať</button><p class="mute why"></p></div>`).join("")}<p class="score"></p></div>`;
}
document.addEventListener("click",e=>{
  const b=e.target.closest(".miniq [data-a], .miniq [data-verify]");
  if(!b) return;
  const wrap=b.closest(".miniq"), block=b.closest(".q"), q=quizzes[wrap.dataset.quiz][block.dataset.q];
  if(block.dataset.done) return;
  const options=[...block.querySelectorAll("[data-a]")], check=block.querySelector("[data-verify]");
  if(b.dataset.a!==undefined){                      // najprv výber, potom overenie
    options.forEach(x=>x.classList.toggle("on",x===b)); check.disabled=false; return;
  }
  const chosen=options.findIndex(x=>x.classList.contains("on")), good=chosen===q.ok;
  block.dataset.done=good?"1":"0";
  options[chosen].classList.add(good?"good":"bad"); options[q.ok].classList.add("good");
  check.hidden=true;
  block.querySelector(".why").textContent=(good?"✓ Správne. ":"✗ Nie celkom. ")+q.why;
  const all=[...wrap.querySelectorAll(".q")];
  if(all.every(x=>x.dataset.done)) wrap.querySelector(".score").innerHTML=`<b>Výsledok: ${all.filter(x=>x.dataset.done==="1").length} z ${all.length}</b>`;
});

// ---------- rozhodnutie pred nákupom a predajom ----------
const BUY_WHY=[["Trend rastie","Dobrý dôvod, ak to vidno aj na dlhšom rámci. Nekupuj tesne pod odporom."],
  ["Prielom s objemom","Dobrý dôvod, ak sviečka zavrela nad odporom. Stop patrí späť pod prelomenú úroveň."],
  ["Niekto ju odporúča","Pozor: kto odporúča, často už vlastní a chce predať. Over si mincu sám."],
  ["Bojím sa, že to zmeškám","To je FOMO, najčastejšia cesta ku kúpe na vrchole. Skús počkať 15 minút."],
  ["Skúšam a učím sa","Na to je tréning. Zapíš si, čo čakáš, a potom porovnaj."]];
const SELL_WHY=[["Dosiahla môj cieľ","Dodržal si plán. Môžeš predať aj len na cieli a ďalší obchod plánovať odznova."],
  ["Prišla na môj stop","Správne: malá strata je cena za to, že nepríde veľká."],
  ["Slabne (nižší vrchol, objem)","Rozumné, ak to vidno na grafe a nie je to jedna červená sviečka."],
  ["Zľakol som sa","Ak cena nie je na stope a plán platí, je to emócia. Nabudúce si stop urči vopred."],
  ["Chcem hotovosť inam","V poriadku, len počítaj s tým, že každá výmena stojí poplatky a sklz."]];
const reasons=list=>`<p><b>Prečo to robíš?</b></p>${list.map((x,i)=>`<button type="button" class="pick" data-why="${i}">${x[0]}</button>`).join("")}<p class="mute" id="whytext"></p>`;

function ask(title,body,list,label,cls,run){
  const out=box("result"); out.dataset.pool="";
  out.innerHTML=`<h2>${esc(title)}</h2>${body}${reasons(list)}<button type="button" id="go" class="${cls}" disabled>Najprv vyber dôvod</button><button type="button" class="second" id="cancel">Zrušiť</button>`;
  let chosenWhy=null;
  out.querySelectorAll("[data-why]").forEach(b=>b.onclick=()=>{
    chosenWhy=list[b.dataset.why];
    out.querySelectorAll("[data-why]").forEach(x=>x.classList.toggle("on",x===b));
    box("whytext").textContent=chosenWhy[1];
    box("go").disabled=false; box("go").textContent=label;
  });
  box("go").onclick=()=>run(chosenWhy);
  box("cancel").onclick=closeSheet;
  box("sheet").scrollTop=0;
}
let lastLesson="";
function askBuy(coin,amount){
  const c=last.costs, warn=coin.yes?"":`<p class="warn">Bot túto mincu neodporúča: ${esc(coin.con.join("; "))}</p>`;
  ask(`Kúpiť ${coin.name} za ${money(amount)}?`,warn+planText(c,amount,last.equity,last.learning&&last.learning.myexit),BUY_WHY,"Potvrdiť nákup","",why=>{
    lastLesson=`Dôvod nákupu: ${why[0]}. ${why[1]}`;
    send({type:"buy",pool:coin.pool,amount:String(amount)});
  });
}
function askSell(pool,name){
  openSheet();
  const p=last&&last.positions.find(x=>x.pool===pool), c=last&&last.costs;
  let body="";
  if(p&&c){
    const paid=p.value-p.pnl;                       // nákup aj s poplatkom
    const at=m=>p.qty*p.price*m*(1-c.slip)*(1-c.fee)-c.net-paid;
    const line=(t,m)=>tr(t,`<span class="${at(m)>=0?"up":"down"}">${sign(at(m))}</span>`);
    body=`<table>${tr("Nákupná cena",num(p.entry)+" €")}${tr("Cena teraz",num(p.price)+" €")}${line("Ak predáš teraz (po nákladoch)",1)}
      ${line("Ak ešte vzrastie o 10 % a predáš",1.1)}${line("Ak klesne o 10 % a predáš",.9)}${line("Ak klesne o 50 %",.5)}</table>
      <p class="mute">Nikto nevie, ktorá z možností príde. Porovnaj s plánom, ktorý si mal pri nákupe.</p>`;
  }
  ask(`Predať ${name}?`,body,SELL_WHY,"Potvrdiť predaj","sell",why=>{
    lastLesson=`Dôvod predaja: ${why[0]}. ${why[1]}`;
    send({type:"sell",pool});
  });
}
function recap(r){
  return `<p class="up">${esc(r.message)}</p><div class="card"><h2>Čo si z toho vziať</h2><p>${esc(lastLesson)}</p><p class="mute">Dobré rozhodnutie môže skončiť stratou a zlé ziskom. Hodnoť, či si dodržal plán.</p></div>
  <a class="lesson" href="#ucenie/${r.type==="buy"?"predat":"riziko"}"><span>${r.type==="buy"?"Teraz si priprav predaj":"Zopakuj si riadenie rizika"}</span><span>→</span></a>`;
}

// ---------- kalkulačky v lekciách ----------
const slider=(k,label,min,max,value,step=1)=>`<label class="slide"><span>${label}: <b data-show="${k}"></b></span><input type="range" name="${k}" min="${min}" max="${max}" step="${step}" value="${value}"></label>`;
const CALCS={
  riziko:{title:"Kalkulačka veľkosti nákupu",
    fields:slider("acc","Účet (€)",100,5000,500,100)+slider("risk","Riziko (%)",0.5,10,1,0.5)+slider("stop","Stop pod nákupom (%)",2,50,10),
    out:v=>{const loss=v.acc*v.risk/100, size=Math.min(loss/(v.stop/100),v.acc);
      return `Kúp najviac za <b>${money(size)}</b>. Na stope stratíš ${money(size*v.stop/100)}.${v.risk>2?" <span class='down'>Riziko nad 2 % je veľa.</span>":""}<br>10 takých strát po sebe zoberie ${((1-Math.pow(1-v.risk/100,10))*100).toFixed(0)} % účtu.`;}},
  predat:{title:"Skúšač posuvného stopu",
    fields:slider("buy","Nákup",50,200,100,5)+slider("peak","Najvyššia cena po nákupe",50,500,150,5)+slider("trail","Posun stopu (%)",2,40,5),
    out:v=>{const top=Math.max(v.peak,v.buy), stop=top*(1-v.trail/100), res=(stop/v.buy-1)*100;
      return `Predaj sa spustí pri <b>${stop.toFixed(1)}</b>, teda <b class="${res>=0?"up":"down"}">${res>=0?"+":""}${res.toFixed(1)} %</b> bez nákladov.<br><span class="mute">Malý posun vyhodí pri bežnom výkyve, veľký vráti viac zisku.</span>`;}},
  hlava:{title:"Koľko stojí časté obchodovanie",
    fields:slider("size","Suma obchodu (€)",10,500,50,10)+slider("cost","Náklady tam aj späť (%)",0.5,10,3.6,0.1)+slider("n","Obchodov za mesiac",1,300,60),
    out:v=>`Len na nákladoch zaplatíš asi <b class="down">${money(v.size*v.cost/100*v.n)}</b> mesačne.`},
  riziko2:{title:"Koľko treba na vyrovnanie straty",
    fields:slider("loss","Strata (%)",5,95,50,5),
    out:v=>`Na pôvodnú sumu potrebuješ <b>+${(v.loss/(100-v.loss)*100).toFixed(0)} %</b>.`}
};
function calcHtml(id){
  const c=CALCS[id];
  return c?`<div class="card calc" data-calc="${id}"><h2>🧮 ${c.title}</h2>${c.fields}<p class="result"></p></div>`:"";
}
function runCalc(el){
  const v={};
  el.querySelectorAll("input").forEach(i=>{v[i.name]=+i.value; el.querySelector(`[data-show="${i.name}"]`).textContent=i.value;});
  el.querySelector(".result").innerHTML=CALCS[el.dataset.calc].out(v);
}
document.addEventListener("input",e=>{const c=e.target.closest(".calc"); if(c) runCalc(c);});

// ---------- hra: kúpiť, počkať alebo predať ----------
// p = ceny, ktoré vidíš, next = čo prišlo potom, ok = rozumná odpoveď (0 kúpiť, 1 počkať, 2 predať)
const GAME=[
  {t:"Nemáš nič. Rastový trend a návrat k predošlému vrcholu s prvou zelenou sviečkou.",p:[10,14,13,19,24,21,20,23],next:[23,28,31,35],ok:0,why:"Trend, návrat a potvrdenie: je kde dať stop aj cieľ."},
  {t:"Nemáš nič. Cena za chvíľu vystrelila niekoľkonásobne.",p:[10,11,12,14,20,31,47,66],next:[66,48,37,30],ok:1,why:"Naháňanie po raste. Stop by musel byť veľmi ďaleko."},
  {t:"Vlastníš mincu. Prvý raz urobila nižšie dno po sérii nižších vrcholov.",p:[20,30,27,34,29,32,27,24],next:[24,19,16,12],ok:2,why:"Štruktúra trendu sa zlomila."},
  {t:"Nemáš nič. Cena stále klesá, práve je „lacná“.",p:[40,35,37,30,32,25,26,20],next:[20,17,18,13],ok:1,why:"Padajúci nôž. Počkaj, kým vznikne vyššie dno."},
  {t:"Nemáš nič. Bočný pohyb a teraz silná sviečka nad odpor.",p:[14,19,15,19,16,20,19,26],next:[26,25,30,34],ok:0,why:"Prielom. Stop patrí späť pod prelomenú úroveň."},
  {t:"Nemáš nič. Cena je presne v strede bočného pásma.",p:[20,26,21,25,20,26,21,23],next:[23,21,25,22],ok:1,why:"V strede pásma nie je výhoda: stop aj cieľ sú blízko."},
  {t:"Nemáš nič. Vyzerá to ako prielom.",p:[14,19,15,19,16,20,19,23],next:[23,18,16,15],ok:0,why:"Rozhodnutie podľa údajov bolo rozumné, no prielom bol falošný. Preto existuje stop."},
  {t:"Vlastníš mincu so ziskom. Trend pokračuje, dná sa zvyšujú.",p:[10,13,12,16,15,20,19,24],next:[24,23,28,31],ok:1,why:"Plán platí: drž a posúvaj stop pod posledné dno."}
];
let round=0, points=0, answered=null;
function gameHtml(){
  if(round>=GAME.length) return `<div class="card"><h2>Koniec hry</h2><p class="big">${points} z ${GAME.length}</p><p class="mute">Skutočný trh je ťažší: tvary nebývajú také čisté.</p><button type="button" data-game="again">Hrať znova</button></div>`;
  const g=GAME[round], shown=answered===null?g.p:g.p.concat(g.next.slice(1));
  const names=["Kúpiť","Počkať / držať","Predať"];
  return `<div class="card"><h2>Situácia ${round+1} z ${GAME.length} <span class="mute">body ${points}</span></h2><p>${g.t}</p><div class="fig">${sketch(path(shown),{label:"Situácia na grafe"})}</div>
  ${names.map((n,i)=>`<button type="button" class="pick ${answered===null?"":i===g.ok?"good":i===answered?"bad":""}" data-game="${i}">${n}</button>`).join("")}
  ${answered===null?"":`<p>${answered===g.ok?"✓ Správne.":"✗ Rozumnejšie bolo: "+names[g.ok]+"."} ${g.why}</p><button type="button" data-game="next">Ďalšia situácia</button>`}</div>`;
}
document.addEventListener("click",e=>{
  const b=e.target.closest("[data-game]");
  if(!b) return;
  const v=b.dataset.game;
  if(v==="again"){round=0;points=0;answered=null;}
  else if(v==="next"){round++;answered=null;}
  else{ if(answered!==null) return; answered=+v; if(answered===GAME[round].ok) points++; }
  box("game").innerHTML=gameHtml();
});
