# Embracing the Novelty of Noise — Glossar
 
**v5.0 | Status: UTKAST — ej låst**
 
Detta glossar är projektets enda auktoritativa källa för terminologi. När ett begrepp används i kod, rapport eller akademisk text ska det stämma med definitionen här. Varje ändring får ett nytt versionsnummer och en kort notering — resonemangsspåret ska alltid vara synligt. Aldrig tysta överskrivningar.
 
> **🆕 Ändrat i v5.0 (beslut D-033–D-035) — synkar glossaret från D-032 fram till nuvarande projektstatus:**
> - **Korpus-fria novelty-signaler: status ändrad från "EJ kört" till FAKTISKA RESULTAT.** H-I (resample-instabilitet) kördes och robusthetstestades över fyra τ-punkter (D-030/D-033/D-034/D-035) → **robust, svagt-positiv, mekanistiskt förklarbar.** H-S (självöverraskning) → **inkonklusiv pga instrumentbegränsning** (konfabuleringskontrollen föll, D-033). Detta är den största uppdateringen sedan v4.
> - **Ny post: Lucka-i-täckning (tredje novelty-definitionen).** Konceptuellt distinkt från corpus-avstånd och ovanlighet-i-generering. Status: koncept, ej byggt. Full design i `rag_kohort_koncept.md`.
> - **Ny förbjuden-term-rad:** att skriva H-I som "bevisad semantisk novelty" — den olösta embedding-confoundern (D-035) gör att H-I är "robust signal mellan två embedding-mått", inte ännu bevisad semantisk novelty.
> - **H-S:s post under "Korpus-fria signaler" uppdaterad** med konfabulerings-resultatet och anchor-längd-confoundern.
>
> **Ändrat i v4.0 (beslut D-017–D-032):** N(j) retirerad som rangordningsmekanism; cosine-trösklar/τ/hyperparametrar låsta; Corpus-Novel Scenario omformulerat till relativ sällsynthet; två validerade bidrag (mångfald + AnomalyScore) tillagda; korpus-fria signaler tillagda som pre-registrering.
>
> **Ändrat i v3.0 (beslut D-010–D-016):** N(j)/AnomalyScore-separation; top_logprobs-mått; θ-sammanslagning; shrinkage/count-golv; ablation.
 
-----
 
## Kärnbegrepp
 
### Corpus-Novel Scenario
 
> ⚠️ **UPPDATERAD (D-024): den binära definitionen nedan höll INTE empiriskt.** Absens-verifieringen (D-024) visade att 7 av 11 korpusdokument låg över θ_absens mot SVB-targetet — SVB-mekanismens makrokontext (räntehöjningscykel, likviditetsrisk) finns alltså i korpusen. Begreppet är därför omformulerat från *binär frånvaro* till *relativt sällsynt i korpus-chunk-fördelningen* (se **Relativ corpus-novelty** nedan). Den ursprungliga definitionen behålls för resonemangsspårets skull.
 
Ett genererat scenario s_j sådant att dess semantiska avstånd till alla dokument i baseline-korpusen C understiger tröskeln θ_absens:
 
> CosSim(e_j, e_d) < θ_absens för alla d ∈ C
 
**Vad begreppet påstår:** att s_j är en rekombination av kända koncept till en konfiguration som inte finns representerad i C.
 
**Vad begreppet INTE påstår:**
- Att s_j är okänt för mänskligheten
- Att s_j är ett Taleb Black Swan
- Att s_j är genuint ny information relativt LLM:ens träningsdata
- Att s_j nödvändigtvis har hög sannolikhet att inträffa
Tillåtna synonymer (intern kommunikation): "outlier scenario", "novel scenario". Förbjudna synonymer i formella texter: "Black Swan", "unknown unknown", "fat-tail event".
 
### Relativ corpus-novelty *(D-024)*
 
Andelen corpus-chunks med lägre CosSim mot target-scenariot än det bäst-matchande ensemblescenariot. Mäts i `backtester.py` som `relative_corpus_novelty`. Ersätter det binära absens-påståendet: i stället för "scenariot är frånvarande i C" påstås "scenariot ligger glesare mot target än X % av korpusens chunkar".
 
> **Not (D-031):** `relative_corpus_novelty` och `best_match CosSim` VARIERAR mellan körningar — de mäter mot DEN körningens bästa scenario, inte ett absolut korpusmått. Detta är korrekt modellering, inte en bugg. Tidigare framing (D-026/D-029) behandlade dem felaktigt som körnings-invarianta "hårda invarianter".
 
### Baseline Corpus (C)
 
Den specificerade mängd källdokument mot vilken novelty beräknas. Novelty är alltid relativ till C — aldrig absolut.
 
C måste anges explicit per experiment med dokumentnamn och version, publiceringsdatum (relevant för temporal backtesting) och motivering för inkludering.
 
Novelty utan specificerad C är ett meningslöst påstående.
 
> **Realiserad C för SVB-backtestet (D-018, D-023, D-024):** generisk enterprise-BCM- och riskhanteringslitteratur. **Basel III exkluderat som out-of-scope** (D-018; CosSim(target, Basel III)=0,591 redovisas som H5-ärlighetsnotering, inte dolt). BCI Good Practice Guidelines exkluderat (betalvägg). ISO 22301 (skannad PDF) och Aon GRMS (OCR-artefakter) exkluderade. ISO 22301/31000 + COSO ERM kördes på provisoriska filer (byts mot legitim fulltext, ommätning loggas). **OBS — antal dokument i aktiv C är oklart:** D-024 anger 9 i text men 10 i sin egen tabell. Detta måste avgöras innan slutresultat (egen logg-post). Se `corpus_manifest`.
 
### Sampling Temperature (τ)
 
En skalärparameter som modifierar logit-fördelningen före softmax-sampling:
 
> p_i(τ) = exp(z_i / τ) / Σ_j exp(z_j / τ)
 
Högt τ plattar ut fördelningen → fler lågsannolikhetstokens samplas. Lågt τ skärper fördelningen → sampling koncentreras mot lägestoken.
 
τ används som kontrollvariabel för output-diversitet. τ är INTE ett direkt mått på informationsteoretisk entropi — sambandet med output-variation är empiriskt och modellspecifikt, och mäts explicit i Modul 6 (entropy_curve.py).
 
> **Not (D-019/D-020):** Anthropic-API:t accepterar inte τ > 1,0 (`temperature: range: 0..1`). Claudes diversitet D(τ) toppar dessutom redan vid τ≈0,71 och faller därefter. Detta gör Chaos-kohorten modell-asymmetrisk (se nedan).
 
### Temperature Cohort
 
En grupp agenter som samplar vid samma temperaturvärde τ. Tre kohorter används i PoC:
 
> ⚠️ **UPPDATERAD (D-019): τ-värdena är nu LÅSTA och Chaos Pilots är MODELL-ASYMMETRISK.** Den gamla tabellen (provisoriska, symmetriska värden) är överstruken; den nya gäller.
 
~~| Kohort | τ | Vikt w(k) | Andel agenter |~~
~~|---|---|---|---|~~
~~| Auditors | provisoriskt 0.2 | 0.50 | 25% |~~
~~| Innovators | provisoriskt 0.7 | 0.35 | 50% |~~
~~| Chaos Pilots | provisoriskt 1.3 | 0.15 | 25% |~~
 
| Kohort | τ (LÅST D-019) | Vikt w(k) | Not |
|---|---|---|---|
| Auditors | **0,2** (båda modeller) | 0,50 | Cross-checkad på GPT-4o + Claude |
| Innovators | **0,7** (båda modeller) | 0,35 | Starkaste cross-check-punkten: D_gpt4o=0,305, D_claude=0,304 (Δ=0,001) |
| Chaos Pilots | **GPT-4o=1,3 / Claude=0,9** | 0,15 | **Asymmetrisk.** Claude kan ej nå GPT-4o:s Chaos-regim (maxtemp 1,0; D toppar vid τ≈0,71). Chaos är i praktiken en GPT-4o-konstruktion. |
 
> **KÄND BEGRÄNSNING (D-019):** D_claude-cross-check existerar bara för τ=0,1–0,9 (permanent, per D-020). Per-modell-τ-kalibrering (W1-A) skjuts till Del 2. Kohortnamnen är kommunikativa labels — de används aldrig som tekniska påståenden om systembeteende.
 
### Novelty Score N(j) — ensemble-intern rankningssignal
 
> 🔴 **STATUS (D-032): N(j) ÄR RETIRERAD SOM RANGORDNINGSMEKANISM.**
> N(j) mäts och rapporteras fortfarande — det negativa fyndet döljs inte — men används **INTE** längre för att välja ut "topscenarier". Skälet: tre oberoende mätningar av rangkorrelationen mot AnomalyScore gav konsekvent svaga/okraftfulla resultat:
>
> | Körning | Data-tillstånd | ρ | p | N |
> |---|---|---|---|---|
> | D-026 | Förorenad (parser + truncation) | 0,2859 | 0,010 | 81 |
> | D-029 | Reparsad (parser-fix) | 0,2283 | 0,252 | 27 |
> | D-031 | Helt ren (parser- + truncation-fix) | 0,1813 | 0,347 | 29 |
>
> ρ MINSKADE när artefakterna rensades bort. N(j):s svaghet är strukturell (frekvens/count-baserad, inte semantisk distans), inte en bugg som kan parameter-justeras bort (D-021 låste α, β, k — retroaktiv justering förbjuden). Hela avsnittet behålls nedan för resonemangsspårets skull och för att N(j) fortfarande beräknas/redovisas.
 
Kombinerar sällsynthet i konsensus och temperaturskevhet:
 
> N(j) = (1 − P(j)) · σ(α · φ(j) − β) · c_total(j) / (c_total(j) + k)
 
där σ(x) = 1 / (1 + e^(−x)) är den logistiska funktionen och k är shrinkage-konstanten.
 
Komponenter:
- (1 − P(j)): sällsynthetsfaktor — undertrycker konsensusscenarier
- σ(α · φ(j) − β): mjukt filter mot brus via temperaturskevhet
- c_total(j) / (c_total(j) + k): shrinkage-faktor som dämpar engångsträffar
**KRITISK DISTINKTION (D-010):** N(j) är en *ensemble-intern rankningssignal* — den rankar scenarios efter sällsynthet och temperaturskevhet inom ensemblen. N(j) är INTE en direkt operationalisering av corpus-novelty-definitionen (D-001). Huruvida N(j)-rankning korrelerar med AnomalyScore-rankning (D-001) är en empirisk hypotes som backtestet prövar. Påstå aldrig att "N(j) mäter corpus-novelty" — påstå att "N(j) är en ensemble-intern signal vars förmåga att ranka corpus-novela scenarier högt testas mot AnomalyScore och baselines."
 
> **Utfallet av den hypotesen (D-032):** prövad och förkastad. N(j) rankar inte corpus-novela scenarier tillförlitligt. Detta är ett publicerbart negativt metodfynd, inte ett dolt misslyckande.
 
Count-golv: scenarier med c_total < m ~~(start m = 2–3)~~ → **m = 2 (LÅST D-021)** rankas inte i top-listan utan flaggas som "single-agent, ofiltrerat" (D-011).
 
Hyperparametrar ~~(kalibreras mot testdata via sensitivity analysis, M3)~~ → **LÅSTA via M3 sensitivity analysis (D-021):** **α = 5,0** (branthet), **β = 0,5** (tröskelposition), **ε = 0,05** (shrinkage i φ-nämnaren), **k = 3** (shrinkage i N(j)), **m = 2** (count-golv). 455/500 testade parameteruppsättningar klarade alla designkrav → systemet är robust, inte precisionskänsligt, i detta rum.
 
### Plausibilitetspoäng P(j)
 
Viktat genomsnitt av generationsfrekvens över alla temperaturkohorter:
 
> P(j) = Σ_k w(k) · f(k,j)
 
där f(k,j) = c(k,j) / n(k) är andelen agenter i kohort k som genererade scenario j.
 
P(j) mäter hur brett representerat ett scenario är i ensemblen — inte hur sannolikt det är att inträffa i verkligheten. Hög P(j) = konsensusscenario. Lågt P(j) = sällsynt i ensemblen.
 
### Temperaturskevhet φ(j)
 
Normaliserad differens i generationsfrekvens mellan hög- och lågtemperaturkohorter:
 
> φ(j) = [f(hög,j) − f(låg,j)] / [f(hög,j) + f(låg,j) + ε]
> φ(j) ∈ (−1, 1)
 
- φ ≈ +1: scenariot dyker upp hos kreativa agenter, inte konservativa
- φ ≈ 0: jämnt fördelat eller frånvarande i båda grupper
- φ ≈ −1: domineras av konservativa agenter (konsensusscenario)
ε är en Laplace-shrinkage-konstant som dämpar φ för scenarier med få totala observationer ~~— kalibreras mot data, inte fast 0.01 (D-011)~~ → **låst till 0,05 (D-021)**.
 
> **Känd biasmekanism (D-027/D-028c):** φ belönade i den förorenade körningen en markdown-formateringsskillnad (fetstilsrubrik vs level-3-rubrik) i stället för semantik, eftersom Auditor-agenter (τ=0,2) skrev rubriker utan blankrad (→ c_aud=0 i rubrikkluster) medan Innovator/Chaos skrev med blankrad. Dessutom: truncation kapade Auditor-output systematiskt (alla 29 Claude-agenter träffade max_tokens=2048), vilket deflaterade c_aud och tryckte upp N(j) för chaos-genererade scenarier. Båda buggarna är åtgärdade (parser-fix D-027, ren omkörning max_tokens=8192 D-031), men de är skälet till att N(j)-resultaten före D-031 är ogiltigförklarade.
 
### Anomaly Score (AnomalyScore)
 
> ✅ **STATUS (D-032): AnomalyScore är ett av projektets validerade bidrag.** Måttstocken i sig är inte ifrågasatt — SVB-backtestet visar korrekt högt corpus-avstånd. Det som förkastades (D-032) är ensemblens EGEN förmåga att internt ranka efter det (N(j)), inte AnomalyScore.
 
Semantiskt avstånd från baseline-korpusen C — den direkta operationaliseringen av D-001:
 
> AnomalyScore(s_j) = 1 − max_{d ∈ C} CosSim(e_j, e_d)
 
Beräknas i scorer.py som en **separat kolumn** från N(j) (D-010). Används som utvärderingsmått (ground truth proxy) i backtestet, inte som rankningssignal. Alternativ: Isolation Forest-score i embedding-rummet — metod specificeras per körning.
 
> **Backtest-not (D-026):** En Isolation Forest tränad direkt på corpus-chunk-embeddings rankade SVB-proxyn HÖGRE än N(j) gjorde (75 vs 81). Det är ett informativt utfall per D-013, inte ett bortförklarat nollresultat — och en del av grunden för att retirera N(j).
 
### Corpus-Novelty-Definitionen (D-001)
 
Den operationella definitionen av novelty som projektet är bundet till:
 
> Novelty(s_j | C) = (1 − max CosSim(e_j, e_d)) · Coherence(s_j)
 
Implementeras via AnomalyScore (ovan) kombinerat med Coherence-proxy-batteriet (Modul 7). Är distinkt från N(j) — se Novelty Score N(j) ovan och D-010.
 
### Coherence (proxy-batteri)
 
Inte ett enskilt mått utan ett batteri av mätbara proxies:
 
1. **NLI-entailment:** andel källpassager neutral/entail (DeBERTa-v3-large-mnli)
2. **Perplexity:** under en liten deterministisk referensmodell
3. **Intern självkonsistens:** parvisa CosSim mellan tre parafraser (τ = 0.3)
4. **Inter-rater reliability:** Cohen's kappa om mänskliga experter används (målvärde κ ≥ 0.6)
Coherence rapporteras alltid som separata kolumner — aldrig aggregerat till ett enda tal.
 
### Impact (domain adapter)
 
Domänspecifikt allvarlighetsindex. Definieras som ett utbytbart modul:
 
> Input: (scenario_text: str, domain_context: dict)
> Output: severity_score ∈ [0, 1]
 
Impact är den ENDA domänkopplade komponenten. Kärnberäkningarna (N(j), P(j), φ(j), AnomalyScore) är domänagnostiska.
 
> **Riktning framåt (D-032):** En lågtemperatur-LLM-domare som poängsätter severity/plausibilitet läggs ovanpå AnomalyScore-axeln → **2D risk-matris (novelty × konsekvens)**, BCM/ERM-konsekvent. Detta blir produktens faktiska leverans i stället för N(j)-rangordning. Separat spec; byggs inte i nuvarande PoC-scope.
 
### Per-steg-entropi H_k(τ) *(primärt token-mått i Modul 6 — reviderat D-016)*
 
Per-steg-entropi beräknad som ett genomsnitt över position k i genererade sekvenser, via den trunkerade topp-K-fördelningen från top_logprobs (topp-20 kandidater per position):
 
> H_k(τ) = −Σ_{t ∈ top-K} p̃(t|τ,k) · log p̃(t|τ,k)
 
där p̃ är renormaliserad sannolikhet inom topp-K-kandidaterna.
 
> ⚠️ **Vad detta mått ÄR och INTE ÄR:** Det är en trunkerad approximation av per-steg-entropi — bättre än poolat samplings-mått men fortfarande inte full Shannon-entropi av modellens kompletta distribution (den är otillgänglig via API:t). Benämn alltid som "trunkerad topp-K-approximation av per-steg-entropi" i formella texter — aldrig som "Shannon-entropi" utan kvalificering.
>
> Mäts i Modul 6 endast på GPT-4o (top_logprobs). **D(τ) (nedan) bär det primära argumentet för τ-valen** eftersom det är robust och fungerar på båda modellerna.
 
### Semantisk Diversitet D(τ)
 
> ✅ **STATUS (D-032): scenariomångfald är projektets ANDRA validerade bidrag.** Ensemblen producerar en genuint bred, diversifierad scenariomängd (D≈0,63–0,72 beroende på körning) — scenariorymdsexpansion, det ursprungliga produktlöftet, kvarstår intakt.
 
Medelvärde av parvisa cosine-avstånd mellan agent-outputs vid temperatur τ:
 
> D(τ) = mean_{i≠j} (1 − CosSim(e_i, e_j))
 
Primärt underlag för τ-låset i Modul 6. Mäts på båda basmodellerna.
 
> **Mätpunkter (D-019):** τ=0,7 är den starkaste cross-check-punkten i hela datasetet (D_gpt4o=0,305, D_claude=0,304). Claudes D(τ) toppar vid τ≈0,71 (parabel-vertex) och faller därefter — Claude har ingen distinkt Chaos-regim ovanför Innovators.
 
### Cosine-trösklar (alla fyra — LÅSTA mot embedding-geometrin, D-017)
 
> ⚠️ **UPPDATERAD (D-017): alla trösklar är nu LÅSTA.** Den gamla tabellen med provisoriska värden är överstruken; den nya gäller. Värdena härleddes ur den faktiska embedding-fördelningen (known-related mean=0,657 max=0,730; middle-ground mean=0,390; known-unrelated mean=0,041).
 
~~| Namn | Variabel | Provisoriskt värde | Används för |~~
~~|---|---|---|---|~~
~~| Dedup-tröskel | δ | 0.85 | Semantisk deduplicering i deduplicator.py |~~
~~| Absens-tröskel | θ_absens | 0.5 | Verifiering att target-event inte finns i C; corpus-novelty-definitionen |~~
~~| Matchnings-tröskel | θ_match | 0.75 | Backtesting: genererat scenario ≈ target-event |~~
 
| Namn | Variabel | LÅST värde (D-017) | Motivering | Används för |
|---|---|---|---|---|
| Dedup-tröskel | δ | **0,70** | Strax under related max (0,730) — fångar parafraser utan att slå ihop distinkta scenarier. Provisoriska 0,85 var empiriskt motbevisat (inget hade deduplicerats). | Semantisk deduplicering i deduplicator.py |
| Absens-tröskel | θ_absens | **0,30** | Konservativt under middle-ground mean (0,390) — minskar falska absens-claims | Relativ corpus-novelty (D-024) |
| Matchnings-tröskel | θ_match | **0,55** | Midpunkt related mean (0,657) / middle-ground mean (0,390) | Backtesting: genererat scenario ≈ target-event |
 
> θ_novelty är ett alias för θ_absens — samma storhet, **låst till 0,30** (D-012/D-017). Konsistenskravet håller: θ_match (0,55) > middle-ground mean (0,390) > θ_absens (0,30).
 
### Platt-τ-ablation
 
En kontrollkörning där alla agenter kör vid ett enda τ (innovators-τ efter kalibrering), samma antal anrop, ingen kohortstruktur. Isolerar vad temperaturspridningen tillför jämfört med att bara öka antalet agenter vid ett enda temperaturvärde. Implementeras i validation/baselines.py (D-013, D-003).
 
> **Backtest-not (D-026):** På SVB-proxy-rankingen gav platt-τ **tie** med full kohortstruktur (81 vs 81) — temperaturspridningens marginalvärde för just det måttet var noll. (Isolerar inte om kohortstrukturen tillför ANDRA scenarier; bara att den inte tillförde SVB-discovery.)
 
### Korpus-fria novelty-signaler (D-030 → D-035) *(nu med resultat)*
 
Två signaler som mäter novelty UTAN att referera korpusen C — full matematik i `novelty_concepts_v4.md` + `novelty_concepts_tillagg_D030.md`. "Korpus-fritt" betyder inte "referens-fritt": referensen flyttas från dina dokument till en modells beteende/träningsdistribution.
 
**H-I (resample-instabilitet)** ✅ **ROBUST, SVAGT-POSITIV (D-034/D-035):** `instability(j) = 1 − max_{k≠draw(j)} cosine(e_j, e_k)` över upprepade draws av samma prompt. Hög = modellen återskapar inte scenariot stabilt. Resultat (GPT-4o, fyra τ-punkter, R=35, N=700): strikt monoton trend, ρ(instability, AnomalyScore) poolat = +0,260 [+0,190, +0,328], signifikant från τ=0,5 och uppåt (τ=0,2 statistiskt gränsfall). ρ ökar med τ → mekanism bekräftad (instabilitet fångar tunt territorium, mer framträdande vid hög temperatur). CI nästan halverad jämfört med D-030 utan att estimatet flyttades → robust.
 
> ⚠️ **Olöst confounder (D-035):** korrelationen är mellan två *geometriska* egenskaper hos embeddings; det är inte uteslutet att både hög instabilitet och hög AnomalyScore drivs av att texten landar i en gles del av embeddingrummet av ytliga skäl (ordval, syntax) snarare än semantisk novelty. Kräver textstatistik-kontroll och/eller mänsklig bedömning för att stängas. H-I är därför "robust signal mellan två embedding-mått", inte ännu "bevisad semantisk novelty".
 
**H-S (självöverraskning/perplexitet)** ⚠️ **INKONKLUSIV (D-033):** `surprise(s) = −(1/T) Σ log P_LM(token | föregående)` från en fast lokal referens-LM (GPT-2-medium primär, TinyLlama-1.1B fallback; låst i config.py som `SURPRISE_LM_NAME`). Hög = ovanlig text för referensmodellen. Resultat: ankarkalibreringen skilde MUNDAN från NOVEL (PASS, efter att MUNDANE-ankarna längdjusterats för en token-längd-confound) men kunde INTE skilja NOVEL från NONSENS — minst två långsökta NOVEL-ankare fick högre perplexitet än fem av sex nonsensmeningar. **Instrumentet kan inte tillförlitligt skilja novelty från konfabulering**; H-S bidrar därför ingen evidens åt huvudfrågan, men ger ett förstklassigt delfynd om instrumentets gräns (bekräftar D-030 §1.2). Ingen modellbyte-jakt gjordes (TinyLlama-fallbacken var pre-registrerad endast för fallet att MUNDAN/NOVEL föll).
 
> **Konvergent validitet (D-033):** ρ(instability, surprise) ≈ +0,315. Stärker H-I:s trovärdighet endast svagt — kan INTE tolkas som dubbel bekräftelse eftersom H-S:s egen validitet är ifrågasatt.
 
### Lucka-i-täckning *(tredje novelty-definitionen — koncept, D-035)*
 
Den tredje av tre distinkta novelty-definitioner i projektet:
 
1. **Avstånd-från-innehåll** = AnomalyScore (hur långt ett scenario ligger från vad korpusen säger). Validerad.
2. **Ovanlighet-i-generering** = H-I/H-S (hur ovanligt för en modell att producera). H-I robust, H-S inkonklusiv.
3. **Lucka-i-täckning** = vad korpusen ALDRIG tar upp, ens indirekt — företagets blinda fläckar. Koncept.
Definition 3 byter fråga från "är detta nytt" till "pekar detta på en verklig, icke-trivial lucka i den befintliga dokumentationen". Kan INTE mätas med N(j), H-I, H-S eller AnomalyScore — alla förutsätter att scenariot genererades oberoende av korpusen, vilket en lucka-sökande (RAG-baserad) agent per definition inte är. Kräver ett **lucka-äkthetssteg** (är luckan verklig och inte konfabulerad/trivial?), troligen mänsklig eller domare-baserad. Full design i `rag_kohort_koncept.md`. Status: konceptuellt bidrag + framtida arbete, ej byggt.
 
-----
 
## Förbjudna termer i formella avsnitt
 
| Förbjuden term | Ersättning |
|---|---|
| Black Swan | low-frequency, high-impact scenario |
| Unknown unknown | corpus-novel scenario |
| Fat-tail event | tail-risk scenario (om impact-scoring finns) |
| Entropy control | temperature modulation |
| Thermodynamic cohorts | temperature cohorts |
| Edge of chaos | high-temperature regime |
| Stochastic serendipity | high-diversity sampling |
| Novelty (utan kvalificering) | corpus-novelty (med explicit hänvisning till C) |
| Shannon-entropi (om output-måttet) | trunkerad topp-K-approximation av per-steg-entropi (D-016) |
| N(j) operationaliserar AnomalyScore | N(j) är en ensemble-intern signal vars korrelation med AnomalyScore testas (D-010) |
| **N(j) rankar/upptäcker novelty** | **N(j) är en testad och retirerad rangordningshypotes; AnomalyScore är novelty-måttstocken (D-032)** |
| θ_novelty | θ_absens (D-012) |
| **binär frånvaro / "scenariot saknas i C"** | **relativt sällsynt i korpus-chunk-fördelningen (D-024)** |
| **H-I bevisar / mäter semantisk novelty** | **H-I är en robust signal mellan två embedding-mått; embedding-geometri-confoundern (D-035) är ännu inte utesluten** |
| **H-S visade att perplexitet (inte) spårar novelty** | **H-S är inkonklusiv — instrumentet kunde inte skilja novelty från konfabulering (D-033)** |
 
-----
 
*Embracing the Novelty of Noise · Glossar v5.0 · Utkast · Uppdaterad för D-033–D-035 (H-I robust positiv, H-S inkonklusiv, lucka-i-täckning tillagd)*