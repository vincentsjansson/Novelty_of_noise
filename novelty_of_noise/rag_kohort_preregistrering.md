# RAG-kohort & lucka-i-täckning — pre-registrering + byggspec (FÖRSLAG)
 
> **Status: FÖRSLAG — EJ FATTAT, EJ BYGGT.** Detta dokument formaliserar konceptet i
> `rag_kohort_koncept.md` till en låsbar pre-registrering + Claude Code-byggspec, samma
> mönster som D-030 var för H-I/H-S. **Ingen kod körs innan §A (genomförbarhet) granskats
> och pre-registreringen committats med ett ledigt D-nummer.**
>
> **Syftet med detta dokument är beslutsunderlag, inte byggorder.** §A finns specifikt för att
> du ska kunna avgöra om detta är (1) byggbart inom kandidatens ram, eller (2) bättre pitchat
> som genomtänkt framtida arbete. Bygg inte förrän det beslutet är fattat medvetet.
 
-----
 
# DEL A — GENOMFÖRBARHET & OMFATTNING (granska FÖRST)
 
Detta är delen du bad om att djupdyka i innan du bestämmer dig. Den strukturerar var logiken
kan brista, hur stort projektet faktiskt är, och vilka beslut som blockerar bygge.
 
## A1. Den logiska kärnan — håller den?
 
Hela definition 3 vilar på ett påstående: **"det korpusen aldrig nämner är företagets blinda
fläckar."** Granska det kritiskt innan du bygger på det:
 
- **Styrka:** för ett företagsspecifikt C (deras egna dokument) är detta rimligt — vad de inte
  skriver om speglar ofta vad de inte tänker på.
- **Svaghet 1 (frånvaro ≠ blind fläck):** något kan saknas i C för att det är *irrelevant* för
  just detta företag, inte för att det är en blind fläck. "Era dokument nämner aldrig vulkanrisk"
  är sant men värdelöst om företaget inte har någon vulkanexponering. Lucka-äkthet (Nivå 2,
  trivialitet) fångar en del av detta men inte allt — "irrelevant" är inte samma som "trivial".
- **Svaghet 2 (frånvaro kan vara medveten):** en lucka kan vara medvetet utelämnad (risken är
  känd, hanterad utanför dokumentet, eller bedömd som försumbar). Korpussökning kan inte skilja
  "aldrig tänkt på" från "medvetet utelämnad".
- **Konsekvens för pre-registrering:** "äkta lucka" måste definieras snävare än "frånvarande i C".
  Den måste vara *frånvarande OCH relevant OCH icke-trivial OCH inte medvetet bortvald* — och de
  sista två kan i praktiken bara bedömas av en människa med domänkännedom om företaget. **Detta
  är den enskilt största logiska begränsningen: det fullständiga äkthetstestet är inte
  automatiserbart.** Nivå 1–2 silar, men Nivå 3 (mänsklig) är inte valfri för ett starkt påstående.
## A1b. Tillägg — geometrisk gap-detektion som förfilter (NY, förbättrar Nivå 1)
 
En kompletterande idé: i stället för att enbart låta agenten fritt leta luckor i hela C, kan man
FÖRST identifiera glesa/perifera regioner i C:s embeddingrum rent geometriskt, sedan styra
agenten dit.
 
**Två kompletterande gap-typer (inte en) — räkna över HELA korpusen, ingen godtycklig avgränsning:**
 
| Typ | Mått | Fångar | Exempel |
|---|---|---|---|
| **Lokalt gap** | NN-distans: avstånd till närmaste granne-chunk | Konceptuella mellanrum MELLAN väletablerade teman | Korpusen täcker leverantörsrisk väl OCH cyberrisk väl, men aldrig deras skärningspunkt |
| **Kant/outlier** | Avstånd till korpusens centroid (eller medelpunkt av k-NN-densitet) | Ämnen korpusen bara nuddar vid perifert, ytlig/minimal täckning av hela korpusen | Ett dokument nämner i en bisats en risk korpusen annars aldrig återkommer till |
 
**Kostnad: trivial, INTE dyrt.** Båda måtten beräknas direkt på redan cachade embeddings.
NN-distans är O(N log N) med en KD-tree/ball-tree för korpusens fulla chunk-mängd (hundratals
till låga tusental chunks → millisekunder). Centroid-avstånd är O(N), ännu billigare. **Ingen
API-kostnad i något steg.** Det finns alltså ingen anledning att godtyckligt klippa vid "topp-20"
— det var en artificiell begränsning, inte en kostnadsbegränsning. Beräkna BÅDA måtten för ALLA
chunks i C.
 
**Hur man väljer VILKA regioner som går vidare till agenten (utan att återinföra godtycklighet):**
i stället för ett fast antal ("topp-20"), sätt en **percentiltröskel** på varje måtts fördelning,
LÅST FÖRE körning: t.ex. "alla chunks med lokalt-gap ELLER kant-avstånd över 90:e percentilen av
hela fördelningen". Antalet regioner som går vidare blir då en konsekvens av korpusens faktiska
geometri, inte ett godtyckligt tal någon valde i förväg. Rapportera fördelningen (histogram) av
båda måtten — det är i sig informativt (är gleshet jämnt spridd, eller finns några extrema
outliers?) — INNAN percentiltröskeln tillämpas.
 
**Varför kombinationen är bättre än endera ensam:** lokalt gap fångar korsdomän-luckor (mellan
kända teman). Kant/outlier fångar ytligt-täckta ämnen (perifert nämnda men aldrig utvecklade).
De är komplementära, inte konkurrerande — en region kan vara hög på ett mått, lågt på det andra.
 
**Varför detta INTE löser hela problemet (måste deklareras, oförändrat från tidigare):**
geometrisk gleshet/perifer position ≠ meningsfull lucka. Båda måtten kan triggas av rent ytliga
skäl (ovanlig terminologi, kort dokumentavsnitt) snarare än genuin blind fläck. Samma confounder-
klass som identifierades för H-I (D-035, H7) — geometrisk egenskap ≠ semantisk relevans. Steget
som översätter "denna zon är gles/perifer" till "ni saknar ett konkret scenario om X" är
fortfarande en LLM-uppgift med kvarstående konfabuleringsrisk (Nivå 2 behövs fortfarande).
 
**Plats i pipelinen:** NY **Nivå 0**, körs FÖRE generering. Nivå 1 (bred korpussökning efter att
luckan är formulerad) behålls oförändrad som efterhandskontroll — komplementär, inte samma steg:
 
| Nivå | När | Vad | Kostnad |
|---|---|---|---|
| **0 (NY)** | FÖRE generering | Lokalt gap + kant/outlier över HELA C, percentiltröskel | Gratis, ingen API |
| 1 | EFTER lucka-påstående | Sök hela C efter den FORMULERADE luckan — är den verkligen frånvarande? | Gratis, ingen API |
| 2 | EFTER Nivå 1 | Trivialitetsdomare | Billig, 1 LLM-anrop/lucka |
| 3 | EFTER Nivå 2 | Mänsklig bedömning | **Hoppas i väg 2** |
 
 
 
| Komponent | Ny kod? | Svårighetsgrad | Kommentar |
|---|---|---|---|
| Retrieval (topp-k cosine mot C) | Liten | Låg | Återanvänder cachade embeddings + befintlig cosine-logik. Nästan gratis. |
| Tvåstegs-prompt (lucka → scenario) | Bara prompt | Låg-medel | Ingen kod, men prompt-design är känslig (se A3). |
| RAG-orkestrering (kör kohort) | Medel | Medel | Liknar `resample_runner.py` men med retrieval-steg infogat per agent. |
| Nivå 1 (bred korpussökning) | Liten | Låg | Embed lucka → sök hela C. Gratis. |
| Nivå 2 (trivialitetsdomare) | Liten | Låg-medel | En LLM-fråga per lucka. Billig. Ärver domar-kalibreringsproblem (jfr H-S). |
| Nivå 3 (mänsklig bedömning) | Ingen kod | **HÖG (din tid)** | 15–20 luckor blint bedömda. Inte kod — arbete. Detta är flaskhalsen. |
| Lucka-specificitets-metrik | Medel | Medel-hög | "Kan en läsare peka på exakt korpusmening?" — kräver definition + ev. mänsklig märkning. |
 
**Ärlig slutsats:** koden är *inte* den stora kostnaden — den är mestadels återanvändning plus en
orkestrerare. **Den stora kostnaden är validering:** Nivå 3 (mänsklig lucka-bedömning) och
specificitets-metriken kräver din tid och domänomdöme, inte API-anrop. Det här är alltså inte ett
"stort att bygga"-projekt — det är ett "dyrt att VALIDERA ordentligt"-projekt. Om du bygger
generering men hoppar Nivå 3, har du en demo utan bevis (exakt C3-fällan projektet redan känner).
 
## A3. Specifika fällor som måste hanteras i designen (utöver de tre i konceptdokumentet)
 
- **Prompt-eko (Uppgift B igen):** om lucka-identifierings-prompten namnger ramverk eller
  kategorier, ekar agenten tillbaka dem som "luckor". Prompten måste be agenten härleda luckan
  från chunksens FAKTISKA innehåll, inte från en lista du matar in.
- **Retrieval-täckningsillusion:** topp-k chunks är en LITEN delmängd av C. Agenten ser k chunks
  och påstår en lucka i HELA C — men luckan kan täckas i en chunk utanför topp-k. Nivå 1 (sök
  hela C) finns just för detta, men det betyder att Nivå 1 inte är valfri — den är en
  integritetskontroll på själva retrieval-steget.
- **Domar-cirkularitet (Nivå 2):** trivialitetsdomaren är en LLM som delar träningsdata med
  generatorn. Den kan bedöma en konfabulerad lucka som "icke-trivial" av samma skäl generatorn
  konfabulerade den. Nivå 2 kan alltså inte ensam validera — den silar bara, Nivå 3 avgör.
- **Specificitet ≠ äkthet:** en lucka kan vara mycket specifik (pekar exakt på en mening) OCH
  ändå falsk eller trivial. De två metrikerna mäter olika saker och får inte slås ihop.
## A4. Beslutsgrind — tre vägar ut ur §A
 
Efter att ha granskat A1–A3, välj EN väg innan något byggs:
 
1. **BYGG FULLT:** generering + Nivå 1–3 + specificitet. Starkast bevis, störst tidskostnad
   (Nivå 3 + metrik är veckor, inte dagar, om gjort ordentligt). Lämpligt om RAG-spåret ska vara
   kandidatens HUVUDbidrag.
2. **BYGG SMALT (PoC-demo):** generering + Nivå 1–2 enbart, INGEN Nivå 3. Snabbt, men måste
   rapporteras ärligt som "demonstration utan mänsklig äkthetsvalidering" — kan inte påstå att
   luckorna är verifierat äkta. Lämpligt som ett litet illustrativt avsnitt, inte huvudbidrag.
3. **BYGG INTE — PITCHA SOM FRAMTIDA ARBETE:** skriv konceptet (du har redan
   `rag_kohort_koncept.md`) + denna pre-registrering som "designat men ej genomfört" i tesen.
   Lämpligt om du vill KONSOLIDERA det du har och inte öppna ett nytt empiriskt spår.
**Rekommendation (samma som tidigare):** givet att du sagt att du lutar åt att konsolidera, är väg
3 troligen rätt — och denna pre-registrering är då i sig leveransen (den visar att du designat
spåret rigoröst, vilket är ett starkare "framtida arbete" än en vag mening). Väg 2 är en rimlig
mellanväg om du vill ha EN konkret illustration. Väg 1 förlänger kandidaten väsentligt.
 
-----
 
# DEL B — PRE-REGISTRERING (committas om väg 1 eller 2 väljs)
 
Logga följande som D-post i `beslutslogg.md`, nästa lediga nummer (verifiera — anta inte).
 
```markdown
## D-0XX — FÖRSLAG: RAG-kohort & lucka-i-täckning (tredje novelty-definitionen)
 
- **Datum**: TBD (vid commit)
- **Kategori**: Metod / Produkt
- **Status**: FÖRSLAG → **VÄG 2 VALD (smal PoC-demo).** Generering + Nivå 0–2 körs.
  **Nivå 3 (mänsklig äkthetsbedömning) MEDVETET UTELÄMNAD.** Konsekvens, deklarerad i förväg:
  luckorna kan INTE rapporteras som "verifierat äkta" — endast som "geometriskt + automatiskt
  silade, ej mänskligt validerade". RAG-kohorten är ett KOMPLEMENT till den blinda ensemblen,
  inte en ersättning.
- **Fråga**: Kan en korpus-LÄSANDE agentkohort, styrd mot geometriskt identifierade glesa
  regioner i C, formulera luckor som överlever automatisk silning (frånvaro i hela C +
  icke-trivialitet) — utan mänsklig slutvalidering?
- **Design** (LÅST före körning):
  - **Nivå 0 (NY):** beräkna BÅDA gap-typerna över HELA C:s cachade embeddings — lokalt gap
    (NN-distans) och kant/outlier (centroid-avstånd). Percentiltröskel: regioner över
    **90:e percentilen** på ENDERA måttet går vidare (LÅST — inte ett fast antal). Rapportera
    fördelningshistogram för båda måtten FÖRE tröskeln tillämpas.
  - Retrieval: k=**5** chunks per agent, STYRDA av Nivå 0 — varje agent som tilldelas en region
    över tröskeln får de 5 chunks närmast den punkten (lokalt gap) eller den mest perifera
    chunken (kant/outlier) — agenten informeras om VILKEN gap-typ regionen kom från.
  - Antal agenter/luckor: **så många regioner som klarar 90:e-percentil-tröskeln** (konsekvens
    av korpusens geometri, inte ett förvalt tal). Om detta antal blir opraktiskt stort eller
    litet vid faktisk körning: STOPPA och justera percentilen — men justeringen görs INNAN
    agenterna körs på data, inte efter att resultat setts.
  - Agenter får **OLIKA** regioner (inte delade) — undviker konvergens mot samma lucka.
  - Tvåstegsprompt: (1) lucka-identifiering från chunksens faktiska innehåll + motivering kopplad
    till VILKEN gap-typ regionen kom från (INTE från en inmatad ramverkslista — undviker
    prompt-eko), (2) scenario riktat mot namngiven lucka.
  - Verifieringsnivåer som körs: **0 + 1 + 2.** Nivå 3 EJ körd (väg 2).
- **Pre-registrerad definition av "äkta lucka" (väg 2-version, sätts FÖRE resultat)**:
  En lucka räknas som **AUTOMATISKT GODKÄND** (ej "verifierat äkta" — den distinktionen kräver
  Nivå 3) endast om BÅDA gäller:
  (a) frånvarande i HELA C (Nivå 1: närmaste chunk i hela C under [LÅS — förslag samma θ_absens
  = 0,30 som redan låst i D-017, för konsistens med övriga absens-mått i projektet] CosSim),
  (b) icke-trivial (Nivå 2: trivialitetsdomare klassar den som ej allmänt-förväntad).
  En lucka som passerar (a) men faller (b) loggas som "frånvarande men trivial".
  En lucka som faller (a) loggas som "konfabulerad/falsk".
  **Explicit begränsning (måste upprepas i resultatrapporten):** "automatiskt godkänd" är INTE
  samma som "äkta" — utan Nivå 3 kan svaghet 1 och 2 i §A1 (irrelevans, medvetet utelämnande)
  inte uteslutas. Detta är en demonstration av pipelinen, inte ett slutgiltigt äkthetsbevis.
- **Pre-registrerade metriker**:
  - **Nivå 0-spridning:** fördelningshistogram för BÅDA gap-måtten (lokalt + kant/outlier) över
    hela C — hur gleshet/perifer position faktiskt ser ut, innan någon agent involveras. Ren
    geometri, rapporteras separat från agent-resultaten. Notera om de två måtten pekar på
    överlappande eller olika regioner (om de alltid sammanfaller mäter de i praktiken samma sak).
  - Lucka-äkthetsandel (väg 2-definition ovan): andel av de percentil-utvalda luckorna som
    passerar Nivå 0+1+2.
  - Lucka-specificitet (separat metrik): kan en oberoende läsare peka på exakt korpusmening/
    sektion luckan syftar på? [Ja/Nej per lucka, bedöms av projektägaren själv — detta enstaka
    bedömningssteg är INTE Nivå 3 i full mening, men ska deklareras som ett begränsat mänskligt
    inslag i annars automatiserad pipeline.]
  - Konfabuleringsandel: andel luckor som faller Nivå 1.
  - **NY:** korrelation mellan Nivå 0:s gap-mått (separat för lokalt och kant/outlier) och
    senare bedömd specificitet/äkthet — indikerar om geometrisk gleshet faktiskt förutsäger en
    mer hanterbar/specifik lucka, och om de TVÅ gap-typerna skiljer sig åt i hur väl de
    förutsäger detta (en kan visa sig mer användbar än den andra — rapportera båda separat).
- **Pre-registrerad tolkningstabell**:
  | Utfall | Tolkning |
  |---|---|
  | Hög äkthetsandel (Nivå 0–2) + hög specificitet | Pipelinen fungerar för en automatiserad första sil — stark kandidat för väg 1 (Nivå 3) som nästa steg |
  | Hög specificitet men låg äkthetsandel | Agenten är övertygande men konfabulerar — måste deklareras tydligt, INTE byggas vidare på utan Nivå 3 |
  | Låg specificitet | Luckorna är vaga oavsett äkthet — lågt produktvärde, Nivå 0:s styrning hjälpte inte |
  | Endera/båda gap-mått korrelerar med specificitet/äkthet | Geometrisk gleshet/perifer position är en användbar förfilter-signal — värt att nämna explicit, ange VILKET mått som drev det |
  | Inget gap-mått korrelerar | Geometrisk gleshet ≠ meningsfull lucka (bekräftar A1b:s varning) — egen notervärd negativ delslutsats |
- **EXPLICIT UTANFÖR scope**:
  - Att köra AnomalyScore, N(j), H-I eller H-S på RAG-output och tolka som jämförbart med
    blinda kohorten — METODFEL (RAG-scenarier är ej oberoende av C). Förbjudet.
  - Att blanda RAG-scenarier i den blinda kohortens diversitets-/novelty-analyser.
  - **Att påstå luckor som "verifierat äkta"** — väg 2 saknar Nivå 3; språket ska konsekvent
    vara "automatiskt godkänd/silad", aldrig "äkta" eller "verifierad" utan kvalificering.
  - Nivå 3 / mänsklig blind-bedömning av samtliga percentil-utvalda luckor (sparas för ev.
    framtida väg 1).
- **Förkastade alternativ**:
  - Bygga RAG som ersättning för blinda ensemblen — förkastat; den blinda ensemblens
    korpus-oberoende är hela grunden för definition 1/2 och får inte offras.
  - Verifiera luckor enbart med en LLM-domare (Nivå 2 ensam, hoppa Nivå 0+1) — cirkulärt och
    okontrollerat; domaren delar träningsdata med generatorn (jfr H-S konfabuleringsfynd, D-033).
  - Låta agenten söka fritt i C utan Nivå 0-styrning — förkastat; ökar konfabuleringsutrymmet
    utan att vinna något, given att Nivå 0 är gratis.
  - Slå ihop specificitet och äkthet till ett mått — de mäter olika saker.
- **Påverkar moduler**: ny `analysis/gap_detection.py` (Nivå 0, båda gap-typer), ny
  `analysis/rag_runner.py`, ny `analysis/gap_verification.py` (Nivå 1–2), `config.py`
  (RAG-cell-konfiguration, percentiltröskel=90, k=5), PoC-rapport (separat avsnitt — definition 3,
  väg 2 med explicit Nivå 3-begränsning)
- **Beslutat av**: Vincent + AI-kollaboratör
```
 
-----
 
# DEL C — CLAUDE CODE-BYGGSPEC (körs ENDAST efter Del B committad, väg 1/2)
 
> Kör inte detta om väg 3 (framtida arbete) valts. Om väg 2 (smalt) valts: hoppa Nivå 3-stegen.
 
## Steg 0 — Commit pre-registreringen (Del B) först. Ingen kod innan dess.
 
## Steg 1 — Nivå 0: geometrisk gap-detektion, BÅDA typer, hela korpusen (kod, gratis, ingen API)
Beräkna för VARJE chunk-vektor i C: (a) lokalt gap = NN-distans till närmaste granne-chunk,
(b) kant/outlier = avstånd till korpusens centroid. Gör detta för HELA C, inget urval i förväg.
Plotta/rapportera fördelningshistogram för båda måtten. Tillämpa 90:e-percentil-tröskeln (LÅST)
på ENDERA måttet → regionerna som går vidare. Rapportera antalet regioner som faktiskt klarar
tröskeln (det är inte förbestämt) och om de två måtten pekar på överlappande eller olika chunks.
STOPPA, visa histogram + antal regioner + överlapp, innan nästa steg. Om antalet känns orimligt
stort/litet: diskutera percentiljustering HÄR, innan några agenter körs.
 
## Steg 2 — Retrieval-modul, STYRD av Nivå 0 (kod, ingen körning)
Bygg topp-k cosine-sökning mot C:s cachade embeddings, men varje agent tilldelas en av de
percentil-utvalda regionerna från Steg 1 som UTGÅNGSPUNKT — agenten får de k chunks som ligger
NÄRMAST den punkten (lokalt gap) eller den mest perifera chunken i regionen (kant/outlier).
Detta gör lucka-identifieringen FÖRANKRAD i en redan geometriskt identifierad zon, inte fritt
sökande. Återanvänd embedder + cosine-logik. Verifiera mot ett testfall att rätt k chunks
returneras för en given region. STOPPA, visa exempel.
 
## Steg 3 — RAG-orkestrering + tvåstegsprompt (kod)
Bygg `rag_runner.py`: per agent → (Nivå 0-styrd retrieval) → lucka-identifiering → scenario.
Spara stop_reason/finish_reason (jfr D-028c). Tvåstegsprompten ber agenten härleda luckan från
chunksens innehåll OCH motivera varför just denna region (ange explicit om den kom från lokalt
gap eller kant/outlier) verkar tunt täckt, INTE från inmatade kategorier. `--dry-run` först.
STOPPA, visa promptstruktur och dry-run innan riktiga anrop.
 
## Steg 4 — Kör RAG-kohorten (kvot)
Ny run-id. Rapportera finish_reason-fördelning (alla stop/end_turn?). STOPPA.
 
## Steg 5 — Nivå 1 (bred korpussökning, gratis)
För varje påstådd lucka, sök hela C (inte bara agentens k chunks). Rapportera konfabuleringsandel
(luckor som täcks i C utanför de chunks agenten såg). STOPPA, visa.
 
## Steg 6 — Nivå 2 (trivialitetsdomare, billig)
En LLM-fråga per lucka. Rapportera andel icke-triviala. STOPPA, visa.
 
## Steg 7 — [HOPPAS — väg 2] Nivå 3 (mänsklig bedömning)
Medvetet UTELÄMNAD i väg 2. Markera explicit i resultatrapporten att luckorna INTE är
mänskligt verifierade — endast geometriskt + automatiskt silade (Nivå 0–2).
 
## Steg 8 — Specificitets-metrik + sammanställning
Beräkna lucka-specificitet separat från äkthet. Lägg fram alla pre-registrerade metriker
(inklusive Nivå 0:s gap-mått per lucka, BÅDA typer — korrelerar gleshet/perifer position med
senare bedömd äkthet, och skiljer de två gap-typerna sig åt i prediktiv förmåga?) mot
tolkningstabellen. Tolka INTE i förväg. STOPPA.
 
## Steg 9 — Logga resultat (egen D-post, efter diskussion)
Använd tolkningstabellen från Del B. Välj den rad som matchar siffrorna, inte den gynnsammaste.
Rapportera explicit: "Nivå 3 ej genomförd (väg 2) — äkthetspåståenden begränsade till
geometrisk + automatisk silning, inte mänskligt verifierade."
 
-----
 
*RAG-kohort & lucka-i-täckning · Pre-registrering + byggspec v1.0 · FÖRSLAG, ej fattat. Granska Del A före beslut. Pre-registrering (Del B) committas endast om väg 1/2 väljs.