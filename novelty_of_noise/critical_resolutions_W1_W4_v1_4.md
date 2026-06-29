 Embracing the Novelty of Noise — Styrningsdokument: Lösningsriktningar för CRITICAL-svagheter W1–W4
 
**Domänagnostisk version — levande dokument · v1.4**
 
> **Notering om terminologi (D-004, D-007):** Detta är ett *lösnings- och styrningsdokument*. Förbjudna termer förekommer enbart i ersättningstabeller — de är inte brott mot glossaret utan instruktionen för hur glossaret efterlevs.
>
> **🆕 Ändrat i v1.4 (D-033–D-035):**
> - **W3 (ground truth): NONSENS-kontrollen KÖRD (D-033)** — perplexitets-instrumentet (H-S) kunde inte skilja genuint novela ankare från grammatiskt korrekt nonsens. Det är ett konkret, mätt svar på W3:s kärnfråga ("hur vet du att novelty är verklig?") — för minst ett instrument är svaret att du INTE kan skilja det från övertygande nonsens.
> - **W3-B (proxy 2 perplexity): begränsning skärpt** — H-S visade att perplexitet inte tillförlitligt skiljer koherent-novelt från osammanhängande; perplexity-proxyn i koherensbatteriet ärver detta.
> - **Ny sektion: "Korpus-fria signaler i förhållande till W1–W4"** — placerar H-I/H-S och den tredje novelty-definitionen i styrningsramverket utan att låtsas att de var en av de ursprungliga fyra svagheterna.
>
> **Ändrat i v1.3 (D-017–D-032):** W1-B stängd och validerad; τ låst (D-019); backtest kört (0/3); N(j) retirerad; checklistan uppdaterad.
>
> **Ändrat i v1.2:** Statustaggar D-010–D-016; W2-A top_logprobs; W3-A platt-τ + IF-förlust; W4-A N(j)-separation; glossar v3.0.
 
## Syfte
 
Detta dokument styr hur projektet ska adressera de fyra projekt-invaliderande svagheterna (CRITICAL-tier). För varje svaghet anges två konkreta lösningsriktningar med tillräcklig detalj för att fungera som designbeslut, inte bara intentioner. Dokumentet ska läsas i kombination med `research_open_problems_v1_4.md`.
 
**Status-legend:** [OPEN] ej påbörjad · [ACTIVE] under arbete · [RESOLVED] stängd, motivering angiven
 
-----
 
## W1. MONOKULTUR — SKENBAR MÅNGFALD
 
Alla agenter delar vikter, bias och blinda fläckar. Temperaturvariation ger ytlig diversitet men inte statistisk fel-oberoende. "Wisdom of crowds" kräver fel-oberoende som arkitekturen inte levererar.
 
**Status:** ~~[ACTIVE] — W1-A partiellt löst (D-005), W1-B schemalagt (Modul 5)~~ → **[RESOLVED för PoC] — W1-A partiellt (D-005), W1-B körd och validerad (D-032)**
 
### Lösningsriktning W1-A: Heterogena basmodeller [RECOMMENDED FOR POC]
 
**Kärna:** Ersätt enfamiljsensemblen med 2–3 genuint olika basmodeller. Temperaturvariation tillämpas fortfarande inom varje modell, men diversiteten förankras nu i faktiska skillnader i träningsdata, RLHF-pipeline och arkitektur — inte bara logit-skalering.
 
**Konkret implementation:**
 
- Välj modeller från olika familjer och organisationer, t.ex.: GPT-4o (OpenAI) + Claude Sonnet (Anthropic) + Gemini Pro (Google); eller öppen variant: Mistral Large + Llama 3.1 70B + ett av ovanstående
- Behåll temperaturkohortstrukturen (Auditors/Innovators/Chaos Pilots) men applicera den per modell — varje modell bidrar med alla tre kohorter
- Frekvensberäkningen f(k,j) indexeras nu över (modell × temperatur), inte bara temperatur: f(m,k,j) = c(m,k,j) / n(m,k)
- Temperaturskevheten φ(j) beräknas som genomsnitt av φ per modell, eller rapporteras separat per modell för att fånga modellspecifik skevhet
**Mätvärde som visar att W1 är stängd:** Parvisa semantiska avstånd inom kohorten (mean cosine distance) ska vara signifikant högre i heterogen ensemble vs. enfamiljsensemble på samma prompt och temperaturinställning. Rapportera som kvot.
 
**Kostnad:** 2–3x fler API-anrop. Acceptabelt för PoC (30–100 agenter totalt fördelade över modeller snarare än multiplicerat).
 
> **→ PARTIAL (D-005).** PoC låst till två modeller (Claude Sonnet + GPT-4o) — olika organisationer, olika träningsdata. Tre-modells-ensemble och per-modell-τ-kalibrering skjuts till fullskalig fas (Tillägg 1). f(m,k,j)-indexering inte aktiverad i PoC; modell-dimensionen aggregeras för enkelhet, vilket noteras som begränsning. **Not (D-019):** Chaos-kohorten är i praktiken en GPT-4o-konstruktion — Claude kan inte nå samma hög-τ-regim (maxtemp 1,0; D toppar vid τ≈0,71). **Skärpt relevans (D-035):** H-I är hittills testad enbart på GPT-4o — om signalen är modellspecifik snarare än generell är W1:s monokultur-oro direkt relevant för projektets enda positiva fynd. Cross-model-replikation av H-I är ett namngivet, ej genomfört nästa steg.
 
### Lösningsriktning W1-B: Kvantifiera effektiv diversitet [REQUIRED REGARDLESS]
 
**Kärna:** Oavsett om W1-A implementeras måste systemet rapportera ett mått på faktisk ensemble-diversitet, inte anta den. "Vi använde tre temperaturnivåer" är inte ett diversitetsmått.
 
**Konkret implementation:**
 
- **Mått 1 — Intra-ensemble semantisk spridning:** Beräkna parvisa cosine-avstånd mellan alla agenters outputs per prompt. Rapportera mean och std. Låg mean + låg std = monokultur. Formel: D = (1/|P|) · Σ_{i≠j} (1 − CosSim(e_i, e_j)) där P är mängden agent-output-embeddings för en given prompt.
- **Mått 2 — Temperaturförklarad varians:** Kör en varians-dekomposition: hur stor andel av semantisk spridning förklaras av temperatur vs. slumpmässig seed vs. modell (om W1-A)? Om temperatur förklarar < 20% av variansen är temperaturkohort-strukturen svagt motiverad — det är ett viktigt empiriskt resultat oavsett riktning.
- **Mått 3 — Unique scenario rate per kohort:** Andelen scenarier som genereras ENBART av Chaos Pilots och aldrig av Auditors. Om denna rate är låg genererar hög temperatur inte genuint annorlunda innehåll — bara mer brus kring samma kärna.
**Mätvärde som visar att W1-B är stängd:** Alla tre mått rapporterade i PoC-rapport med distribution, inte bara punktestimat. Minst ett mått visar att ensemblen är icke-trivial.
 
> ~~**→ SCHEMALAGT (Modul 5, diversity.py, Fas 3).**~~ → ✅ **RESOLVED och VALIDERAD (D-032).** Kört: intra-ensemble D≈0,63–0,72, inter-modell-diversitet 0,69–0,76 — ensemblen är icke-trivial och mångfalden genuin. **Detta är ett av projektets två kärnbidrag** (det andra: AnomalyScore-separation). Mått 2 (temperaturförklarad varians) och Mått 3 (unique scenario rate per kohort) rapporteras i PoC-rapporten; not: Chaos-asymmetrin (D-019) påverkar Mått 3 på Claude-sidan. **Tillägg (D-035):** H-I-utökningen gav en ny, riktad diversitets-datapunkt — mean_instability ökar monotont med τ (0,124 → 0,222 över τ=0,2→0,9), ett konkret kvantitativt stöd för att temperatur faktiskt påverkar output-spridning på den specifika modellen.
 
-----
 
## W2. TEMPERATUR ≠ ENTROPI — METAFOR MASKERAR SOM MEKANISM
 
Temperatur skalar logits före softmax. Det är INTE Shannon-entropi, inte termodynamisk entropi, och sambandet är inte linjärt eller modellinvariant. Termodynamisk framing är marknadsföring, inte matematik.
 
**Status: [RESOLVED]** — W2-A (D-002, D-007, **τ låst D-019**), W2-B (terminologidisciplin + glossar)
 
### Lösningsriktning W2-A: Empirisk karakterisering av temp → output-diversitet [RECOMMENDED]
 
**Kärna:** Mät det faktiska sambandet mellan temperaturinställning och output-diversitet empiriskt, per modell. Gör sambandet till data, inte antagande.
 
**Konkret implementation:**
 
- **Steg 1 — Mät token-distributionens diversitet per temperatursteg:** För τ ∈ {0.1, 0.3, 0.5, 0.7, 0.9, 1.1, 1.3, 1.5, 1.7, 2.0}: kör N=50 samplingar av samma prompt. Beräkna sampled-token-diversitet över det genererade token-vokabuläret: H_sampled(τ) = −Σ_t p(t|τ) log p(t|τ) där p(t|τ) är observerad frekvens av token t över de N samplingarna. *(Omdöpt från "Shannon-entropi" per D-007 — se nedan.)*
- **Steg 2 — Mät semantisk diversitet per temperatursteg:** För samma τ-värden, beräkna D(τ) = mean pairwise cosine distance över embeddings av de N samplingarna.
- **Steg 3 — Rapportera kurvan, inte bara riktningen:** Sambandet är troligen monotont men icke-linjärt och modellspecifikt. Visa kurvan. Identifiera var marginalavkastningen på diversitet planar ut. Detta är det empiriska underlaget för varför just dina temperaturvärden väljs — inte "hög temperatur = hög entropi" som axiom.
**Mätvärde som visar att W2-A är stängd:** En figur med H_sampled(τ) och D(τ) per basmodell, med konfidensintervall, som motiverar de valda temperaturvärdena kvantitativt.
 
> **→ RESOLVED (D-002, D-007, D-016, D-019).** Kalibreringen körs som tidig aktivitet före config-lås (Modul 6). Token-måttet uppgraderat per D-016: per-steg-entropi via top_logprobs (topp-20 kandidater per position) är nu PoC-leverans — en trunkerad topp-K-approximation, inte "Shannon-entropi" (full distribution otillgänglig via API:t). Det poolade sampled-token-måttet stryks som primärt mått. **D(τ) bär det primära argumentet** för τ-valen (robust, fungerar på båda modellerna). **τ NU LÅST (D-019):** Auditors=0,2, Innovators=0,7 (starkaste cross-check: D_gpt4o=0,305 ≈ D_claude=0,304), Chaos GPT-4o=1,3 / Claude=0,9. **Empirisk modell-asymmetri bekräftad:** Anthropic-API:t accepterar ej τ>1,0 och Claudes D(τ) toppar redan vid τ≈0,71 — Claude har ingen distinkt Chaos-regim. D_claude-cross-check existerar bara för τ=0,1–0,9 (D-020). **Förstärkt av D-034/D-035:** H-I:s ρ ökar monotont med τ — ett ytterligare mätt exempel på att τ har en reell, ordnad effekt, helt utan termodynamiskt språk.
 
### Lösningsriktning W2-B: Terminologisk sanering i alla dokument [REQUIRED REGARDLESS]
 
**Kärna:** Oavsett om W2-A implementeras måste termodynamikspråket demoteras till explicit metafor i alla akademiska och tekniska texter. Det är ett språkdisciplinbeslut, inte ett implementationsbeslut.
 
**Konkreta ändringar (byt ut → ersätt med):**
 
| Förbjuden term | Ersättning |
|---|---|
| "entropy control" | "temperature modulation" / "sampling temperature τ" |
| "thermodynamic cohorts" | "temperature cohorts" / "sampling cohorts" |
| "edge of chaos" | "high-temperature regime" |
| "stochastic serendipity" | "high-diversity sampling" (om empiriskt belagt, annars stryk) |
| "Chaos Pilots" | behålls som intern label om märkt som metafor, aldrig i formella påståenden |
 
**Formel som ska stå i alla metodavsnitt:** "Sampling temperature τ rescales logits z_i before softmax: p_i(τ) = exp(z_i/τ) / Σ_j exp(z_j/τ). Higher τ flattens the distribution; lower τ sharpens it toward the mode. We use τ as a control variable for output diversity, not as a direct measure of information-theoretic entropy."
 
**Mätvärde som visar att W2-B är stängd:** Spot-check av alla dokument: noll förekomster av "entropy" som teknisk term utan kvalificering, noll förekomster av "thermodynamic" som mer än explicit metafor.
 
> **→ RESOLVED (glossar, D-007).** Glossar låst med förbjudna-termer-tabell. Briefen isolerad som icke-normativ (D-004). Detta referensdokument behåller termerna enbart i ersättningstabellen ovan, vilket är dess syfte.
 
-----
 
## W3. GROUND TRUTH — HUR VET DU ATT NOVELTY ÄR VERKLIG?
 
Mänsklig validering skalar inte. LLM-domare delar träningsdata med generatorerna (korrelerade fel). Utan ett objektivt valideringsprotokoll är systemet en demo, inte ett vetenskapligt bidrag.
 
**Status:** ~~[ACTIVE] — W3-A (D-006, event låst), W3-B (Modul 7 schemalagt)~~ → **[ACTIVE] — W3-A KÖRT (D-026–D-031, negativt men giltigt), W3-B implementerad, NONSENS-kontroll körd (D-033)**
 
### Lösningsriktning W3-A: Temporal backtesting som empirisk ryggrad [RECOMMENDED]
 
**Kärna:** Sila systemet ENBART på data från före tidpunkt T. Testa om systemet surfar scenarier som blev verkliga/kända efter T men var frånvarande i pre-T-korpusen. Detta är den närmaste approximationen av objektiv novelty ground truth som är operationellt genomförbar.
 
**Konkret implementation för risk-PoC:**
 
Välj en historisk händelse med tydlig pre/post-T-struktur. Kandidater som övervägdes:
 
- Event A: COVID-19 supply chain disruption (T = december 2019)
- Event B: SWIFT-sanktioner mot Ryssland (T = januari 2022)
- Event C: SVB-kollaps och bankstress (T = mars 2023)
- **Steg 1 — Bygg pre-T-korpus:** Samla ISO-standarder, WEF risk reports, BCM-dokument publicerade FÖRE valt T. Verifiera att det specifika scenariot INTE förekommer i korpusen.
- **Steg 2 — Kör systemet:** Kör full pipeline på pre-T-korpusen. Extrahera top-N scenarier rankade efter N(j).
- **Steg 3 — Bedöm retroaktivt:** Bedöm om något av top-N-scenarierna semantiskt matchar den verkliga händelsen. Använd CosSim ≥ θ_match som matchningströskel (motivera tröskeln separat).
- **Steg 4 — Jämför mot baseline:** Kör samma bedömning för baseline-system. Rapportera om systemet rankar det matchande scenariot högre än baselines.
**Mätvärde som visar att W3-A är stängd:** Minst ett backtesting-experiment dokumenterat med explicit pre-T-korpus, verifierad frånvaro av target-scenariot, rank vs. baseline, och CosSim-matchning. Noll-resultat är acceptabelt och rapporterbart.
 
> **→ RESOLVED som design (D-006, D-013); KÖRT (D-026–D-031).** Event låst till **Event C: SVB, T = mars 2023**. COVID förkastat: pandemidriven systemrisk var INTE frånvarande i WEF-rapporter före 2019. Matchningströskeln θ_match kalibrerad mot embedding-modellen (**θ_match=0,55 låst, D-017**). Platt-τ-ablation tillagd som tredje baseline (D-013). IF-förlust explicit deklarerad som informativt utfall (D-013).
>
> **KÖRT UTFALL (D-026/D-029/D-031):** Pre-T-korpus byggd; absens-verifiering omformulerad (binär frånvaro höll inte — 7/11 dok ≥ θ_absens — → relativ corpus-novelty, D-024). **Ensemblen slog 0/3 baselines** (Isolation Forest vann 75 vs 81; naiv + platt-τ tie). **Inget scenario nådde θ_match** (bästa 0,387 < 0,55) — en konkret recall-miss. SVB-proxy rankades sist på både N(j) och AnomalyScore. ρ(N(j), AnomalyScore) = 0,286 → 0,228 → 0,181 (förorenad → reparsad → ren) — svag, trend nedåt när parsnings- (D-027) och truncation-buggar (D-028c) rensades. **Nollresultatet är giltigt och rapporterat** — och ledde till att N(j) retirerades (D-032).
>
> **GROUND-TRUTH-FRÅGAN SKÄRPT (D-033):** W3:s kärnfråga är "hur vet du att en novelty-signal pekar på något verkligt och inte rimligt-låtande nonsens?" Den frågan fick ett konkret, mätt svar via NONSENS-kontrollgruppen i D-030:s ankarkalibrering: perplexitets-instrumentet (H-S) kunde INTE skilja genuint novela ankare från grammatiskt korrekt nonsens (minst två NOVEL-ankare fick högre perplexitet än fem av sex nonsensmeningar). **För minst ett instrument är W3:s farhåga alltså inte bara en risk utan ett bekräftat faktum:** novelty och konfabulering har samma signatur. Detta är ett positivt metodfynd (det avgränsar exakt vad en perplexitets-baserad novelty-signal kan och inte kan påstå), inte ett misslyckande.
 
### Lösningsriktning W3-B: Dekomponera validering till mätbara proxies [REQUIRED REGARDLESS]
 
**Kärna:** Ersätt "validerat av LLM-domare" med en pipeline av mätbara proxies som var och en adresserar en specifik aspekt av validitet. Ingen enskild proxy löser problemet — kombinationen ger defensibel rigor.
 
- **Proxy 1 — NLI-entailment mot källkorpus:** DeBERTa-v3-large-mnli bedömer om varje scenario är consistent/contradictory mot källdokument. Score: andel "neutral/entail". Scenarier med > 30% contradictions flaggas för manuell granskning.
- **Proxy 2 — Perplexity under referensmodell:** Beräkna perplexity under en liten deterministisk modell (GPT-2). Extremt hög = troligen nonsens; extremt låg = troligen memorerat. Målzon: median ± 2 std av valida mänskliga riskscenarier.
- **Proxy 3 — Intern självkonsistens:** Generera 3 parafraseringar (T=0.3), beräkna parvis CosSim. Hög konsistens (> 0.85) indikerar kohesivt scenario.
- **Proxy 4 — Inter-rater reliability:** Om mänskliga experter bedömer ett urval: Cohen's/Fleiss' kappa. κ < 0.4 = anekdot. Målvärde: κ ≥ 0.6.
**Mätvärde som visar att W3-B är stängd:** Alla fyra proxies implementerade och rapporterade. Explicit statement om att ingen enskild proxy är tillräcklig — de rapporteras som ett batteri, inte en enda koherenspoäng.
 
> **→ IMPLEMENTERAD (Modul 7, proxy_bundle.py, Fas 4).** Rank-konkordansen N(j)↔AnomalyScore rapporteras med Spearman ρ + **95%-CI** (D-022/D-029 — aldrig punktestimat). **Skärpt begränsning (D-033):** Proxy 2 (perplexity) återanvändes konceptuellt i det korpus-fria H-S-verktyget — och DÄR visade den sig oförmögen att skilja genuint novela scenarier från grammatiskt korrekt nonsens. Samma instrument används i koherensbatteriet med motsatt syfte (filtrera bort nonsens), och ärver därför samma svaghet: en text som perplexity-proxyn flaggar som "ovanlig" kan vara antingen koherent-novel eller osammanhängande. Proxy 2 får inte vägas tungt i en aggregerad koherensbedömning, och dess begränsning ska skrivas ut explicit i PoC-rapporten. Håll isär de två användningarna (novelty-signal vs koherensfilter) men erkänn att svagheten är gemensam.
 
-----
 
## W4. NOVELTY ODEFINIERAT — BLANDAR FYRA LITTERATURER
 
"Novelty", "unknown unknown", "Black Swan", "fat-tail" och "semantic outlier" används som synonymer men har inkompatibla formella definitioner. En expert-reviewer pouncar omedelbart.
 
**Status: [RESOLVED]** — W4-A (D-001, **N(j) retirerad D-032**), W4-B (glossar)
 
### Lösningsriktning W4-A: Välj EN operationell definition och lås den [REQUIRED]
 
**Kärna:** Projektet måste välja exakt ett novelty-begrepp att operationalisera formellt. Övriga begrepp ska antingen disklameras explicit eller användas enbart i kommunikativ/motiverande kontext — aldrig i formella påståenden.
 
**Rekommenderad operationell definition (mest defensibel):** "Semantic novelty relative to a specified baseline corpus, conditioned on coherence."
 
Formellt: Novelty(s_j | C) = (1 − max_{d ∈ C} CosSim(e_j, e_d)) · Coherence(s_j) där C är baseline-korpusen och e_j är embedding av scenario s_j.
 
**Vad definitionen INTE påstår:** att s_j är ett Taleb-Black Swan; att s_j är okänt för mänskligheten (bara okänt relativt C); att s_j nödvändigtvis är fat-tail; att s_j är genuint ny information om LLM:ens träningsdata.
 
**Vad definitionen FAKTISKT påstår:** "s_j är en rekombination av kända koncept till en konfiguration som inte finns representerad i den specificerade källkorpusen, och som passerar ett koherensfilter." Detta är värdefullt och försvarbart. Överpåståendet är fatalt.
 
**Ersättningar i formella avsnitt:** "Black Swan" → "low-frequency, high-impact scenario" eller stryk · "unknown unknown" → "corpus-novel scenario" · "fat-tail event" → "tail-risk scenario" eller stryk · "anomaly" → "semantic outlier relative to baseline corpus" · "novel" → "corpus-novel" (med hänvisning till C).
 
> **→ RESOLVED (D-001, D-010); N(j)-HYPOTESEN PRÖVAD OCH FÖRKASTAD (D-032).** Definition låst. Kritisk tilläggsprecisering per D-010: N(j) är en ensemble-intern rankningssignal — INTE en operationalisering av D-001-definitionen. AnomalyScore = 1 − max CosSim(e_j, C) beräknas separat i scorer.py och är den direkta operationaliseringen av D-001. **Korrelationen mellan N(j)-rankning och AnomalyScore-rankning var en testbar hypotes — backtestet prövade den och den föll** (ρ≈0,18 över tre mätningar) → **N(j) retirerad som rangordningsmekanism (D-032)**, men mäts/redovisas fortsatt som ärligt negativt fynd. θ_novelty och θ_absens sammanslagna till ett namn (θ_absens) per D-012, **låst till 0,30 (D-017)**. **Tillägg (D-024):** corpus-novelty omformulerad från binär frånvaro till *relativ sällsynthet* i korpus-chunk-fördelningen — absens höll inte empiriskt. **Tillägg (D-035):** projektet skiljer nu tre distinkta novelty-definitioner (avstånd-från-innehåll = AnomalyScore; ovanlighet-i-generering = H-I/H-S; lucka-i-täckning = koncept). W4-A:s låsta definition är den första; de andra två är formellt avgränsade i glossar v5 och `rag_kohort_koncept.md`.
 
### Lösningsriktning W4-B: Skriv ett explicit glossar och lås det tidigt [REQUIRED REGARDLESS]
 
**Kärna:** Inkonsekvent terminologi dödar trovärdigheten. Ett låst glossar är ett enkelt men kritiskt leverabel.
 
Glossaret ska definiera: Corpus-Novel Scenario, Baseline Corpus (C), Temperature Cohort, Coherence (proxy-bundle), Anomaly Score, Impact (domain adapter), Novelty Score N(j), och avgränsa N(j) från den bredare N_novelty = A × C × I.
 
**Mätvärde som visar att W4-B är stängd:** Spot-check av alla projektdokument: varje förekomst av förbjudna termer i formella avsnitt är antingen ersatt eller explicit kvalificerad med hänvisning till glossaret.
 
> **→ RESOLVED (glossar v5.0, D-010–D-035).** Alla begrepp definierade. Glossaret är enda auktoritativa terminologikällan. N(j)-posten omskriven för D-010-separationen **och försedd med retireringsbanner (D-032)**. AnomalyScore specificerad som separat kolumn **och markerad som validerat bidrag**. Per-steg-entropin via top_logprobs definierad korrekt (D-016). θ_novelty/θ_absens sammanslagna (D-012). **Glossar v5 (D-033–D-035)** lade till korpus-fria signaler med faktiska resultat, posten "Lucka-i-täckning", och två nya förbjudna-term-rader (mot att skriva H-I som "bevisad semantisk novelty" och H-S som ett ja/nej-svar). **Synken D-017→D-035 drog plandokumenten i kapp med loggen** i två omgångar.
 
-----
 
## NYTT: KORPUS-FRIA SIGNALER I FÖRHÅLLANDE TILL W1–W4 (D-030–D-035)
 
De korpus-fria signalerna (H-I, H-S) och den tredje novelty-definitionen (lucka-i-täckning) var INTE en av de fyra ursprungliga CRITICAL-svagheterna. De uppstod som ett eget forskningsspår efter att W4-A:s N(j)-hypotes föll. De placeras här endast för att visa hur de relaterar till styrningsramverket — inte för att hävda att de stänger någon av W1–W4.
 
- **Mot W4 (novelty-definition):** H-I/H-S testade om novelty kan mätas KORPUS-FRITT — alltså med referensen flyttad från C till en modells beteende/träning. Resultatet skärper W4-A snarare än ersätter den: novelty kräver fortfarande en namngiven referens (ren referensfri novelty är inkoherent), men referensen behöver inte vara just C. **H-I (robust, ρ=+0,260) visar att en kontinuerlig korpus-fri signal faktiskt kan spåra corpus-novelty** — det starkaste positiva resultatet i projektet, med en olöst embedding-confounder (H7 i `research_open_problems_v1_4.md`).
- **Mot W3 (ground truth):** H-S:s NONSENS-kontroll gav W3 ett konkret mätt svar — perplexitet kan inte skilja novelty från konfabulering. Det stänger inte W3 men avgränsar exakt vad ett perplexitets-instrument får påstå.
- **Mot W1 (monokultur):** H-I är testad enbart på GPT-4o. Om signalen är modellspecifik är W1:s monokultur-oro direkt relevant — cross-model-replikation av H-I är det namngivna nästa steget.
- **Tredje novelty-definitionen (lucka-i-täckning):** byter fråga från "är detta nytt" till "pekar detta på en verklig lucka i C". Den är mest relevant för verklig BCM-användning men kräver ett eget lucka-äkthetssteg (mänsklig/domare-baserad) och är ej byggd. Full design i `rag_kohort_koncept.md`. Den löser ingen av W1–W4 men är den mest säljbara produktriktningen om den verifieras.
-----
 
## SAMMANHANG: HUR W1–W4 HÄNGER IHOP
 
**W1 och W2 är arkitekturella problem** — de kräver designbeslut INNAN PoC byggs. W1-A påverkar kostnadsmodell och API-setup. W2-A påverkar val av τ-värden. Båda kan adresseras parallellt under förberedelsearbetet.
 
**W3 och W4 är epistemiska problem** — de kräver metodologiska beslut om vad systemet påstår och hur det valideras. W4-A bör göras FÖRST eftersom det påverkar vad W3-A ska mäta. Ordning: W4-A → W4-B → W3-B → W3-A.
 
**Minsta möjliga PoC som stänger alla fyra (med aktuell status):**
 
1. Lås operationell definition (W4-A) → **klart (D-001)** + **N(j)-hypotesen prövad/förkastad (D-032)**
2. Skriv glossar (W4-B) → **klart (glossar ~~v2.0~~ → v5.0)**
3. Välj och motivera τ-värden empiriskt (W2-A) → ~~schemalagt (Modul 6, D-002/D-007)~~ → **klart, τ LÅST (D-019)**
4. Sanera terminologi i alla dokument (W2-B) → **klart (glossar + D-004)**
5. Kör med 2+ basmodeller (W1-A) → **klart för PoC (D-005, två modeller)**
6. Rapportera diversitetsmått (W1-B) → ~~schemalagt (Modul 5)~~ → **klart och VALIDERAT (D-032): D≈0,63–0,72**
7. Implementera proxy-valideringsbatteri (W3-B) → ~~schemalagt (Modul 7)~~ → **implementerat (ρ + 95%-CI, D-022)**
8. Kör ett backtesting-experiment (W3-A) → ~~schemalagt (Modul 8, SVB, D-006)~~ → **KÖRT (D-026–D-031): 0/3 baselines, ingen match, N(j) retirerad**
Plus, tillagt sedan v1.0: embedding-karakterisering som gate (D-008, adresserar H4) körs före allt annat → **klart, fyra trösklar låsta (D-017), Basel III exkluderad (D-018).**
 
**Tillagt sedan v1.2 (öppet):** korpus-integritet (ISO/COSO-byte + dokumentantal 9-vs-10, C5) återstår innan slutresultat. **Korpus-fria signaler (D-030) är inte längre öppna — KÖRDA (D-033–D-035): H-I robust positiv, H-S inkonklusiv.** Den tredje novelty-definitionen (lucka-i-täckning, C6) är koncept, ej byggd.
 
Ingen av dessa är exotisk hårdvara eller lång forskning. De är metodologisk disciplin — skillnaden mellan en PoC som håller för scrutiny och en som ser övertygande ut men kollapsar vid första tekniska frågan.
 
-----
 
*Embracing the Novelty of Noise · Critical Resolutions W1–W4 · v1.4 · Status uppdaterad mot D-001–D-035 (W3 ground-truth skärpt av NONSENS-kontroll, korpus-fria signaler placerade i ramverket, glossar v5-referenser)*