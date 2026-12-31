const TOKEN="__TOKEN__";
let latest=0, chosen=null, timer=null;
const box=id=>document.getElementById(id);
const pct=x=>`<b class="${cls(x)}">${x>=0?"+":""}${x.toFixed(1)} %</b>`;
async function send(job,quiet){
  const mine=++latest;
  if(!quiet){
    if(job.type==="eval") sheetChart(job.pool);
    else{box("result").dataset.pool="";box("result").innerHTML='<p class="mute">Pracujem…</p>';}
  }
  try{
    const r=await fetch("/akcia",{method:"POST",headers:{"Content-Type":"application/json","X-Token":TOKEN},body:JSON.stringify(job)});
    if(!r.ok) throw 0;
    const out=await r.json();
    if(mine!==latest) return;
    if(job.type==="eval"&&!job.quick&&out.type==="error"){
      box("more").textContent="Kontrolu sa nepodarilo doplniť: "+out.message; if(chosen&&chosen.showQuiz) chosen.showQuiz(); return;
    }
    if(job.type==="eval"&&out.type==="error"&&box("rbody")){box("rbody").innerHTML=`<p class="down">${esc(out.message)}</p>`;return;}
    show(out);
    if(out.type==="buy"||out.type==="sell") load();
    if(out.type==="eval"&&out.quick) send({type:"eval",pool:out.pool},true);
  }catch(e){if(mine===latest) box("result").innerHTML='<p class="down">Bot neodpovedá. Obnov stránku.</p>';}
}
const usd=x=>"$"+Math.round(x).toLocaleString("sk-SK");
function show(r){
  const out=box("result");
  if(r.type!=="eval") out.dataset.pool="";
  if(r.type==="error"){out.innerHTML=`<p class="down">${esc(r.message)}</p>`;return;}
  if(r.type==="buy"||r.type==="sell"){out.innerHTML=recap(r);return;}
  if(r.type==="search"){
    out.innerHTML='<p class="mute">Vyber správnu mincu. Rovnaký názov môžu mať aj podvodné kópie.</p>'+
      r.matches.map((m,i)=>`<button class="pick" data-i="${i}"><b>${esc(m.name)}</b> / ${esc(m.quote)} ${pct(m.change_h24)}<span class="mute"> za 24 h</span><br>$${num(m.price)} · 1 h ${pct(m.change_h1)}${m.own===null?"":" · tvoja pozícia "+pct(m.own)}<br><span class="mute">likvidita ${usd(m.liquidity)} · objem ${usd(m.volume)}<br>adresa ${esc(m.mint.slice(0,6))}…${esc(m.mint.slice(-4))}</span></button>`).join("");
    out.querySelectorAll(".pick").forEach(b=>b.onclick=()=>send({type:"eval",quick:true,pool:r.matches[b.dataset.i].pool}));
    return;
  }
  const typed=box("amount")&&chosen&&chosen.pool===r.pool?box("amount").value:"";
  chosen=r;
  sheetChart(r.pool,r.name);
  box("rhead").innerHTML=`<h2 class="${r.yes?"up":"down"}">${esc(r.name)}: ${r.yes?"ÁNO, spĺňa pravidlá":"NIE, neodporúčam"}${r.quick?" (predbežne)":""}</h2>`;
  const test=box("coinquiz")&&out.dataset.quiz===r.pool&&box("coinquiz").querySelector(".miniq")?box("coinquiz").innerHTML:"";
  box("rbody").innerHTML=`<p class="mute" id="more">${r.quick?"Dopĺňam kontrolu tokenu a graf…":""}</p>
    <p>$${num(r.usd)} · 1 h ${pct(r.change1)} · 24 h ${pct(r.change)}${r.own===null?"":"<br>Tvoja pozícia: "+pct(r.own)}</p>
    ${coinFacts(r)}
    ${r.own===null?"":`<button type="button" class="sell" data-sell="${esc(r.pool)}" data-name="${esc(r.name)}">Predať, čo mám</button>`}
    <h3>Vyskúšaj si nákup</h3>
    <input id="amount" inputmode="decimal" aria-label="Suma v eurách" placeholder="Suma v € (máš ${eur(r.cash)})">
    <div class="ranges">${[10,25,50].map(x=>`<button type="button" data-quick="${x}">${x} €</button>`).join("")}</div>
    <div id="plan"></div>
    <button id="buy">Kúpiť nanečisto</button>
    <h3>Mini test o tejto minci</h3><div id="coinquiz"></div>`;
  box("amount").value=typed;
  const plan=()=>{if(last&&last.costs) box("plan").innerHTML=planText(last.costs,Number(box("amount").value.replace(",",".")),last.equity,last.learning&&last.learning.myexit);};
  box("amount").oninput=plan; plan();
  box("rbody").querySelectorAll("[data-quick]").forEach(x=>x.onclick=()=>{box("amount").value=x.dataset.quick;plan();});
  out.dataset.quiz=r.pool;
  const quiz=()=>{box("coinquiz").innerHTML=test||quizHtml("coin",coinQuiz(r));};
  if(r.quick){box("coinquiz").innerHTML='<p class="mute">Pripravujem otázky…</p>';r.showQuiz=quiz;} else quiz();
  box("buy").onclick=()=>{
    const a=Number(box("amount").value.trim().replace(",","."));
    if(!(a>=1)){box("amount").placeholder="Zadaj sumu aspoň 1 €";box("amount").value="";return;}
    if(last&&last.costs) askBuy(chosen,a);
  };
}
box("app").addEventListener("click",e=>{
  const a=e.target.closest("[data-pool]");
  if(!a) return;
  e.preventDefault();
  send({type:"eval",quick:true,pool:a.dataset.pool});
  openSheet();
});
function openSheet(){box("sheet").hidden=false;document.body.style.overflow="hidden";box("sheet").scrollTop=0;}
function closeSheet(){
  box("sheet").hidden=true;document.body.style.overflow="";
  const c=box("rchart"); if(c){c.innerHTML="";box("result").dataset.pool="";c.id="";}   // zavretý graf nič nesťahuje
}
box("app").addEventListener("input",e=>{if(e.target.closest("#settings,#money")) dirty=true;});
box("app").addEventListener("submit",async e=>{
  if(e.target.id!=="settings") return;
  e.preventDefault();
  const job={type:"settings"};
  new FormData(e.target).forEach((v,k)=>job[k]=v);
  try{
    const r=await fetch("/akcia",{method:"POST",headers:{"Content-Type":"application/json","X-Token":TOKEN},body:JSON.stringify(job)});
    if(!r.ok) throw 0;
    const out=await r.json();
    if(out.type==="error"){box("saved").innerHTML=`<span class="down">${esc(out.message)}</span>`;return;}
    savedText=out.message;dirty=false;document.activeElement.blur();load();
  }catch(err){box("saved").textContent="Neuložené. Obnov stránku a skús znova.";}
});
box("app").addEventListener("submit",async e=>{
  if(e.target.id!=="money") return;
  e.preventDefault();
  const type=(e.submitter&&e.submitter.value)||"deposit", amount=e.target.amount.value.trim();
  if(!amount) return;
  try{
    const r=await fetch("/akcia",{method:"POST",headers:{"Content-Type":"application/json","X-Token":TOKEN},body:JSON.stringify({type,amount})});
    if(!r.ok) throw 0;
    const out=await r.json();
    if(out.type==="error"){box("moneyinfo").innerHTML=`<span class="down">${esc(out.message)}</span>`;return;}
    moneyText=out.message;dirty=false;document.activeElement.blur();load();
  }catch(err){box("moneyinfo").textContent="Nepodarilo sa. Obnov stránku a skús znova.";}
});
box("open").onclick=()=>{openSheet();box("q").focus();};
box("close").onclick=closeSheet;
addEventListener("hashchange",closeSheet);
document.addEventListener("click",e=>{
  const b=e.target.closest("[data-sell]");
  if(b) askSell(b.dataset.sell,b.dataset.name);
});
box("ask").onsubmit=e=>{e.preventDefault();const t=box("q").value.trim();if(t)send({type:"search",text:t});};
box("q").oninput=()=>{
  clearTimeout(timer);
  const t=box("q").value.trim();
  if(t.length>=3) timer=setTimeout(()=>send({type:"search",text:t},true),500);
};

// graf je vidno hneď, bez ďalšieho ťukania
function miniChart(pool,name){
  return `<iframe class="mini" loading="lazy" title="Graf ${esc(name||"mince")}" src="/graf?embed=1&pool=${encodeURIComponent(pool)}"></iframe>`;
}
// pri obnovení údajov sa grafy nechajú na mieste, mení sa iba text okolo nich
function render(app,t,html){
  const next=document.createElement("div"); next.innerHTML=html;
  const shape=n=>[...n.children].map(c=>c.dataset.card||c.className).join("|");
  if(app.dataset.tab===t&&next.querySelector("[data-card]")&&shape(app)===shape(next)){
    const fresh=[...next.children];
    [...app.children].forEach((old,i)=>{
      if(!old.dataset.card) return old.replaceWith(fresh[i]);
      for(const part of [".head",".foot"]) old.querySelector(part).innerHTML=fresh[i].querySelector(part).innerHTML;
    });
  }else{app.dataset.tab=t;app.innerHTML=html;}
}
function levelsOnCharts(app,d){
  for(const p of d.positions){
    const f=app.querySelector(`[data-card="${CSS.escape(p.pool)}"] iframe`);
    if(!f||!p.fx) continue;
    f.levels=p.free?[[p.entry*p.fx,"nákup","#93a0b4"]]:[[p.take*p.fx,"cieľ","#26a69a"],[p.entry*p.fx,"nákup","#93a0b4"],[p.stop*p.fx,"stop","#ef5350"]];
    if(f.contentWindow&&f.contentWindow.setLevels) f.contentWindow.setLevels(f.levels);
  }
}
function sheetChart(pool,name){
  const out=box("result");
  if(out.dataset.pool===pool&&box("rchart")) return;
  out.dataset.pool=pool;
  out.innerHTML=`<div id="rhead"></div><div id="rchart">${miniChart(pool,name)}</div><div id="rbody"><p class="mute">Pracujem…</p></div>`;
}
// právne informácie sa otvárajú cez panel, takže Späť ho vráti presne tam, kde bol
function openView(url){
  closeView();
  const f=document.createElement("iframe"); f.id="view"; f.src=url; f.title="Drax";
  f.style.cssText="position:fixed;inset:0;width:100%;height:100%;border:0;z-index:30;background:#0b0e13";
  document.body.appendChild(f); document.body.style.overflow="hidden";
}
function closeView(){const f=box("view");if(!f)return false;f.remove();document.body.style.overflow=box("sheet").hidden?"":"hidden";return true;}
window.goBack=()=>{if(closeView())return true;if(!box("sheet").hidden){closeSheet();return true;}return false;};
document.addEventListener("click",e=>{
  const a=e.target.closest('a[href^="/pravne"]');
  if(a){e.preventDefault();openView(a.getAttribute("href"));}
});
document.addEventListener("click",async e=>{
  if(e.target.closest("#remove")&&window.Drax) return Drax.deleteAccount();
  const b=e.target.closest("[data-report]");
  if(!b) return;
  const r=await fetch("/akcia",{method:"POST",headers:{"Content-Type":"application/json","X-Token":TOKEN},body:JSON.stringify({type:"report",year:b.dataset.report})});
  const out=await r.json();
  if(out.type==="error") return alert(out.message);
  if(window.Drax) Drax.saveFile(out.name,out.text);
  else{const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([out.text],{type:"text/csv"}));a.download=out.name;a.click();}
});
addEventListener("keydown",e=>{if(e.key==="Escape"&&!box("sheet").hidden)closeSheet();});
document.addEventListener("click",async e=>{
  const b=e.target.closest("[data-learn]");
  if(!b) return;
  await fetch("/akcia",{method:"POST",headers:{"Content-Type":"application/json","X-Token":TOKEN},body:JSON.stringify({type:"learn",key:b.dataset.learn,on:!!b.dataset.on})});
  load();
});
document.addEventListener("click",async e=>{
  const b=e.target.closest("[data-basis]");
  if(!b||!confirm(b.dataset.basis==="open"?`Vložiť ${b.dataset.amount} € virtuálne do basis obchodu?`:"Zavrieť basis obchod?")) return;
  const r=await fetch("/akcia",{method:"POST",headers:{"Content-Type":"application/json","X-Token":TOKEN},body:JSON.stringify({type:"basis",action:b.dataset.basis,amount:b.dataset.amount})});
  const out=await r.json();
  if(out.type==="error") alert(out.message); else load();
});
