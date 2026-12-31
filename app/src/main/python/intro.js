// Úvodná stránka: po nainštalovaní a po každej aktualizácii.
(function(){
  let version="web";
  try{ if(window.Drax&&Drax.version) version=Drax.version(); }catch(e){}
  try{ if(localStorage.getItem("uvod")===version) return; }catch(e){}
  const page=document.createElement("div");
  page.id="intro"; page.setAttribute("role","dialog"); page.setAttribute("aria-modal","true"); page.setAttribute("aria-label","Úvod do aplikácie Drax");
  page.innerHTML=`<style>
    #intro{position:fixed;inset:0;z-index:50;background:#0b0e13;color:#eef1f6;overflow-y:auto;font:15px/1.55 system-ui,sans-serif;text-align:left}
    #intro .in{display:block;max-width:560px;margin:auto;padding:24px 20px 0}
    #intro h1{display:block;font-size:44px;font-weight:900;letter-spacing:6px;text-align:center;color:#3fbf7f;margin:0 0 4px}
    #intro h2{font-size:17px;color:#8cc0ff;margin:22px 0 6px}
    #intro p,#intro ul{margin:6px 0;color:#c6cdda;text-align:left}#intro ul{padding-left:20px}#intro li{margin-top:4px}#intro b{color:#eef1f6}
    #intro .go{position:sticky;bottom:0;background:#0b0e13;padding:12px 0 calc(16px + env(safe-area-inset-bottom));margin-top:16px}
    #intro button{display:block;width:100%;margin:0;padding:14px;border:0;border-radius:12px;background:#2a6fca;color:#fff;font:700 17px system-ui,sans-serif}
  </style><div class="in"><h1>DRAX</h1><p style="text-align:center">Škola burzy a kryptomien</p>
  <h2>Čo je to za aplikáciu</h2>
  <p>Drax ťa učí, ako funguje burza a kryptomeny. Naučené si hneď vyskúšaš v tréningu s <b>virtuálnymi peniazmi</b>. Skutočné peniaze v aplikácii nie sú.</p>
  <h2>Čo sa tu naučíš</h2>
  <ul><li>ako funguje burza, peňaženka a mince,</li><li>ako čítať grafy a sviečky,</li><li>kedy zvažovať kúpu a kedy predaj,</li><li>ako strážiť riziko, aby si neprišiel o všetko,</li><li>ako spoznať podvody,</li><li>odborné výrazy, dane a pokročilé obchodovanie.</li></ul>
  <h2>Čo je cieľom</h2>
  <p>Prejsť šesť úrovní od <b>úplného začiatočníka po profesionála</b> a vedieť sa rozhodovať s rozumom, nie podľa pocitu.</p>
  <ul><li>Začínaš s <b>0 €</b>.</li><li>Za každú otázku, ktorú po prvý raz zodpovieš správne, získaš <b>5 virtuálnych €</b>.</li><li>Zarobené peniaze použiješ v tréningu.</li></ul>
  <p>Aplikácia zisk nesľubuje a nie je to investičné poradenstvo.</p>
  <div class="go"><button type="button">Pokračovať</button></div></div>`;
  document.body.appendChild(page);
  document.body.style.overflow="hidden";
  page.querySelector("button").onclick=()=>{
    try{localStorage.setItem("uvod",version);}catch(e){}
    page.remove(); document.body.style.overflow="";
  };
})();
