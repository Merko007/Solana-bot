const TOKEN="__TOKEN__";
let latest=0, chosen=null, timer=null;
const box=id=>document.getElementById(id);
const pct=x=>`<b class="${cls(x)}">${x>=0?"+":""}${x.toFixed(1)} %</b>`;
async function send(job,quiet){
  const mine=++latest;
  if(!quiet) box("result").innerHTML='<p class="mute">Pracujem…</p>';
  try{
    const r=await fetch("/akcia",{method:"POST",headers:{"Content-Type":"application/json","X-Token":TOKEN},body:JSON.stringify(job)});
    if(!r.ok) throw 0;
    const out=await r.json();
    if(mine!==latest) return;
    if(job.type==="eval"&&!job.quick&&out.type==="error"){
      box("more").textContent="Kontrolu sa nepodarilo doplniť: "+out.message; return;
    }
    show(out);
    if(out.type==="buy"||out.type==="sell") load();
    if(out.type==="eval"&&out.quick) send({type:"eval",pool:out.pool},true);
  }catch(e){if(mine===latest) box("result").innerHTML='<p class="down">Bot neodpovedá. Obnov stránku.</p>';}
}
const usd=x=>"$"+Math.round(x).toLocaleString("sk-SK");
function show(r){
  const out=box("result");
  if(r.type==="error"){out.innerHTML=`<p class="down">${esc(r.message)}</p>`;return;}
  if(r.type==="buy"||r.type==="sell"){out.innerHTML=`<p class="up">${esc(r.message)}</p>`;return;}
  if(r.type==="search"){
    out.innerHTML='<p class="mute">Vyber správnu mincu. Rovnaký názov môžu mať aj podvodné kópie.</p>'+
      r.matches.map((m,i)=>`<button class="pick" data-i="${i}"><b>${esc(m.name)}</b> / ${esc(m.quote)} ${pct(m.change_h24)}<span class="mute"> za 24 h</span><br>$${num(m.price)} · 1 h ${pct(m.change_h1)}${m.own===null?"":" · tvoja pozícia "+pct(m.own)}<br><span class="mute">likvidita ${usd(m.liquidity)} · objem ${usd(m.volume)}<br>adresa ${esc(m.mint.slice(0,6))}…${esc(m.mint.slice(-4))}</span></button>`).join("");
    out.querySelectorAll(".pick").forEach(b=>b.onclick=()=>send({type:"eval",quick:true,pool:r.matches[b.dataset.i].pool}));
    return;
  }
  const typed=box("amount")&&chosen&&chosen.pool===r.pool?box("amount").value:"";
  chosen=r;
  out.innerHTML=`<h2 class="${r.yes?"up":"down"}">${esc(r.name)}: ${r.yes?"ÁNO, spĺňa pravidlá":"NIE, neodporúčam"}${r.quick?" (predbežne)":""}</h2>
    <button type="button" data-chart="${esc(r.pool)}" data-name="${esc(r.name)}">Graf s históriou</button>
    <p class="mute" id="more">${r.quick?"Dopĺňam kontrolu tokenu…":""}</p>
    <p>$${num(r.usd)} · 1 h ${pct(r.change1)} · 24 h ${pct(r.change)}${r.own===null?"":"<br>Tvoja pozícia: "+pct(r.own)}</p>
    <p class="mute">likvidita ${usd(r.liquidity)}</p>
    ${r.pro.map(t=>`<p class="up">✓ ${esc(t)}</p>`).join("")}${r.con.map(t=>`<p class="down">✗ ${esc(t)}</p>`).join("")}
    ${r.own===null?"":`<button type="button" class="sell" data-sell="${esc(r.pool)}" data-name="${esc(r.name)}">Predať, čo mám</button>`}
    <p class="mute">Áno neznamená istý zisk. Nákup a predaj 50 € stojí asi ${eur(r.cost50)}.</p>
    <input id="amount" inputmode="decimal" placeholder="Suma v € (máš ${eur(r.cash)})">
    <button id="buy">Kúpiť</button>`;
  box("amount").value=typed;
  box("buy").onclick=()=>{
    const a=box("amount").value.trim().replace(",",".");
    if(!(Number(a)>=1)){box("amount").placeholder="Zadaj sumu aspoň 1 €";box("amount").value="";return;}
    if(confirm(`Kúpiť ${chosen.name} za ${a} €?`+(chosen.yes?"":" Bot to neodporúča."))) send({type:"buy",pool:chosen.pool,amount:a});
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
function closeSheet(){box("sheet").hidden=true;document.body.style.overflow="";}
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
  if(!b||!confirm(`Predať ${b.dataset.name} za aktuálnu cenu?`)) return;
  openSheet();
  send({type:"sell",pool:b.dataset.sell});
});
box("ask").onsubmit=e=>{e.preventDefault();const t=box("q").value.trim();if(t)send({type:"search",text:t});};
box("q").oninput=()=>{
  clearTimeout(timer);
  const t=box("q").value.trim();
  if(t.length>=3) timer=setTimeout(()=>send({type:"search",text:t},true),500);
};

// ---------- graf mince priamo v aplikácii ----------
const TF=["1m","5m","15m","1h","4h","1D"];
let G=null;
const price=v=>{const a=Math.abs(v);if(!a)return "0";if(a>=1000)return v.toFixed(0);
  return v.toFixed(Math.min(14,Math.max(2,3-Math.floor(Math.log10(a))))).replace(/(\.\d\d\d*?)0+$/,"$1");};
const short=v=>v>=1e6?(v/1e6).toFixed(1)+"M":v>=1e3?(v/1e3).toFixed(1)+"k":v.toFixed(0);
function chartBox(){
  let e=box("chartview");
  if(e) return e;
  e=document.createElement("div"); e.id="chartview"; e.hidden=true;
  e.innerHTML=`<div class="ch-head"><b id="ch-name"></b><button type="button" id="ch-close">Zavrieť</button></div>
  <div class="ch-bar">${TF.map(t=>`<button type="button" data-tf="${t}">${t}</button>`).join("")}</div>
  <div class="ch-bar"><button type="button" id="ch-line">Čiara</button><button type="button" id="ch-log">Log</button><button type="button" id="ch-in">+</button><button type="button" id="ch-out">−</button><button type="button" id="ch-now">Teraz</button></div>
  <div id="ch-info"></div><canvas id="ch-canvas"></canvas><div class="ch-src">dáta: GeckoTerminal · ceny v USD</div>`;
  document.body.appendChild(e);
  box("ch-close").onclick=closeChart;
  e.querySelectorAll("[data-tf]").forEach(b=>b.onclick=()=>{G.tf=b.dataset.tf;reset();loadChart();});
  box("ch-line").onclick=()=>{G.line=!G.line;paint();};
  box("ch-log").onclick=()=>{G.log=!G.log;paint();};
  box("ch-in").onclick=()=>zoom(0.7);
  box("ch-out").onclick=()=>zoom(1.4);
  box("ch-now").onclick=()=>{G.off=0;G.cross=null;paint();};
  const c=box("ch-canvas"), fingers=new Map();
  let start=null, hold=null;
  const at=ev=>{const r=c.getBoundingClientRect();return {x:ev.clientX-r.left,y:ev.clientY-r.top};};
  const gap=()=>{const [a,b]=[...fingers.values()];return Math.hypot(a.x-b.x,a.y-b.y)||1;};
  c.onpointerdown=ev=>{c.setPointerCapture(ev.pointerId);fingers.set(ev.pointerId,at(ev));clearTimeout(hold);
    if(fingers.size===2) start={gap:gap(),show:G.show};
    else{start={x:at(ev).x,off:G.off};G.cross=null;
      hold=setTimeout(()=>{if(start){start.cross=true;G.cross=fingers.get(ev.pointerId);paint();}},300);}
    paint();};
  c.onpointermove=ev=>{if(!fingers.has(ev.pointerId)||!start) return;fingers.set(ev.pointerId,at(ev));
    if(fingers.size===2&&start.gap){G.show=clamp(start.show*start.gap/gap(),20,400);}
    else if(start.cross){G.cross=at(ev);}
    else if(start.x!==undefined){const dx=at(ev).x-start.x;if(Math.abs(dx)>6)clearTimeout(hold);
      G.off=start.off+dx/((c.clientWidth-AXIS)/G.show);}
    paint();};
  c.onpointerup=c.onpointercancel=ev=>{fingers.delete(ev.pointerId);clearTimeout(hold);start=null;older();};
  c.onwheel=ev=>{ev.preventDefault();zoom(ev.deltaY>0?1.2:0.8);};
  return e;
}
const AXIS=78;
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
function reset(){G.rows=[];G.show=70;G.off=0;G.cross=null;G.done=false;G.error="";paint();}
function zoom(f){G.show=clamp(G.show*f,20,400);paint();older();}
function openChart(pool,name){
  chartBox().hidden=false;document.body.style.overflow="hidden";
  G={pool,name,tf:"15m",line:false,log:false,busy:false,seq:0};
  box("ch-name").textContent=name;reset();loadChart();
  clearInterval(G.timer);G.timer=setInterval(()=>loadChart(true),30000);
}
function closeChart(){if(G)clearInterval(G.timer);box("chartview").hidden=true;document.body.style.overflow=box("sheet").hidden?"":"hidden";}
// tlačidlo Späť v telefóne
window.goBack=()=>{if(box("chartview")&&!box("chartview").hidden){closeChart();return true;}if(!box("sheet").hidden){closeSheet();return true;}return false;};
async function loadChart(refresh,before){
  const g=G, tf=g.tf, seq=before?g.seq:++g.seq;
  if(before) g.busy=true;
  let out;
  try{
    const job={type:"ohlcv",pool:g.pool,tf};
    if(before) job.before=before;
    const r=await fetch("/akcia",{method:"POST",headers:{"Content-Type":"application/json","X-Token":TOKEN},body:JSON.stringify(job)});
    out=await r.json();
  }catch(e){out={type:"error",message:"Bot neodpovedá."};}
  if(before) g.busy=false;
  if(g!==G||tf!==g.tf||seq!==g.seq||box("chartview").hidden) return;
  if(out.type!=="ohlcv"){
    g.error=out.message;paint();
    if(!g.rows.length&&!before) setTimeout(()=>{if(g===G&&tf===g.tf&&!g.rows.length&&!box("chartview").hidden)loadChart();},5000);
    return;
  }
  g.error="";
  const map=new Map(g.rows.map(x=>[x[0],x]));
  const had=map.size, last=had?g.rows[had-1][0]:0;
  out.rows.forEach(x=>map.set(x[0],x));
  g.rows=[...map.values()].sort((a,b)=>a[0]-b[0]);
  if(before&&map.size===had) g.done=true;
  if(refresh&&g.off>0) g.off+=g.rows.filter(x=>x[0]>last).length;   // pri prezeraní histórie neposúvať
  paint();
}
function older(){if(G&&!G.busy&&!G.done&&G.rows.length&&G.off+G.show>G.rows.length-5) loadChart(false,G.rows[0][0]);}
function paint(){
  const c=box("ch-canvas"), e=box("chartview");
  if(!c||e.hidden) return;
  e.querySelectorAll("[data-tf]").forEach(b=>b.classList.toggle("on",b.dataset.tf===G.tf));
  box("ch-line").classList.toggle("on",G.line);box("ch-log").classList.toggle("on",G.log);
  const dpr=devicePixelRatio||1, W=c.clientWidth, H=c.clientHeight;
  c.width=W*dpr;c.height=H*dpr;
  const x=c.getContext("2d");x.scale(dpr,dpr);x.font="11px system-ui";x.textBaseline="middle";
  const n=G.rows.length;
  if(!n){x.fillStyle="#93a0b4";x.fillText(G.error?G.error.slice(0,60)+" Skúšam znova…":"Načítavam graf…",12,30);box("ch-info").textContent="";return;}
  G.off=clamp(G.off,-G.show*0.3,Math.max(0,n-10));
  const PW=W-AXIS, step=PW/G.show, end=n-G.off, first=end-G.show;
  const i0=Math.max(0,Math.floor(first)), i1=Math.min(n,Math.ceil(end));
  const view=G.rows.slice(i0,i1); if(!view.length) return;
  let lo=Math.min(...view.map(r=>r[3])), hi=Math.max(...view.map(r=>r[2]));
  const vmax=Math.max(...view.map(r=>r[5]))||1, ph=H-20, vh=ph*0.18, top=8, bottom=ph-vh-6;
  const log=G.log&&lo>0, f=v=>log?Math.log(v):v, back=v=>log?Math.exp(v):v;
  let a=f(lo), b=f(hi); const pad=(b-a)*0.06||Math.abs(b)*0.01||1; a-=pad; b+=pad;
  const Y=v=>top+(b-f(v))/(b-a)*(bottom-top), X=i=>(i-first+0.5)*step;
  x.strokeStyle="#232a36";x.fillStyle="#93a0b4";x.lineWidth=1;
  for(let k=0;k<=5;k++){const v=back(a+(b-a)*k/5), y=Y(v);
    x.beginPath();x.moveTo(0,y);x.lineTo(PW,y);x.stroke();x.fillText(price(v),PW+4,y);}
  const day=G.tf==="1D"||G.tf==="4h";
  const stamp=t=>new Date(t*1000).toLocaleString("sk-SK",day?{day:"numeric",month:"numeric"}:{day:"numeric",month:"numeric",hour:"2-digit",minute:"2-digit"});
  for(let k=0;k<3;k++){const i=Math.floor(first+G.show*(k+0.5)/3); if(G.rows[i]){x.textAlign="center";x.fillText(stamp(G.rows[i][0]),X(i),H-9);x.textAlign="left";}}
  x.save();x.beginPath();x.rect(0,0,PW,ph);x.clip();
  const bw=Math.max(1,step*0.7);
  for(let i=i0;i<i1;i++){const [t,o,h,l,cl,v]=G.rows[i], col=cl>=o?"#089981":"#f23645";
    x.globalAlpha=0.45;x.fillStyle=col;x.fillRect(X(i)-bw/2,ph-v/vmax*vh,bw,v/vmax*vh);x.globalAlpha=1;
    if(!G.line){x.fillRect(X(i)-0.5,Y(h),1,Math.max(1,Y(l)-Y(h)));
      x.fillRect(X(i)-bw/2,Math.min(Y(o),Y(cl)),bw,Math.max(1,Math.abs(Y(o)-Y(cl))));}}
  if(G.line){x.strokeStyle="#3987e5";x.lineWidth=2;x.beginPath();
    for(let i=i0;i<i1;i++){i===i0?x.moveTo(X(i),Y(G.rows[i][4])):x.lineTo(X(i),Y(G.rows[i][4]));}x.stroke();}
  x.restore();
  const lastRow=G.rows[n-1], now=lastRow[4], col=now>=lastRow[1]?"#089981":"#f23645";
  if(Y(now)>=0&&Y(now)<=bottom){x.setLineDash([2,3]);x.strokeStyle=col;x.beginPath();x.moveTo(0,Y(now));x.lineTo(PW,Y(now));x.stroke();x.setLineDash([]);
    x.fillStyle=col;x.fillRect(PW,Y(now)-9,AXIS,18);x.fillStyle="#fff";x.fillText(price(now),PW+4,Y(now));}
  let shown=lastRow;
  if(G.cross){const i=clamp(Math.floor(first+G.cross.x/step),i0,i1-1), y=clamp(G.cross.y,top,bottom);shown=G.rows[i];
    x.setLineDash([4,4]);x.strokeStyle="#93a0b4";x.beginPath();x.moveTo(X(i),0);x.lineTo(X(i),ph);x.moveTo(0,y);x.lineTo(PW,y);x.stroke();x.setLineDash([]);
    x.fillStyle="#3987e5";x.fillRect(PW,y-9,AXIS,18);x.fillStyle="#fff";x.fillText(price(back(b-(y-top)/(bottom-top)*(b-a))),PW+4,y);}
  const [t,o,h,l,cl,v]=shown, ch=(cl/o-1)*100;
  box("ch-info").innerHTML=`${stamp(t)} · O ${price(o)} H ${price(h)} L ${price(l)} C ${price(cl)} <span class="${cls(ch)}">${ch>=0?"+":""}${ch.toFixed(2)} %</span> · objem $${short(v)}`;
}
addEventListener("resize",paint);
document.addEventListener("click",e=>{
  const b=e.target.closest("[data-chart]");
  if(b) openChart(b.dataset.chart,b.dataset.name);
});
