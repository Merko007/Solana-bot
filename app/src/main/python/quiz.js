// Úrovne, testy s overením, odmeny 5 € a slovník. Formát otázky:
// "otázka|správna|zlá|zlá|vysvetlenie"   výber jednej
// "#otázka|číslo|vysvetlenie"            napíš číslo
// "*otázka|správna;správna|zlá;zlá|vysvetlenie"   označ všetky správne
const ROUND=30, PASS=24, PAY=5;

const BANK={
1:`Čo určuje cenu na burze?|Posledný uskutočnený obchod medzi kupujúcim a predávajúcim|Rozhodne o nej vláda|Nastaví ju výrobca mince|Cena vzniká z ponuky a dopytu.
Keď chce kupovať viac ľudí ako predávať, cena zvyčajne|rastie|klesá|stojí|Kupujúci musia ponúkať viac.
Čo znamená skratka CEX?|Centralizovaná burza, ktorú vedie firma|Burza bez akejkoľvek firmy|Druh peňaženky|Napríklad Kraken.
Čo znamená DEX?|Decentralizovaná burza na blockchaine|Banka pre kryptomeny|Daňový formulár|Obchoduješ priamo z peňaženky.
Na DEX obchoduješ najčastejšie proti|fondu likvidity|bankárovi|štátu|Vo fonde je zásoba dvoch mincí.
Kto drží tvoje mince na centralizovanej burze?|Burza|Iba ty|Nikto|Preto musíš firme veriť.
Čo je kniha objednávok?|Zoznam ponúk na kúpu a predaj|Účtovníctvo tvorcu mince|Návod k peňaženke|Ukazuje, za koľko kto chce kúpiť a predať.
Ktorý príkaz sa vykoná hneď za aktuálne ponuky?|Market|Limit|Stop-loss pred dosiahnutím ceny|Rýchlosť za cenu istoty o cene.
Čo je sklz (slippage)?|Rozdiel medzi čakanou a skutočnou cenou obchodu|Poplatok za registráciu|Pád celej burzy|Býva veľký pri malej likvidite.
Pri malej likvidite je sklz|väčší|menší|vždy nulový|Málo peňazí vo fonde znamená veľký pohyb ceny.
#Ponuka predaja je 100 € a ponuka kúpy 98 €. Aký veľký je spread v eurách?|2|100 − 98 = 2 €.
Čo je blockchain?|Verejná účtovná kniha vedená mnohými počítačmi|Tajná databáza jednej banky|Aplikácia na grafy|Zápisy sa prakticky nedajú zrušiť.
Ako sa volá vlastná mena siete Solana?|SOL|BTC|USDC|SOL platí aj sieťové poplatky.
Kto môže na Solane vytvoriť token?|Takmer ktokoľvek za pár minút|Iba banky|Iba firma Solana|Preto je toľko bezcenných mincí.
Stablecoin sa snaží držať hodnotu|jedného dolára|jedného bitcoinu|podľa počasia|Ani to však nie je zaručené.
Memecoin má hodnotu hlavne vďaka|záujmu a nálade ľudí|zisku firmy|zásobám zlata|Bez záujmu padne takmer na nulu.
Čo obsahuje peňaženka?|Kľúče, ktorými ovládaš mince|Skutočné mince v telefóne|Eurá z banky|Mince sú zapísané na blockchaine.
Seed fráza slúži na|obnovu celej peňaženky|prihlásenie na sociálnu sieť|výpočet dane|Kto ju má, má tvoje peniaze.
Komu môžeš povedať seed frázu?|Nikomu|Podpore burzy|Kamarátovi na uloženie|Skutočná podpora ju nikdy nepýta.
Čo jednoznačne určuje token?|Adresa (mint)|Meno|Obrázok|Meno sa dá skopírovať.
Sieťový poplatok na Solane je zvyčajne|veľmi malý, zlomok centu|polovica sumy|presne 10 €|Väčšie náklady sú burzový poplatok a sklz.
Dá sa bežná transakcia na blockchaine po potvrdení vrátiť?|Nie, prakticky nie|Áno, tlačidlom späť|Áno, po zavolaní na políciu|Preto si adresu vždy skontroluj.
*Označ všetko, čo patrí medzi kryptomeny alebo tokeny.|SOL;BTC;USDC|EUR;Kraken|Euro je štátna mena a Kraken je burza.
*Čo nikdy neurobíš so seed frázou?|Nepošlem ju správou;Neodfotím ju do galérie|Nezapíšem ju na papier a neschovám|Papier na bezpečnom mieste je v poriadku.
#Ponuka predaja je 2,50 € a ponuka kúpy 2,40 €. Aký je spread v eurách?|0.1|2,50 − 2,40 = 0,10 €.
Čo sa stane s limitným príkazom, ak cena na tvoju úroveň nikdy nepríde?|Nevykoná sa|Vykoná sa za hocijakú cenu|Stratíš peniaze|Limit chráni cenu, nie vykonanie.
Kúpil si mincu a hneď ju predávaš pri nezmenenej cene. Čo sa stane?|Prídeš o spread a poplatky|Zarobíš|Nič nestratíš|Každý obchod niečo stojí.
Falošná „podpora“ ti píše prvá a ponúka pomoc s peňaženkou. Je to|pravdepodobne podvod|bežná služba|povinná kontrola|Podvodníci sa ozývajú sami.
Kde si bezpečne odložíš seed frázu?|Na papier na bezpečnom mieste|Do správy kamarátovi|Do poznámky zdieľanej na internete|Offline sa nedá ukradnúť cez sieť.`,
2:`Sviečka má koľko základných údajov o cene?|Štyri|Jeden|Desať|Otvorenie, maximum, minimum, zatvorenie.
Zelená sviečka znamená, že cena|skončila vyššie, ako začala|skončila nižšie, ako začala|sa nepohla|Telo ide nahor.
Červená sviečka znamená, že cena|skončila nižšie, ako začala|skončila vyššie|bola zakázaná|Predajcovia mali v tom období navrch.
Čo ukazujú knôty?|Najvyššiu a najnižšiu cenu obdobia|Poplatky|Počet majiteľov|Sú to tenké čiary nad a pod telom.
Na grafe 15m trvá jedna sviečka|15 minút|15 sekúnd|15 dní|Časový rámec určuje dĺžku.
Ktorý rámec pozrieš najprv, aby si poznal hlavný smer?|Dlhší|Najkratší|Žiadny|Krátke rámce sú plné šumu.
Kladivo má|dlhý spodný knôt a malé telo hore|dlhé telo bez knôtov|dlhý horný knôt|Kupujúci vrátili cenu hore.
Padajúca hviezda má|dlhý horný knôt|dlhý spodný knôt|žiadne knôty|Cenu hore neudržali.
Doji znamená|nerozhodnosť|istý rast|istý pád|Otvorenie a zatvorenie sú takmer rovnaké.
Objem ukazuje|koľko sa zobchodovalo|koľko stojí minca|koľko je hodín|Stĺpce pod grafom.
Rast s veľkým objemom je oproti rastu s malým|dôveryhodnejší|menej dôveryhodný|úplne rovnaký|Zúčastňuje sa na ňom viac peňazí.
Logaritmická mierka robí rovnakú vzdialenosť pre rovnaké|percento|sumu v eurách|počet dní|Hodí sa pri obrovských rastoch.
Rastový trend má|vyššie vrcholy a vyššie dná|nižšie vrcholy a nižšie dná|rovnaké ceny|Obe musia stúpať.
Klesajúci trend má|nižšie vrcholy a nižšie dná|vyššie dná|iba zelené sviečky|Predajcovia vedú.
Podpora je|pásmo, kde pád opakovane zastal|najvyššia cena dňa|poplatok|Býva tam veľa kupujúcich.
Odpor je|pásmo, cez ktoré sa rast nevie dostať|miesto, kde pád končí|druh príkazu|Býva tam veľa predajcov.
Po prelomení odporu sa z neho často stáva|podpora|nová mena|poplatok|Nie je to však isté.
Falošný prielom je, keď sa cena|hneď vráti späť pod prelomenú čiaru|zdvojnásobí|prestane obchodovať|Preto treba potvrdenie a stop.
Jedna sviečka bez súvislostí je|slabý dôvod na obchod|istý signál|dôkaz podvodu|Záleží na mieste a potvrdení.
#Sviečka otvorila na 10, maximum 16, minimum 8, zatvorila na 14. O koľko percent vzrástla od otvorenia po zatvorenie?|40|(14 − 10) ÷ 10 = 40 %.
#Sviečka má maximum 25 a minimum 20. Aký je jej rozkmit?|5|25 − 20 = 5.
#Cena klesla z 50 na 40. O koľko percent klesla?|20|10 ÷ 50 = 20 %.
#Cena vzrástla z 40 na 50. O koľko percent vzrástla?|25|10 ÷ 40 = 25 %.
#Na grafe 5m je 12 sviečok. Koľko minút predstavujú?|60|12 × 5 = 60.
*Ktoré tvrdenia o sviečke sú pravdivé?|Telo je medzi otvorením a zatvorením;Knôt môže ukazovať odmietnutie ceny|Telo ukazuje počet majiteľov;Zelená sviečka zaručuje ďalší rast|Minulosť nič nezaručuje.
*Čo patrí k rastovému trendu?|Vyššie dná;Vyššie vrcholy|Nižšie vrcholy;Nižšie dná|Rast tvoria stúpajúce vrcholy aj dná.`,
3:`Čo urobíš skôr, než kúpiš?|Určím stop, cieľ a sumu|Pozriem iba na zelené percento|Spýtam sa cudzieho na čete|Plán sa robí bez emócií.
Nákup po návrate v trende znamená|kúpiť po poklese k podpore, keď sa rast potvrdí|kúpiť na samom vrchole|kúpiť pri prudkom páde bez čakania|Stop sa dá dať blízko.
Pri prielome chceš vidieť|zatvorenie nad odporom a vyšší objem|malý objem|dlhý horný knôt pod odporom|Objem dáva prielomu váhu.
FOMO je|strach, že zmeškáš príležitosť|druh indikátora|poplatok burzy|Vedie k nákupu na vrchole.
Minca vyskočila o 300 % za hodinu. Rozumné je|nenaháňať ju|kúpiť za všetko|požičať si a kúpiť|Riziko pádu je veľké.
„Chytať padajúci nôž“ znamená|kupovať počas prudkého pádu bez známky obratu|predávať so ziskom|nastaviť stop|Pád môže pokračovať.
Stop-loss slúži na|obmedzenie straty|zaručenie zisku|zníženie dane|Pri prudkom páde sa však môže vykonať nižšie.
Kam patrí stop pri nákupe od podpory?|Trochu pod podporu|Ďaleko nad nákup|Nikam|Tam nápad prestáva platiť.
Čo urobíš, keď sa cena blíži k stopu?|Nechám ho platiť|Posuniem ho nižšie|Dokúpim dvojnásobok|Posúvanie zväčšuje stratu.
Trailing stop sa posúva|iba hore za cenou|iba dole|podľa hodín|Chráni rozbehnutý zisk.
Delený predaj znamená|predať časť pri cieli a zvyšok nechať|predať susedovi|rozdeliť peňaženku|Časť zisku si zaistíš.
Znakom slabnutia je|nižší vrchol a prelomené posledné dno|vyššie dno|rastúci objem pri raste|Štruktúra trendu sa láme.
Z fondu náhle zmizla likvidita. Urobíš|predám hneď, ak sa dá|počkám týždeň|dokúpim|Môže to byť rug pull.
Obchod skončil stratou, ale dodržal si plán. Bolo to|správne rozhodnutie so zlým výsledkom|vždy chyba|dôvod zdvojnásobiť ďalší|Hodnotí sa postup aj výsledok.
#Kúpil si za 100 €, cena vzrástla o 20 %. Aká je hodnota pred poplatkami?|120|100 × 1,2.
#Nákup 100, vrchol 200, trailing stop 10 %. Pri akej cene predáš?|180|200 − 10 % = 180.
#Nákup 50, vrchol 80, trailing stop 5 %. Pri akej cene predáš?|76|80 × 0,95 = 76.
#Nákupná cena 2,00 a stop 5 % pod ňou. Aká je cena stopu?|1.9|2 × 0,95 = 1,90.
#Vložíš 60 € a stop je 10 %. Koľko eur stratíš na stope bez poplatkov?|6|60 × 0,10.
#Vložíš 40 € a cieľ je +30 %. Koľko eur zarobíš na cieli bez poplatkov?|12|40 × 0,30.
#Poplatky a sklz spolu 4 %. O koľko percent musí cena aspoň vzrásť, aby si bol približne na nule?|4|Rast musí pokryť náklady.
*Čo patrí do kontrolného zoznamu pred nákupom?|Trend na dlhšom rámci;Likvidita;Kde bude stop|Farba loga;Sľub zisku od cudzieho|Rozhodujú údaje, nie vzhľad.
*Kedy je lepšie nekúpiť?|Keď neviem, prečo kupujem;Keď chcem rýchlo vrátiť stratu|Keď mám plán aj stop;Keď je likvidita dostatočná|Emócie sú zlý dôvod.
Limitný príkaz na nákup sa vykoná|iba za zvolenú alebo nižšiu cenu|za akúkoľvek cenu|iba v noci|Môže sa nevykonať vôbec.
Kúpil si bez stopu a minca padá. Čo bola chyba?|Nemal som vopred určené, kde predám|Kúpil som príliš malú sumu|Nesledoval som reklamu|Plán patrí pred nákup.
#Nákup za 20 €, cena klesla o 25 %. Akú hodnotu má pozícia pred poplatkami?|15|20 × 0,75.
#Nákup 10, stop 9, cieľ 13. Koľkokrát je možný zisk väčší ako možná strata?|3|Zisk 3, strata 1.
Cena rastie, ale objem stále klesá. To je|varovanie, že rast slabne|istý signál na nákup|chyba grafu|Menej kupujúcich sa pridáva.`,
4:`Koľko percent účtu sa bežne odporúča riskovať na jeden obchod?|1 až 2 %|20 %|50 %|Séria strát ťa potom nezničí.
Po strate 50 % potrebuješ na vyrovnanie|+100 %|+50 %|+25 %|Zo 100 ostane 50 a to musíš zdvojnásobiť.
Pomer zisku a rizika 3 : 1 znamená|možný zisk je trikrát väčší ako možná strata|vyhráš trikrát zo štyroch|poplatok 3 %|Neznamená to pravdepodobnosť.
Päť memecoinov na Solane je|skoro jedna veľká stávka, lebo padajú spolu|dokonalá ochrana|bez rizika|Sú silno korelované.
Očakávaný výsledok stratégie zahŕňa|úspešnosť aj veľkosť ziskov a strát|iba úspešnosť|iba najväčší zisk|Aj 90 % úspešnosť môže prerábať.
Denný limit straty znamená|po jeho dosiahnutí dnes končím|musím ho dorovnať|zdvojnásobím stávku|Chráni pred pomstou trhu.
Pomsta trhu je|väčšia stávka po strate v emóciách|druh príkazu|odmena burzy|Zvyčajne stratu prehĺbi.
Prílišné obchodovanie spôsobuje hlavne|veľa zaplatených nákladov|isté zisky|nižšie dane|Každý obchod stojí peniaze.
Obchodný denník slúži na|zistenie, čo ti funguje|reklamu|obnovu peňaženky|Zapisuj dôvod, stop, cieľ a výsledok.
S akými peniazmi neobchodovať?|S požičanými a s tými na život|S peniazmi, ktoré môžeš stratiť|S virtuálnymi|Strata by ublížila.
Rug pull je|tvorca vyberie likviditu a zmizne|rýchly zisk|aktualizácia siete|Mincu už nemá kto kúpiť.
Honeypot je token,|ktorý sa dá kúpiť, ale nie predať|ktorý dáva med zadarmo|bez ceny|Cena rastie, lebo nikto nepredá.
Freeze authority umožňuje tvorcovi|zmraziť tvoje tokeny|znížiť poplatky|vrátiť ti peniaze|Zmrazené neprevedieš.
Mint authority umožňuje|vyrobiť ďalšie tokeny a zriediť tvoj podiel|zmeniť cenu SOL|zrušiť blockchain|Preto má byť vypnutá.
Pump and dump je|umelé vyhnanie ceny a predaj neskorým kupcom|dlhodobé sporenie|staking|Posledný platí účet.
Niekto pýta „daň vopred“, aby ti vyplatil zisk. Je to|podvod|bežný postup burzy|zákonná povinnosť voči nemu|Peniaze už neuvidíš.
Dobré skóre na RugCheck je|jedna z kontrol, nie záruka|záruka zisku|povolenie od štátu|Podvod sa môže stať aj tak.
#Účet 500 €, riziko 2 %. Koľko eur môžeš stratiť na obchode?|10|500 × 0,02.
#Účet 500 €, riziko 1 %, stop 10 % pod nákupom. Za koľko eur kúpiš?|50|5 ÷ 0,10.
#Účet 1000 €, riziko 1 %, stop 5 %. Za koľko eur kúpiš?|200|10 ÷ 0,05.
#Účet 200 €, riziko 2 %, stop 8 %. Za koľko eur kúpiš?|50|4 ÷ 0,08.
#Po strate 20 % potrebuješ na vyrovnanie koľko percent?|25|20 ÷ 80.
#Úspešnosť 40 %, zisk 10 €, strata 5 €. Očakávaný výsledok na obchod v eurách?|1|0,4 × 10 − 0,6 × 5 = 1.
#Riskuješ 5 € s pomerom 1 : 3. Koľko eur je cieľový zisk?|15|5 × 3.
*Ktoré sú varovné znaky podvodu?|Garantovaný denný zisk;Žiadosť o seed frázu;Tlak, aby si sa ponáhľal|Vysvetlenie rizika;Možnosť overiť adresu|Podvodníci sľubujú istotu a tlačia na čas.
Po sérii ziskov chceš riskovať desaťnásobok. Je to|nebezpečná prílišná sebadôvera|overený postup|povinné|Séria sa môže kedykoľvek otočiť.
#Účet 300 €, denný limit straty 10 %. Pri akej strate v eurách dnes skončíš?|30|300 × 0,10.`,
5:`EMA dáva väčšiu váhu|novším cenám|najstarším cenám|objemu|Preto reaguje rýchlejšie ako obyčajný priemer.
RSI sa pohybuje od|0 do 100|−1 do 1|1 do 10|Hranice sa bežne berú 30 a 70.
RSI pod 30 sa označuje ako|prepredané|prekúpené|podvod|Neznamená to istý obrat.
MACD vychádza z|rozdielu dvoch kĺzavých priemerov|počtu majiteľov|dane|EMA12 − EMA26.
ATR meria|priemerný rozkmit ceny|smer trendu|poplatky|Hodí sa na vzdialenosť stopu.
Indikátory vo všeobecnosti|meškajú, lebo počítajú z minulosti|poznajú budúcnosť|nahrádzajú stop|Sú to pomôcky.
DCA znamená|pravidelný nákup za rovnakú sumu|predaj všetkého naraz|obchodovanie s pákou|Rozloží nákupné ceny.
Staking prináša odmenu, ale|cena mince môže klesnúť viac|je bez rizika|zaručuje eurá|Odmena je v minci.
Arbitráž zarába na|rozdiele ceny na dvoch miestach|náhode|daniach|Poplatky rozdiel často zjedia.
Basis obchod je kúpa spot a|rovnako veľký short na futures|ďalší nákup spot|požičanie mince kamarátovi|Smer ceny sa vyruší.
Impermanent loss hrozí|poskytovateľovi likvidity|držiteľovi eur|iba burze|Keď sa ceny dvojice rozídu.
Swing trading trvá zvyčajne|dni až týždne|sekundy|desaťročia|Sleduje trend.
Na Slovensku je výmena jednej kryptomeny za inú|zdaniteľná|vždy bez dane|zakázaná|Považuje sa za predaj.
Samotná kúpa a držanie kryptomeny|sa nezdaňuje|sa zdaňuje denne|je zakázaná|Daň vzniká pri predaji či výmene.
Oslobodí ročné držanie kryptomenu od dane na Slovensku (stav 2026)?|Nie|Áno, vždy|Iba v sobotu|Zvýhodnenie neplatí.
Strata z kryptomien sa do ďalšieho roka|neprenáša|prenáša navždy|zdvojnásobí|Stav známy v roku 2026.
MiCA je|nariadenie EÚ o kryptoaktívach|druh mince|indikátor|Upravuje poskytovateľov služieb.
Korelácia 0,9 medzi dvoma mincami znamená, že|sa hýbu veľmi podobne|sa hýbu opačne|nesúvisia|1 je úplne spolu.
VaR 99 % je|odhad straty, ktorú bežne neprekročíš|zaručená najväčšia strata|zisk za rok|Skutočný pád môže byť horší.
Kellyho vzorec s výsledkom pod nulou hovorí|nestavať nič|staviť všetko|zdvojnásobiť|Stratégia nezarába.
#EMA12 je 105 a EMA26 je 100. Aká je hodnota MACD?|5|105 − 100.
#ATR je 3. Stop dáš 2× ATR pod nákup 100. Na akej cene bude?|94|100 − 6.
#Kupuješ za 50 € mesačne. Koľko eur vložíš za rok?|600|12 × 50.
#Staking 6 % ročne z 200 €, cena sa nezmení. Koľko eur pribudne za rok?|12|200 × 0,06.
#Zisk z predaja je 300 € a preukázané výdavky na nákup 250 €. Aký je základ z tohto obchodu v eurách?|50|Príjem 300 mínus výdavky 250.
#Úspešnosť 60 %, pomer zisku a straty 2. Koľko percent vyjde podľa Kellyho? (W − (1−W) ÷ R)|40|0,6 − 0,4 ÷ 2 = 0,4.
*Ktoré tvrdenia o RSI a trende platia?|V silnom trende môže byť RSI dlho nad 70;Samotné RSI nie je dôvod na obchod|RSI nad 70 vždy znamená okamžitý pád;RSI ukazuje likviditu|RSI je iba jeden pohľad.`,
6:`Short zarába, keď cena|klesá|rastie|stojí|Je to stávka na pokles.
Long zarába, keď cena|rastie|klesá|zmizne|Bežný smer nákupu.
Pri páke 10× stačí na stratu vkladu pohyb proti tebe približne|10 %|100 %|1 %|V praxi likvidácia príde aj skôr.
Likvidácia je|nútené uzavretie pozície po strate zábezpeky|výber zisku|predaj firmy|Burza si chráni pôžičku.
Financovanie pri perpetual futures platia|obchodníci medzi sebou|štát|banka držiteľom|Drží cenu futures pri spotovej.
Kladné financovanie zvyčajne znamená, že|longy platia shortom|shorty platia longom|nikto neplatí|Longov je prevaha.
Call opcia je právo|kúpiť za dohodnutú cenu|predať za dohodnutú cenu|hlasovať|Put je právo predať.
Put opcia je právo|predať za dohodnutú cenu|kúpiť za dohodnutú cenu|dostať dividendu|Používa sa aj ako poistka.
Kupujúci opcie môže najviac stratiť|zaplatenú prémiu|neobmedzene|dvojnásobok domu|Predávajúci riskuje viac.
MEV je zárobok na|poradí transakcií v bloku|reklame|stakingu eur|Patrí sem sendvičový útok.
Sendvičový útok znamená, že niekto|nakúpi tesne pred tebou a predá tesne po tebe|ukradne telefón|zmení heslo|Chráni prísny limit sklzu.
Jito na Solane slúži na|balíky transakcií s prednosťou za tip|výpočet dane|kreslenie grafov|Používajú ho profesionáli.
RPC server je|brána, cez ktorú aplikácia komunikuje s blockchainom|druh peňaženky|burzový poplatok|Rýchly server znamená nižšie oneskorenie.
Geyser dodáva|prúd údajov priamo z validátora|seed frázy|eurá|Rýchlejšie ako opakované dopyty.
Zaisťovanie (hedge) znamená|pozíciu, ktorá zníži riziko inej|zdvojnásobenie stávky|predaj peňaženky|Napríklad short proti držanej minci.
Volatilita je|ako prudko sa cena mení|počet búrz|dĺžka adresy|Vyššia volatilita, väčšie riziko.
Drawdown je|pokles účtu od jeho vrcholu|zisk za deň|typ príkazu|Ukazuje, čo stratégia bolí.
Stratégiu treba pred skutočnými peniazmi|otestovať na dostatku obchodov aj s nákladmi|skúsiť hneď s úverom|vybrať podľa reklamy|Malá vzorka klame.
Preučenie stratégie na minulých dátach znamená, že|vyzerá skvele v teste a v praxi zlyhá|je dokonalá|nemá poplatky|Prispôsobila sa náhode.
#Vklad 100 €, páka 5×. Akú veľkú pozíciu ovládaš v eurách?|500|100 × 5.
#Vklad 100 €, páka 5×, cena klesne o 4 % (long). Koľko eur stratíš?|20|500 × 0,04.
#Vklad 50 €, páka 10×, cena stúpne o 3 % (long). Koľko eur zarobíš?|15|500 × 0,03.
#Short 200 € bez páky, cena klesne o 10 %. Koľko eur zarobíš?|20|200 × 0,10.
#Basis: spot 100 € a short 100 €, spot +8 €, short −8 €. Aký je výsledok z pohybu ceny?|0|Smer sa vyruší.
#Financovanie 0,01 % za hodinu zo shortu 1000 €. Koľko eur za 10 hodín?|1|1000 × 0,0001 × 10.
#Účet klesol z 800 € na 600 €. Aký je drawdown v percentách?|25|200 ÷ 800.
*Aké riziká má basis obchod?|Financovanie sa môže otočiť;Short sa dá zlikvidovať;Burza môže zlyhať|Zaručený výnos;Nulové poplatky|Nie je bez rizika.
*Čo robí profesionál?|Vopred určuje riziko;Vedie si denník;Ráta s nákladmi|Ženie sa za stratou;Verí garantovanému zisku|Disciplína je dôležitejšia ako tip.
Vyššia páka znamená, že likvidácia je|bližšie k nákupnej cene|ďalej od nákupnej ceny|nemožná|Stačí menší pohyb proti tebe.
#Pozícia 1000 € s poplatkom 0,1 % pri otvorení aj zavretí. Koľko eur poplatkov zaplatíš spolu?|2|1 € + 1 €.
Slippage limit v peňaženke nastavený veľmi vysoko|uľahčuje sendvičový útok|chráni pred stratou|znižuje poplatky|Útočník má priestor pohnúť cenou.`
};

const LEVELS=[
  {n:"Úplný začiatočník",lessons:["burza","krypto"]},
  {n:"Začiatočník",lessons:["sviecky","trend"]},
  {n:"Mierne pokročilý",lessons:["kupit","predat"]},
  {n:"Pokročilý",lessons:["riziko","hlava","podvody"]},
  {n:"Skúsený",lessons:["indikatory","zarobit","dane"]},
  {n:"Profesionál",lessons:["pokrocile"]}
];
const hash=s=>{let h=5381;for(const c of s)h=(h*33+c.charCodeAt(0))>>>0;return h.toString(36);};
function parse(line,prefix){
  const p=line.replace(/^[#*]/,"").split("|"), id=prefix+":"+hash(p[0]);
  if(line[0]==="#") return {id,type:"num",q:p[0],ok:Number(p[1]),why:p[2]};
  if(line[0]==="*") return {id,type:"multi",q:p[0],right:p[1].split(";"),wrong:p[2].split(";"),why:p[3]};
  return {id,type:"one",q:p[0],right:[p[1]],wrong:p.slice(2,-1),why:p[p.length-1]};
}
const questions={};
function levelQuestions(n){
  if(!questions[n]){
    const fromLessons=LEVELS[n-1].lessons.flatMap(id=>LESSONS.find(l=>l.id===id).quiz)
      .map(q=>({id:"u"+n+":"+hash(q.q),type:"one",q:q.q,right:[q.a[q.ok]],wrong:q.a.filter((x,i)=>i!==q.ok),why:q.why}));
    const seen=new Set();
    questions[n]=BANK[n].split("\n").map(l=>parse(l,"u"+n)).concat(fromLessons).filter(q=>!seen.has(q.id)&&seen.add(q.id));
  }
  return questions[n];
}
// slovník: každý pojem sa pýta dvoma spôsobmi (vybrať a napísať)
const shuffle=a=>{a=a.slice();for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]];}return a;};
const plain=s=>s.toLocaleLowerCase("sk").normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/[^a-z0-9]/g,"");
const accepted=term=>[term,term.replace(/\s*\(.*\)/,""),(term.match(/\((.*)\)/)||[])[1]].filter(Boolean).map(plain);
function wordQuestions(){
  if(!questions.w) questions.w=WORDS.flatMap(([t,d])=>[
    {id:"w:"+hash(t),type:"one",q:`Ktorý pojem znamená: „${d}“`,right:[t],wrong:null,why:t+": "+d},
    {id:"t:"+hash(t),type:"term",q:`Napíš pojem: „${d}“ (začína na ${t[0]}, ${t.length} znakov)`,ok:t,why:t+": "+d}]);
  return questions.w;
}

// ---------- pokrok, peniaze, séria dní ----------
const store=(k,v)=>{try{if(v===undefined) return JSON.parse(localStorage.getItem(k)||"null");localStorage.setItem(k,JSON.stringify(v));}catch(e){return null;}};
const account=()=>(last&&last.user)||"";
const progress=()=>(last&&last.progress)||{paid:[],days:{}};
const pendingKey=()=>"cakaju:"+account();
const solved=()=>new Set((progress().paid||[]).concat((store(pendingKey())||[]).filter(x=>x.ok).map(x=>x.id)));
const countSolved=list=>{const s=solved();return list.filter(q=>s.has(q.id)).length;};
const passed=n=>n<1||countSolved(levelQuestions(n))>=PASS;
const unlocked=n=>n===1||passed(n-1);
const day=back=>{const d=new Date(Date.now()-back*864e5);return d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0");};
function streak(){
  const d=progress().days||{};
  let n=0, i=d[day(0)]?0:1;
  while(d[day(i)]){n++;i++;}
  return n;
}
let sending=false;
async function flush(){              // odpovede sa posielajú botovi; keď nebeží, počkajú
  if(sending||!account()) return;
  sending=true;
  const key=pendingKey();
  try{
    let list=store(key)||[];
    while(list.length){
      const r=await fetch("/akcia",{method:"POST",headers:{"Content-Type":"application/json","X-Token":TOKEN},body:JSON.stringify(Object.assign({type:"answer"},list[0]))});
      const out=await r.json();
      if(out.type!=="answer") break;
      if(last) last.progress=out.progress;
      list=(store(key)||[]).slice(1); store(key,list);
    }
  }catch(e){}
  sending=false;
}
setInterval(flush,5000);
function report(id,ok){
  const key=pendingKey(), list=store(key)||[];
  list.push({id,ok}); store(key,list); flush();
}

// ---------- test ----------
let test=null;
function newTest(which){
  const pool=which==="slovnik"?wordQuestions():which==="mix"?LEVELS.flatMap((l,i)=>unlocked(i+1)?levelQuestions(i+1):[]):levelQuestions(+which);
  test={which,pool,n:0,right:0,again:[],mistakes:[],recent:[],phase:"round",q:null,checked:false};
  nextQuestion();
}
function pick(){
  const due=test.again.findIndex(x=>x.at<=test.n);
  if(due>=0) return test.again.splice(due,1)[0].q;
  const s=solved(), free=test.pool.filter(q=>!test.recent.includes(q.id));
  const fresh=free.filter(q=>!s.has(q.id)), old=free.filter(q=>s.has(q.id));
  const list=old.length&&(!fresh.length||test.n%6===5)?old:fresh;     // občas zopakovať známu
  const from=list.length?list:test.pool;
  return from[Math.floor(Math.random()*from.length)];
}
function nextQuestion(){
  if(test.phase==="round"&&test.n>=ROUND){test.phase=test.again.length?"repair":"done";}
  if(test.phase==="repair"){
    if(!test.again.length) test.phase="done"; else test.q=test.again.shift().q;
  }else if(test.phase==="round") test.q=pick();
  test.checked=false; test.chosen=[]; test.typed="";
  if(test.phase==="done") return;
  const q=test.q;
  test.recent=[q.id].concat(test.recent).slice(0,Math.min(12,test.pool.length-1));
  if(q.right){
    const wrong=q.wrong||shuffle(WORDS.map(w=>w[0]).filter(w=>w!==q.right[0])).slice(0,3);
    test.options=shuffle(q.right.concat(wrong));
  }
}
function isRight(){
  const q=test.q;
  if(q.type==="num"){const v=Number(test.typed.replace(",",".").replace(/[%€\s]/g,""));return test.typed.trim()!==""&&Math.abs(v-q.ok)<0.005;}
  if(q.type==="term") return accepted(q.ok).includes(plain(test.typed));
  const picked=test.chosen.map(i=>test.options[i]);
  return picked.length===q.right.length&&q.right.every(x=>picked.includes(x));
}
function checkAnswer(){
  if(test.checked) return;
  const q=test.q, ok=isRight();
  if((q.type==="num"||q.type==="term")?!test.typed.trim():!test.chosen.length) return;
  test.checked=true; test.ok=ok;
  test.earned=ok&&!solved().has(q.id)?PAY:0;
  if(test.phase==="round"){test.n++; if(ok) test.right++; else test.mistakes.push(q);}
  if(!ok) test.again.push({q,at:test.n+3+Math.floor(Math.random()*3)});
  report(q.id,ok);
}
const answerText=q=>q.type==="num"||q.type==="term"?String(q.ok).replace(".",","):q.right.join(", ");
function testHtml(){
  const name=test.which==="slovnik"?"Test zo slovníka":test.which==="mix"?"Opakovanie":`Test: ${LEVELS[test.which-1].n}`;
  const head=`<a class="back" href="#ucenie">← Úrovne</a>`;
  if(test.phase==="done")
    return head+`<div class="card"><h2>${name}: koniec kola</h2><p class="big">${test.right} z ${ROUND}</p><p>${test.right>=PASS?"Výborne!":"Ešte trénuj, o chvíľu to pôjde."}</p>
      ${test.mistakes.length?`<h3>Zopakuj si</h3>${[...new Set(test.mistakes)].map(q=>`<p><b>${esc(q.q)}</b><br><span class="up">${esc(answerText(q))}</span><br><span class="mute">${esc(q.why)}</span></p>`).join("")}`:""}
      <button type="button" data-test="more">Pokračovať ďalším kolom</button></div>`;
  const q=test.q;
  const input=q.type==="num"||q.type==="term";
  const body=input?`<input id="typed" ${q.type==="num"?'inputmode="decimal"':""} autocomplete="off" aria-label="Tvoja odpoveď" placeholder="${q.type==="num"?"Napíš číslo":"Napíš pojem"}" value="${esc(test.typed)}" ${test.checked?"disabled":""}>`
    :test.options.map((o,i)=>{const sel=test.chosen.includes(i), good=q.right.includes(o);
      return `<button type="button" class="pick ${test.checked?(good?"good":sel?"bad":""):sel?"on":""}" data-opt="${i}" aria-pressed="${sel}">${q.type==="multi"?(sel?"☑ ":"☐ "):""}${esc(o)}</button>`;}).join("");
  return head+`<div class="card" id="test"><div class="row"><h2>${name}</h2><span class="mute">${test.phase==="repair"?"opakovanie chýb":`${Math.min(test.n+(test.checked?0:1),ROUND)} / ${ROUND}`}</span></div>
    <div class="bar"><i style="width:${test.n/ROUND*100}%"></i></div>
    <p><b>${esc(q.q)}</b></p>${q.type==="multi"?'<p class="mute">Označ všetky správne.</p>':""}${body}
    ${test.checked?`<p class="${test.ok?"up":"down"}"><b>${test.ok?"✓ Správne!"+(test.earned?` +${test.earned} € (virtuálnych)`:" (už zaplatená)"):"✗ Nesprávne. Správne je: "+esc(answerText(q))}</b></p><p class="mute">${esc(q.why)}</p><button type="button" data-test="next">Ďalšia otázka</button>`
      :'<button type="button" data-test="check">Skontrolovať</button>'}</div>`;
}
const showTest=()=>{document.getElementById("app").innerHTML=testHtml();};
document.addEventListener("input",e=>{if(e.target.id==="typed"&&test) test.typed=e.target.value;});
document.addEventListener("keydown",e=>{if(e.key==="Enter"&&e.target.id==="typed"){checkAnswer();showTest();}});
document.addEventListener("click",e=>{
  const o=e.target.closest("#test [data-opt]"), b=e.target.closest("[data-test]");
  if(o&&!test.checked){
    const i=+o.dataset.opt;
    test.chosen=test.q.type==="multi"?(test.chosen.includes(i)?test.chosen.filter(x=>x!==i):test.chosen.concat(i)):[i];
    return showTest();
  }
  if(!b) return;
  if(b.dataset.test==="check") checkAnswer();
  else if(b.dataset.test==="next") nextQuestion();
  else newTest(test.which);
  showTest();
  if(b.dataset.test!=="check") scrollTo(0,0);
});

// ---------- prehľad úrovní a slovník ----------
const RANKS=["Nováčik","Učeň","Žiak trhu","Obchodník","Stratég","Analytik","Profesionál"];
function homeHtml(){
  const s=solved(), rank=LEVELS.filter((l,i)=>passed(i+1)&&unlocked(i+1)).length;
  const today=(progress().days||{})[day(0)]||0;
  let h=`<div class="hero"><span class="mute">Tvoja hodnosť</span><div class="big">${RANKS[rank]}</div>
    <p>🔥 Séria: <b>${streak()}</b> dní · 💶 Zarobené testami: <b>${s.size*PAY} €</b> <span class="mute">(virtuálnych)</span></p>
    <p class="mute">Dnešný cieľ: ${Math.min(today,10)} z 10 správnych odpovedí</p><div class="bar"><i style="width:${Math.min(today,10)*10}%"></i></div>
    <p class="mute">Každý začína s 0 €. Za každú otázku zodpovedanú správne po prvý raz dostaneš ${PAY} € na tréning.</p></div>`;
  LEVELS.forEach((l,i)=>{
    const n=i+1, list=levelQuestions(n), c=countSolved(list), open=unlocked(n);
    h+=`<div class="card ${open?"":"locked"}"><h2>${open?passed(n)?"🏆":"📘":"🔒"} Úroveň ${n}: ${l.n}</h2>`;
    if(open) h+=l.lessons.map(id=>{const x=LESSONS.find(y=>y.id===id);return `<a class="lesson" href="#ucenie/${id}"><span>${done[id]?"✅":"📄"} ${x.title}</span><span class="mute">${x.min} min</span></a>`;}).join("")+
      `<a class="lesson" href="#ucenie/test-${n}"><span><b>📝 Test úrovne</b></span><span class="mute">${c} z ${list.length}</span></a><div class="bar"><i style="width:${c/list.length*100}%"></i></div>${passed(n)?"":`<p class="mute">Na ďalšiu úroveň treba ${PASS} rôznych správnych odpovedí.</p>`}`;
    else h+=`<p class="mute">Odomkne sa po ${PASS} správnych odpovediach v úrovni ${n-1}.</p>`;
    h+="</div>";
  });
  return h+`<div class="card"><h2>Ďalšie cvičenia</h2><a class="lesson" href="#ucenie/test-mix"><span>🔁 Opakovanie zo všetkého odomknutého</span><span>→</span></a>
    <a class="lesson" href="#ucenie/slovnik"><span>📖 Slovník: súhrn pojmov</span><span class="mute">${WORDS.length}</span></a>
    <a class="lesson" href="#ucenie/test-slovnik"><span>🔤 Slovník: test</span><span class="mute">${countSolved(wordQuestions())} z ${wordQuestions().length}</span></a>
    <a class="lesson" href="#ucenie/hra"><span>🎮 Hra na grafoch</span><span>→</span></a></div>
    <p class="mute">Vzdelávací obsah, nie investičné poradenstvo. Peniaze sú virtuálne a nedajú sa vybrať.</p>`;
}
const TOPICS=[
  ["Burza a príkazy","Na burze sa stretá ponuka a dopyt. Market príkaz je rýchly, limitný stráži cenu. Spread, sklz a poplatky sú náklady.","Ask,Bid,CEX,DEX,Kniha objednávok,Limitný príkaz,Market príkaz,Likvidita,Slippage (sklz),Spread,Pool,Swap,Spot,KYC"],
  ["Čítanie grafov","Sviečky ukazujú pohyb, trend smer, podpora a odpor dôležité pásma. Indikátory iba zhŕňajú minulosť.","ATH,ATR,Bear market,Bull market,EMA,MACD,Objem (volume),Podpora,Resistance (odpor),RSI,Volatilita,Market cap,FDV"],
  ["Peniaze a riziko","Najprv koľko môžem stratiť, až potom koľko zarobiť. Malé riziko, stop a denník.","DCA,Drawdown,Korelácia,R:R,Stop-loss,Take-profit,Trailing stop,VaR,Pozícia,Paper trading,FOMO,HODL,DYOR"],
  ["Blockchain a Solana","Zápisy sú verejné a nevratné. Peňaženku chráni seed fráza, token určuje adresa.","Airdrop,Altcoin,Blockchain,Gas,Jito,Mint,MiCA,Peňaženka,RPC,Satoshi,Seed fráza,Stablecoin,Staking,Holder,Whale"],
  ["Podvody","Istý zisk neexistuje. Over adresu, likviditu a práva tokenu.","Honeypot,Pump and dump,Rug pull,FUD,Sniper,Bonding curve"],
  ["Pokročilé","Futures, páka a opcie násobia aj stratu. Profesionálne postupy majú vlastné riziká.","Arbitráž,Basis trade,Financovanie,Futures,Impermanent loss,Likvidácia,Long,MEV,Opcia,Páka (leverage),Short"]
];
function glossaryHtml(){
  const used=new Set(TOPICS.flatMap(t=>t[2].split(",")));
  const rest=WORDS.map(w=>w[0]).filter(w=>!used.has(w));
  const all=rest.length?TOPICS.concat([["Ostatné","",rest.join(",")]]):TOPICS;
  const meaning=Object.fromEntries(WORDS);
  return `<a class="back" href="#ucenie">← Úrovne</a><a class="lesson card" href="#ucenie/test-slovnik"><span>🔤 Otestuj sa zo slovníka (+${PAY} € za novú správnu)</span><span>→</span></a>
  <div class="card"><input id="find" placeholder="Hľadaj pojem, napr. spread" aria-label="Hľadaj pojem"></div><div id="words">${all.map(([name,sum,list])=>`<div class="card topic"><h2>${name}</h2><p>${sum}</p><dl>${list.split(",").filter(w=>meaning[w]).map(w=>`<div class="word"><dt>${w}</dt><dd>${meaning[w]}</dd></div>`).join("")}</dl></div>`).join("")}</div>`;
}
document.addEventListener("input",e=>{
  if(e.target.id!=="find") return;
  const t=plain(e.target.value);
  document.querySelectorAll("#words .topic").forEach(c=>{
    c.querySelectorAll(".word").forEach(w=>w.hidden=!plain(w.textContent).includes(t));
    c.hidden=!c.querySelector(".word:not([hidden])");
  });
});
