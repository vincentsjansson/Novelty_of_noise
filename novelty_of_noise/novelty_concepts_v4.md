
# Embracing the Novelty of Noise
 
**Konceptuell matematisk referens**
 
*Ramverk för novelty-detektion i multi-agent ensemblesystem*
 
*Implementationsagnostisk — anpassningsbar till valfri arkitektur*
 
**v4.0 — Uppdaterad för D-033–D-035**
 
> **🆕 Ändrat i v4.0 (D-033–D-035):**
> - **§11 korpus-fria signaler: status ändrad från "EJ kört" till FAKTISKA RESULTAT.** H-I (resample-instabilitet) kördes (D-030/D-033), konfabuleringskontrollen i H-S föll (D-033), och H-I robusthetstestades över fyra τ-punkter (D-034/D-035) → **H-I är robust, svagt-positiv och mekanistiskt förklarbar; H-S är inkonklusiv pga instrumentbegränsning.** Detta är den enskilt största uppdateringen sedan v3.
> - **Ny §12 — tredje novelty-definitionen (lucka-i-täckning).** Konceptuellt distinkt från §7 (avstånd-från-innehåll) och §11 (ovanlighet-i-generering). Full beskrivning i `rag_kohort_koncept.md`. Status: koncept, ej byggt.
> - **§9/§11 statusbanners synkade** så ingen sektion längre påstår "EJ kört" om något som faktiskt körts.
>
> **v3.0 — Uppdaterad för D-017–D-032** (N(j) retirerad, hyperparametrar/trösklar/τ låsta, korpus-fritt spår tillagt som pre-registrering).
> **v2.0 — Uppdaterad för D-010–D-016** (N(j)/AnomalyScore-separation, top_logprobs-mått, ε som shrinkage).
 
Det här dokumentet beskriver det matematiska ramverket för novelty-detektion i ett multi-agent ensemblesystem med varierad samplingstemperatur. Ramverket är konceptuellt fristående och kan implementeras i valfri arkitektur.
 
Grundidén: Genom att köra många agenter parallellt vid olika temperaturer och sedan analysera mönstren i vad de genererar — kan man identifiera scenarier som är genuint ovanliga och temperaturskeva, snarare än slumpmässigt brus eller välkänd konsensus.
 
> ⚠️ **LÄS FÖRST (D-032/D-035):** Grundidén ovan beskriver den ursprungliga hypotesen. Den ensemble-interna rangordningssignalen **N(j) (§5) prövades empiriskt och förkastades** — den spårar inte corpus-novelty tillförlitligt. De validerade bidragen är (1) att ensemblen genererar en bred, diversifierad scenariomängd, (2) att AnomalyScore (§7) är en oberoende novelty-måttstock, och (3) — nytt sedan D-035 — att **en korpus-fri signal (H-I resample-instabilitet, §11) faktiskt visar ett robust, om än modest, samband med corpus-novelty.** §1–§6 beskriver maskineriet som producerar mångfalden och N(j); behåll dem för resonemangsspårets skull, men läs §5 med dess statusbanner.
 
# **1. Agenter och temperaturgrupper**
 
Systemet består av N agenter fördelade i K temperaturgrupper. Varje grupp G_k opererar vid en samplingstemperatur τ_k som styr hur deterministisk eller explorativ agentens output är.
 
Designval att ta ställning till:
 
- Antal grupper K — tre är minimum för att fånga låg/medel/hög-kontrasten
- Temperaturvärden τ_k — **LÅSTA (D-019):** Auditors=0,2 · Innovators=0,7 · Chaos GPT-4o=1,3 / Claude=0,9 (asymmetrisk — Claude maxtemp 1,0)
- Fördelning av agenter per grupp n_k — behöver inte vara jämn
*Fler grupper ger finare upplösning men kräver fler agenter per grupp för statistisk stabilitet. Tre grupper är rätt för en PoC.*
 
# **2. Gruppnormerad frekvens**
 
För varje genererat scenario s_j och varje temperaturgrupp k, beräknas hur stor andel av gruppens agenter som genererade just det scenariot.
 
**f(k,j) = c(k,j) / n(k)**
 
- c(k,j) — antal agenter i grupp k som genererade scenario j
- n(k) — totalt antal agenter i grupp k
- f(k,j) ∈ [0, 1]
Varför normering: Utan normering mot n(k) skulle större grupper dominera frekvensbilden oavsett hur stark signalen är inom gruppen.
 
# **3. Plausibilitetspoäng**
 
Ett viktat genomsnitt av frekvensen över alla grupper. Vikterna speglar hur mycket epistemisk tyngd varje temperaturnivå tilldelas.
 
**P(j) = Σ_k w(k) · f(k,j)**
 
- w(k) — trovärdighetsvikt för grupp k
- Σ w(k) = 1 och w(k) > 0 för alla k
- Typisk ordning: w(låg) ≥ w(mid) ≥ w(hög)
Tolkning: P(j) är ett mått på hur brett och trovärdigt ett scenario är representerat över hela temperaturspannet. Högt P(j) = konsensusrisk. Lågt P(j) = sällsynt eller nischad.
 
**P(j) mäter generationsfrekvens — INTE verklig plausibilitet eller sannolikhet att inträffa. Hög frekvens speglar träningsdata-frekvens och prompt-ankring. Separera dessa begrepp explicit i alla rapporter (M5).**
 
*Vikterna är den viktigaste designparametern i detta steg. De bör reflektera hur mycket man litar på konservativa vs kreativa agenter i den specifika domänen.*
 
# **4. Temperaturskevhet**
 
Mäter om ett scenario uppträder systematiskt mer hos hög-temperaturagenter än låg-temperaturagenter, relativt till deras totala förekomst.
 
**φ(j) = [ f(hög,j) − f(låg,j) ] / [ f(hög,j) + f(låg,j) + ε ]**
 
- ε — Laplace-shrinkage-konstant → **låst till 0,05 (D-021)** — INTE bara division-med-noll-skydd
- φ(j) ∈ (−1, 1)
Tolkning:
 
- φ(j) ≈ +1 → scenariot är temperaturskevt, dyker upp hos kreativa agenter men inte konservativa
- φ(j) ≈ 0 → jämnt fördelat eller frånvarande i båda grupper
- φ(j) ≈ −1 → klassisk konsensusrisk, domineras av konservativa agenter
Varför normera med summan: Två scenarier med olika absoluta frekvenser men samma proportionella fördelning ska få samma φ-värde. Täljaren ensam missar detta.
 
> **Känd biasmekanism (D-027/D-028c):** φ visade sig belöna en markdown-formateringsskillnad i stället för semantik (rubriker utan/med blankrad gav olika c_aud), och truncation (alla 29 Claude-agenter vid max_tokens=2048) deflaterade c_aud systematiskt. Båda åtgärdade; men de är skälet till att N(j)-resultaten före den rena omkörningen (D-031) ogiltigförklarades.
 
# **5. Novelty-poängen N(j) — ensemble-intern rankningssignal**
 
> 🔴 **STATUS (D-032): N(j) ÄR RETIRERAD SOM RANGORDNINGSMEKANISM.** N(j) beräknas och rapporteras fortfarande — det negativa fyndet döljs inte — men används INTE för att välja ut topscenarier. Tre oberoende mätningar av rangkorrelationen mot AnomalyScore: ρ=0,2859 (förorenad, N=81) → 0,2283 (reparsad, N=27) → 0,1813 (ren, N=29). ρ MINSKADE när artefakter rensades. N(j):s svaghet är strukturell (frekvens/count-baserad), inte parameter-justerbar (D-021 låste α/β/k; retroaktiv justering förbjuden). Avsnittet behålls i sin helhet för resonemangsspårets skull.
 
**KRITISK DISTINKTION (D-010): N(j) är en ensemble-intern rankningssignal — den rankar scenarier efter sällsynthet och temperaturskevhet INOM ensemblen. N(j) är INTE en direkt operationalisering av corpus-novelty-definitionen (D-001). AnomalyScore = 1 − max CosSim(e_j, C) beräknas separat och är den direkta måttstocken på corpus-novelty. Huruvida N(j)-rankning korrelerar med AnomalyScore-rankning var en empirisk hypotes som backtestet prövade — utfall: förkastad (D-032).**
 
Kombinerar sällsynthet i konsensus och temperaturskevhet. Ger höga poäng enbart till scenarier som är både sällsynta i konsensus OCH konsekvent genererade av explorativa agenter.
 
**N(j) = ( 1 − P(j) ) · σ( α · φ(j) − β ) · c_total(j) / ( c_total(j) + k )**
 
där σ(x) = 1 / (1 + e^(−x)) är den logistiska funktionen.
 
## **Faktor 1 — sällsynthetspåföljd**
 
(1 − P(j)) undertrycker scenarier som redan är välkända i konsensus.
 
## **Faktor 2 — mjuk novelty-tröskel**
 
σ(α · φ(j) − β) fungerar som ett filter mot brus. En enstaka träff hos en hög-temp-agent ger inte automatiskt hög novelty — scenariot måste uppvisa tillräckligt konsekvent temperaturskevhet.
 
## **Faktor 3 — shrinkage mot engångsträffar (D-011)**
 
c_total(j) / (c_total(j) + k) är en shrinkage-faktor som dämpar N(j) för scenarier som genererats av få agenter totalt. En enda chaos-pilot-träff ger inte längre N ≈ 0.97.
 
Count-golv: scenarier med c_total < m → **m = 2 (LÅST D-021)** rankas inte i top-listan utan flaggas som "single-agent, ofiltrerat".
 
## **Hyperparametrar**
 
**LÅSTA via M3 (D-021):**
 
- **α = 5,0** — branthet på tröskeln. Krävs för att S4 (innovator-heavy) skiljs från S1 (corpus-novel) vid β≥0,5.
- **β = 0,5** — position för tröskeln. Symmetrisk behandling av chaos-skevhet.
- **ε = 0,05** — Laplace-shrinkage i φ-nämnaren (nära nolleffekt på constraints, behålls för explicit shrinkage-semantik).
- **k = 3** — shrinkage-konstant i N(j)-nämnaren. Ger C1-marginal 0,237; projektägaren valde k=3 framför k=5.
- **m = 2** — count-golv (COUNT_FLOOR) för single-agent-flaggning.
*455/500 testade parameteruppsättningar klarade alla designkrav → stability-by-design, inte precisionskalibrering.*
 
# **6. Semantisk deduplicering**
 
Innan poängsättning slås semantiskt likvärdiga scenarier samman.
 
**sim(a, b) = (e_a · e_b) / ( ||e_a|| · ||e_b|| )**
 
Sammanfogning sker om sim(a, b) ≥ δ.
 
- δ nära 1.0 — bevarar fina distinktioner, risk för brusdriven dubbelräkning
- δ nära 0.7 — aggressiv sammanslagning, risk att genuint skilda scenarier försvinner
Det sammanslagna scenariot ärver unionen av agentattriberingar. Utan detta steg blåser lexikalt varierade men semantiskt identiska scenarier upp frekvenserna artificiellt.
 
**δ LÅST till 0,70 (D-017)** — strax under related max (0,730); fångar parafraser utan att slå ihop distinkta scenarier. Aggressiv sammanslagning är ett direkt hot mot recall av novelty (M4).
 
> **Not (D-029):** I den förorenade datan kan boilerplate-fraser delade mellan agenter (gemensamma rubriketiketter) ha inflaterat cross-agent cosine-similarity och dragit fler kluster över δ-tröskeln än innehållsöverlapp motiverade — ytterligare indirekt stöd för att φ belönade formatering, inte semantik.
 
# **7. AnomalyScore — den direkta corpus-novelty-måttstocken**
 
> ✅ **STATUS (D-032): AnomalyScore är ett av projektets validerade bidrag.** Måttstocken i sig är inte ifrågasatt — SVB-backtestet visar korrekt högt corpus-avstånd. Det som förkastades är ensemblens EGEN förmåga att internt ranka efter det (N(j)), inte AnomalyScore.
 
AnomalyScore är den direkta operationaliseringen av corpus-novelty-definitionen (D-001):
 
**AnomalyScore(s_j) = 1 − max_{d ∈ C} CosSim(e_j, e_d)**
 
Beräknas i scorer.py som en SEPARAT kolumn från N(j). Används som utvärderingsmått (ground truth proxy) i backtestet — inte som rankningssignal.
 
> **Definitionsnot (D-024):** corpus-novelty är omformulerad från *binär frånvaro* till *relativ sällsynthet* i korpus-chunk-fördelningen — den binära absens-tolkningen höll inte empiriskt (7/11 korpusdokument bröt mot θ_absens eftersom SVB:s makrokontext genuint finns i generisk risklitteratur). AnomalyScore mäter alltså grad av avstånd, inte ett ja/nej.
 
Systemet producerar tre distinkta outputs:
 
- Rankning efter P(j) — konsensusrisker
- Rankning efter N(j) — ensemble-intern signal ⚠️ **(retirerad som novelty-rangordning, D-032)**
- Rankning efter AnomalyScore — corpus-novelty-proxy (D-001) ✅ **(validerad måttstock)**
**Korrelationen mellan N(j)-rankning och AnomalyScore-rankning mättes (Spearman ρ + 95%-CI, D-022) och var konsekvent svag/okraftfull (ρ≈0,18–0,29 över tre körningar) → N(j) retirerad (D-032).**
 
# **8. Fullständig beräkningskedja**
 
För varje scenario s_j i det deduplicerade scenarierummet S, i ordning:
 
**f(k,j) = c(k,j) / n(k)**
 
**P(j) = Σ_k w(k) · f(k,j)**
 
**φ(j) = [ f(hög,j) − f(låg,j) ] / [ f(hög,j) + f(låg,j) + ε ]**
 
**N(j) = ( 1 − P(j) ) · σ( α · φ(j) − β ) · c_total(j) / ( c_total(j) + k )**  ⚠️ *(beräknas/redovisas, rankar ej produkten — D-032)*
 
**AnomalyScore(j) = 1 − max_{d ∈ C} CosSim(e_j, e_d)**  ✅ *(novelty-måttstocken)*
 
# **9. Bredare novelty-ekvation**
 
En mer fullständig konceptualisering inkluderar även koherens och impact som multiplikativa faktorer:
 
**N_risk = AnomalyScore × Coherence × Impact**
 
- AnomalyScore — semantiskt avstånd från känd baseline, se ovan
- Coherence — logisk och kausal validitet, ett batteri av mätbara proxies (Modul 7)
- Impact — systemisk allvarlighetsgrad: finansiell, operationell, kaskadeffekter
Dessa tre komponenter är inte formaliserade i nuvarande PoC-ramverk. N(j) ovan är en ensemble-intern rankningssignal; N_risk är en bredare konceptualisering för fullskalig produkt (Tillägg 3).
 
**N(j) och N_risk är INTE samma storhet. Blanda inte samman dem i formella påståenden.**
 
> **Riktning framåt (D-032):** Den konkreta nästa axeln är **AnomalyScore × Impact** (lågtemperatur-domare för severity/plausibilitet) → 2D risk-matris, BCM/ERM-konsekvent. Coherence-komponenten kvarstår som öppen forskningsfront (H1).
 
# **10. Skalbarhet**
 
Ramverket är designat för att skalas utan att formeln förändras. Det enda som ändras är upplösningen på k.
 
- PoC: 3 diskreta temperaturgrupper, ~50–60 agenter totalt
- Utvidgad version: 10–20 nivåer med fler agenter per nivå
- Kontinuerlig gräns: summan Σ_k övergår till integral ∫ w(τ) · f(τ,j) dτ
*Fler temperaturnivåer kräver fler agenter per nivå för statistisk stabilitet, inte exotisk hårdvara.*
 
# **11. Korpus-fria novelty-signaler (D-030/D-033/D-034/D-035)** *(separat spår — nu med resultat)*
 
Två signaler som mäter novelty UTAN korpusreferens. **De matar INTE in i N(j)-formeln** och är ett konceptuellt separat spår — full beskrivning i `novelty_concepts_tillagg_D030.md`. Enda kopplingspunkt till §1–§8: de utvärderas mot AnomalyScore (§7) som gemensam måttstock, precis som N(j) en gång gjorde.
 
"Korpus-fritt" betyder inte "referens-fritt": referensen flyttas från dina dokument till en modells beteende/träningsdistribution. Detta är en konceptuell konsekvens, inte en kringgång — ren referensfri novelty är ett begreppsligt orimligt krav.
 
## **H-I — resample-instabilitet** ✅ **ROBUST, SVAGT-POSITIV (D-034/D-035)**
 
`instability(j) = 1 − max_{k≠draw(j)} cosine(e_j, e_k)` över R upprepade draws av samma prompt i samma temperaturcell. Mäter konsistens INOM en cell ÖVER upprepningar (skild från φ, som mäter skevhet MELLAN grupper inom EN körning). Hög = modellen återskapar inte scenariot stabilt → tunt territorium.
 
**Resultat (D-035, GPT-4o, fyra τ-punkter, R=35, N=700):**
 
| τ | mean_instability | ρ(instability, AnomalyScore) | 95%-CI |
|---|---|---|---|
| 0,2 | 0,1244 | +0,143 | [−0,005, +0,285] *(gränsfall)* |
| 0,5 | 0,1524 | +0,196 | [+0,049, +0,335] |
| 0,7 | 0,1774 | +0,290 | [+0,148, +0,420] |
| 0,9 | 0,2219 | +0,333 | [+0,194, +0,458] |
| **Poolat** | — | **+0,260** | **[+0,190, +0,328]** |
 
**Tre saker att läsa rätt:**
1. **Strikt monoton, signifikant från τ=0,5 och uppåt.** Vid τ=0,2 är resultatet ett statistiskt gränsfall (CI nuddar noll) — får INTE skrivas som "bekräftat samband vid alla τ".
2. **Mekanism bekräftad:** ρ ökar MED τ — ju mer modellen improviserar (hög temperatur), desto starkare kopplas instabilitet till corpus-avstånd. Detta är vad H-I:s hypotes förutsade: instabilitet fångar tunt territorium, och tunt territorium är mer framträdande vid hög τ.
3. **Robust mot mer data:** jämfört med D-030:s tvåpunktsresultat krympte poolat CI från 0,261 till 0,138 utan att punktestimatet flyttades → stabilt centrum, ökad precision.
> ⚠️ **Olöst confounder (bärs vidare):** korrelationen är mellan två *geometriska* egenskaper hos embeddings. Det är inte uteslutet att både hög instabilitet och hög AnomalyScore drivs av att texten landar i en gles del av embeddingrymden av ytliga skäl (ordval, syntax) snarare än semantisk novelty. För att stänga detta krävs (a) en textstatistik-kontroll (korrelerar instabilitet med ordfrekvens/längd oberoende av betydelse?) och/eller (b) mänsklig/domare-bedömning av begreppsmässig nyhet på hög/låg-instabilitets-scenarier. Ej gjort. H-I är därför "robust signal mellan två embedding-mått", inte ännu "bevisad semantisk novelty".
 
## **H-S — självöverraskning** ⚠️ **INKONKLUSIV (D-033)**
 
`surprise(s) = −(1/T) Σ_t log P_LM(token_t | föregående)`, `perplexity = exp(surprise)`, beräknat av en fast lokal referens-LM (`SURPRISE_LM_NAME` i config.py; GPT-2-medium primär, TinyLlama fallback). Mäter ovanlighet mot referensmodellens träning — en annan, bredare referens än din 10-dok-korpus.
 
**Resultat (D-033): inkonklusiv av en identifierad instrumentanledning — inte ett svagt ja eller nej.** Ankarkalibreringen hade två lager:
- **MUNDAN vs NOVEL: separerade (PASS)** efter att MUNDANE-ankarna längdjusterats för att neutralisera en token-längd-confound (kausala LM:er ger lägre PPL åt längre text). Instrumentet kan alltså skilja vanligt från ovanligt.
- **NOVEL vs NONSENS: föll.** Minst två genuint långsökta NOVEL-ankare fick högre perplexitet än fem av sex grammatiskt korrekta nonsensmeningar. **Instrumentet kan inte tillförlitligt skilja genuin novelty från osammanhängande konfabulering.**
Detta är ett **förstklassigt delfynd, inte ett misslyckat test:** det bekräftar empiriskt den pre-registrerade varningen att novelty och konfabulering har samma signatur (D-030 §1.2). H-S bidrar därför ingen evidens åt huvudfrågan (kan perplexitet spåra corpus-novelty), men ger ett konkret resultat om instrumentets gräns. Ingen modellbyte-jakt gjordes — det hade varit otillåten efterhandsjustering (fallbacken till TinyLlama var pre-registrerad endast för fallet att MUNDAN/NOVEL föll, vilket det inte gjorde).
 
## **Konvergent validitet (D-033)**
 
ρ(instability, surprise) ≈ +0,315 — H-I och H-S korrelerar svagt med varandra. **Tolkningsvarning:** detta stärker H-I:s trovärdighet endast svagt och kan INTE tolkas som dubbel bekräftelse, eftersom H-S:s egen validitet är ifrågasatt (konfabuleringsöverlappet ovan). Två signaler som korrelerar är bara meningsfullt om minst en är validerad.
 
# **12. Tredje novelty-definitionen — lucka-i-täckning (koncept, ej byggt)**
 
§7 och §11 mäter två olika sorters novelty. Det finns en tredje, konceptuellt distinkt, som är mest relevant för en verklig BCM-användning men ännu inte byggd:
 
| # | Definition | Mäter | Status |
|---|---|---|---|
| 1 | Avstånd-från-innehåll (AnomalyScore, §7) | hur långt ett scenario ligger från vad korpusen SÄGER | validerad |
| 2 | Ovanlighet-i-generering (H-I/H-S, §11) | hur ovanligt ett scenario är för en MODELL att producera | H-I robust, H-S inkonklusiv |
| 3 | Lucka-i-täckning | vad korpusen ALDRIG tar upp, ens indirekt — företagets blinda fläckar | koncept |
 
Definition 3 byter fråga från "är detta nytt" till "pekar detta på en verklig, icke-trivial lucka i den befintliga dokumentationen". Den kan INTE mätas med N(j), H-I, H-S eller AnomalyScore — alla dessa förutsätter att scenariot genererades oberoende av korpusen, vilket en lucka-sökande (RAG-baserad) agent per definition inte är. Den kräver istället ett **lucka-äkthetssteg** (är luckan verklig och inte konfabulerad/trivial?), troligen med mänsklig eller domare-baserad verifiering.
 
Full design, fällor och verifieringsmetod i `rag_kohort_koncept.md`. Status: konceptuellt bidrag för tesen + framtida arbete, ej implementerat.
 
*Embracing the Novelty of Noise · Konceptuell matematisk referens v4.0 · Uppdaterad för D-033–D-035 (H-I robust positiv, H-S inkonklusiv, tredje novelty-definition tillagd)*