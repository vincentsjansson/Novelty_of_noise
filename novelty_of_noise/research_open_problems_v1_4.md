# Embracing the Novelty of Noise — Prioriterade forskningsproblem & öppna kritiker
 
**Domänagnostisk version — levande dokument för pågående resonemang · v1.4**
 
> **Notering om terminologi (D-004, D-007):** Detta är ett *referens- och granskningsdokument*, inte ett normativt påståendedokument. Förbjudna termer förekommer enbart som föremål för kritik eller som det språk projektet ska röra sig bort ifrån.
>
> **🆕 Ändrat i v1.4 (D-033–D-035):**
> - **NYTT centralt fynd (D-033/D-034/D-035):** den korpus-fria signalen H-I (resample-instabilitet) visar ett **robust, svagt-positivt, mekanistiskt förklarbart** samband med corpus-novelty (poolat ρ=+0,260, signifikant från τ=0,5, robusthetstestat över fyra τ-punkter). Detta är projektets FÖRSTA positiva novelty-resultat. H-S (perplexitet) är **inkonklusiv** pga instrumentbegränsning (konfabuleringskontrollen föll). Se ny post **H7**.
> - **H7 [HIGH] tillagd:** H-I:s olösta embedding-geometri-confounder — korrelationen är mellan två geometriska mått, inte ännu bevisad semantisk novelty.
> - **M5/L2/L4 uppdaterade** med H-I/H-S-utfallen.
> - **Tredje novelty-definitionen (lucka-i-täckning)** tillagd i de tre frågorna + ny C6.
>
> **Ändrat i v1.3 (D-017–D-032):** C2/C3 empiriskt utfall; N(j)-fyndet (retirerad); M3 stängd; H4/M4 trösklar låsta; C5/M8 tillagda.
>
> **Ändrat i v1.2:** C4 (top_logprobs, D-016), H4 (fyra trösklar + Basel III-gate, D-012), M3 (shrinkage-mekanismer, D-011), M5 (N(j)/AnomalyScore-separation, D-010).
 
## Syfte med denna fil
 
Detta är en stående lista över olösta problem, konceptuella svagheter och hot-mot-validitet för det domänagnostiska novelty-discovery-ramverket. Den är medvetet adversariell. När en punkt löses, märk den RESOLVED med en enrads-motivering snarare än att radera den, så att resonemangsspåret bevaras.
 
**Severity-legend:** [CRITICAL] projekt-invaliderande · [HIGH] underminerar bidraget · [MEDIUM] försvagar rigor · [LOW] polering.
 
-----
 
## TIER 1 — CRITICAL: GRUNDLÄGGANDE VALIDITET
 
### C1. [CRITICAL] Konstruktet "novelty" är odefinierat och blandar inkompatibla begrepp
 
Ramverket använder "novelty", "unknown unknowns", "Black Swan", "fat-tail", "semantic outlier" och "anomaly" som near-synonymer. Det är de inte — de kommer från olika litteraturer med olika formella åtaganden (statistisk outlier; epistemisk överraskning; Talebs Black Swan; novelty i kreativitetsforskning).
 
**PROBLEM:** en Black Swan är per Talebs definition INTE något du kan sampla från en distribution — att påstå att en LLM-ensemble "upptäcker Black Swans" är nära ett kategorifel.
 
**REQUIRED:** välj EN operationell definition per påstående, ange den formellt, disklamera de andra.
 
> **→ RESOLVED (D-001).** Operationell definition låst: corpus-novelty relativt baseline-korpus C, betingad på koherens. Black Swan-framing explicit förkastad. **Tillägg (D-024):** definitionen är *relativ sällsynthet*, inte binär frånvaro — absens höll inte empiriskt. **Tillägg (D-035):** projektet skiljer nu formellt tre novelty-definitioner — avstånd-från-innehåll (AnomalyScore), ovanlighet-i-generering (H-I/H-S), lucka-i-täckning (koncept). Se C6 och glossar.
 
### C2. [CRITICAL] Ingen baseline / kontrollbetingelse är specificerad
 
Utan en jämförelse finns inget vetenskapligt bidrag — bara en demo. Systemet måste slå trovärdiga alternativ på SAMMA uppgift (naiv singelmodell; Isolation Forest/LOF; stark frontier-baseline; ablationer).
 
**REQUIRED:** definiera minst ett kvantitativt mått som hela systemet måste överträffa varje baseline på, pre-registrerat före körning.
 
> **→ RESOLVED som mekanism (D-003, D-013); EMPIRISKT NEGATIVT (D-026).** Tre baselines specificerade och körda (naiv, Isolation Forest, platt-τ-ablation). Pre-registrerat mått (rank av matchande scenario). **Utfall: ensemblen slog 0/3 — IF vann (75 vs 81), naiv + platt-τ gav tie.** "RESOLVED" betyder här att kravet är *uppfyllt som test*, inte att systemet *vann*. Det negativa utfallet är legitimt och rapporterbart (D-013) och ledde till att N(j) retirerades (D-032). **En granskare ska inte läsa C2 som "systemet slår baselines" — det gör det inte på SVB.**
 
### C3. [CRITICAL] Ground-truth-problemet för novelty är olöst och möjligen cirkulärt
 
Hur VET du att ett genererat scenario är genuint novelt-och-valitt snarare än rimligt-låtande nonsens? Mänsklig validering skalar inte; LLM-domare delar blinda fläckar; "förutsade en verklig händelse" kräver temporal hold-out.
 
**REQUIRED:** ett defensibelt valideringsprotokoll. Starkaste tillgängliga option: TEMPORAL BACKTESTING.
 
> **→ PARTIAL (D-006); KÖRT (D-026–D-031); NONSENS-KONTROLL KÖRD (D-033).** Temporal backtesting vald som empirisk ryggrad; event låst till SVB (T = mars 2023). Experimentet är genomfört (negativt mot C2, metodologiskt giltigt). **NONSENS-kontrollen via D-030:s ankarkalibrering är nu KÖRD (D-033) och gav ett konkret svar:** perplexitets-instrumentet (H-S) kunde INTE skilja genuint novela ankare från grammatiskt korrekt nonsens. Det bekräftar empiriskt att C3:s farhåga är reell — "rimligt-låtande nonsens" och "genuint novelt" har samma signatur för minst ett av de testade instrumenten. Recall-frågan kvarstår delvis (M6).
 
### C4. [CRITICAL] "Temperatur = entropi" är tekniskt fel som det är formulerat
 
Sampling-temperatur skalar logits före softmax; den är INTE Shannon-entropi. Den termodynamiska framingen är marknadsföring, inte matematik.
 
**REQUIRED:** (a) formalisera sambandet empiriskt per modell, eller (b) demotera termodynamiskt språk till explicit metafor.
 
> **→ RESOLVED (D-002, D-007, D-016).** Token-måttet uppgraderat till per-steg-entropi via top_logprobs (trunkerad topp-K-approximation, benämnt ärligt). D(τ) bär det primära τ-argumentet. Termodynamiskt språk demoterat. **τ-värdena är nu låsta empiriskt (D-019)** — och visade en äkta modell-asymmetri (Claude maxtemp 1,0; D toppar vid τ≈0,71). **Förstärkt av D-034/D-035:** H-I:s ρ ökar monotont med τ — ett konkret, mätt exempel på att τ har en reell, ordnad effekt på output-egenskaper, helt utan termodynamiskt språk.
 
### C5. [CRITICAL] Korpus-integriteten är inte slutförd
 
> **Post (D-023/D-024).** Tre korpusfiler (ISO 22301, ISO 31000, COSO ERM) kördes på provisoriska/icke-legitima kopior. CosSim-värdena är preliminära tills de byts mot legitim fulltext och ommäts. Dessutom: aktiv C:s storlek är oklar (D-024 anger 9 i text, 10 i tabell), och korpusbytet är "förbokat" till D-020 som redan är upptaget av ett annat beslut. **REQUIRED:** byt filerna, ommät, avgör dokumentantalet, ge bytet ett ledigt D-nummer. Slutresultat får inte rapporteras innan detta är stängt. **STATUS: fortfarande öppet** (medvetet skjutet av projektägaren tills återkomst till Lund).
 
### C6. [CRITICAL — NY] Tredje novelty-definitionen (lucka-i-täckning) är inte verifierbar med befintliga mått
 
> **NY post (D-035).** Projektet identifierar nu en tredje novelty-definition — lucka-i-täckning (vad korpusen aldrig tar upp, ens indirekt). Den är konceptuellt den mest relevanta för verklig BCM-användning men **kan inte mätas med N(j), H-I, H-S eller AnomalyScore** — alla dessa förutsätter att scenariot genererades OBEROENDE av korpusen. En lucka-sökande (RAG-baserad) agent läser korpusen och är därför per konstruktion inte oberoende av den. **PROBLEM:** en LLM som påstår en lucka kan konfabulera en lucka som låter rimlig men antingen täcks någonstans i korpusen (som agenten inte såg) eller är trivial (alla vet redan). Detta är samma konfabulerings-problem som H-S avslöjade, flyttat till en ny plats. **REQUIRED om byggt:** ett lucka-äkthetssteg (Nivå 1 bred korpussökning + Nivå 2 trivialitetsdomare + Nivå 3 mänsklig bedömning, pre-registrerat). **STATUS: koncept, ej byggt.** Full design i `rag_kohort_koncept.md`.
 
-----
 
## TIER 2 — HIGH: VETENSKAPLIGT BIDRAG & METOD
 
### H1. [HIGH] Coherence-faktorn är det svåraste delproblemet och är för närvarande hand-wavad
 
N = AnomalyScore × Coherence × Impact behandlar Coherence som en löst input. Att bedöma logisk/kausal validitet är i princip hela det svåra problemet med automatiserat resonemang.
 
**REQUIRED:** dekomponera Coherence till mätbara proxies, rapportera var och en separat. Var explicit med att Coherence är en öppen forskningsfront.
 
> **→ PARTIAL (W3-B, Modul 7).** Coherence dekomponerad till proxy-batteri (NLI, perplexity, självkonsistens, inter-rater kappa), rapporterat separat. Kvarstår erkänt öppen. **Skärpt av D-033:** en av de föreslagna Coherence-proxierna är perplexity — men H-S visade att perplexitet inte tillförlitligt skiljer koherent-men-novelt från osammanhängande. Perplexity-proxyn i Coherence-batteriet ärver därför H-S:s begränsning och får inte vägas tungt.
 
### H2. [HIGH] Den multiplikativa formen N = A × C × I är påstådd, inte motiverad
 
**REQUIRED:** motivera funktionsformen, eller behandla aggregeringsfunktionen SJÄLV som ett studieobjekt.
 
> *[OPEN — skjuts till fullskalig fas, Tillägg 3. PoC använder den smalare N(j), inte A × C × I.* **Riktning (D-032): börja med AnomalyScore × Impact (2D-matris) i stället för en enda multiplikativ skalär.**]
 
### H3. [HIGH] Reproducerbarhet under stokastisk generering är oadresserad
 
Två körningar ger olika scenario-set. Vad är stabilt över seeds?
 
**REQUIRED:** en stabilitetsanalys — K körningar, rangkorrelation/set-overlap, rapportera varians.
 
> *[PARTIAL — relaterad data nu tillgänglig.]* **Not (D-031):** `best_match CosSim` och `relative_corpus_novelty` varierar mellan körningar — korrekt modellering, inte instabilitet i fel mening. **Not (D-035):** H-I:s resample-design ÄR i praktiken en riktad stabilitetsanalys — den mäter explicit hur stabilt enskilda scenarier återskapas över R=35 upprepningar per cell. Den fulla H3-analysen (top-20-overlap över K oberoende seeds av HELA pipelinen) återstår dock. **Varning (D-029):** vid små N är top-20-overlapp nära sitt matematiska golv (chans-baslinje ≈14,8/20 vid N=27) — rapportera alltid med baslinje.
 
### H4. [HIGH] Valet av embedding-modell bestämmer tyst alla resultat
 
Olika embedding-modeller inducerar olika geometrier; cosinuslikhet i högdim. LLM-rum är dåligt kalibrerad (anisotropi, hubness).
 
**REQUIRED:** testa robusthet över ≥2 embedding-modeller; adressera hubness/anisotropi.
 
> **→ PARTIAL (D-008, D-012); TRÖSKLAR LÅSTA (D-017).** Embedding-karakterisering utförd; **alla fyra cosine-trösklar låsta mot observerad geometri** (δ=0,70, θ_absens=θ_novelty=0,30, θ_match=0,55). Basel III-absens verifierad som separat gate (CosSim=0,591 → exkluderad, D-018). Flermodells-robusthet skjuts till Del 2 (Tillägg 5). **Skärpt relevans (D-035): se H7** — H-I:s positiva resultat kan vara en artefakt av MiniLM:s specifika geometri; flermodells-robusthet är inte längre bara en generell brasklapp utan ett konkret nästa test för det enda positiva fyndet.
 
### H5. [HIGH] Träningsdata-kontaminering bryter "unknown unknown"-påståendet
 
En LLM kan inte generera en äkta unknown unknown om konceptet finns i träningskorpusen.
 
**REQUIRED:** omformulera påståendet precist — "novel relative to a specified baseline corpus".
 
> **→ RESOLVED (D-001).** Påståendet omformulerat till corpus-novelty. COVID/SVB-confound explicit erkänd. **Bekräftad empiriskt (D-024):** SVB-mekanismens makrokontext finns i WEF/Allianz-rapporterna (CosSim 0,515/0,639) — H5-noteringen skrivs öppet i rapporten, inte döljs. **Djupare variant (D-030/D-035):** H-I/H-S flyttar referensen från korpusen till en modells träningsdistribution. Men modellen OCH korpusen delar mänsklig text-härkomst → även en korpus-fri signal är delvis kontaminerad av samma härkomst. Detta är H5 i sin mest generella form och bärs som öppen brasklapp i H7.
 
### H6. [HIGH] Korrelerade fel / monokultur-problem över ensemblen
 
"Multi-agent" är mestadels EN basmodell vid olika temperaturer — delade vikter, bias, blinda fläckar.
 
**REQUIRED:** kvantifiera effektiv diversitet; överväg genuint heterogena basmodeller.
 
> **→ PARTIAL (D-005, W1-B).** Två modeller från olika organisationer (Claude + GPT-4o). **Effektiv diversitet kvantifierad och VALIDERAD (D-032):** D≈0,63–0,72, inter-modell 0,69–0,76 — mångfalden är genuin, ett av två kärnbidrag. Tre-modells-ensemble skjuts till Del 2. **Not (D-019):** Chaos-kohorten är i praktiken en GPT-4o-konstruktion (Claude maxtemp 1,0). **Not (D-035):** H-I är hittills testad ENBART på GPT-4o. Om signalen är en GPT-4o-specifik egenskap snarare än en generell egenskap hos hur LLM:er genererar i tunt territorium, är H6:s monokultur-oro direkt relevant — cross-model-replikation av H-I är ett namngivet, ej genomfört nästa steg.
 
### H7. [HIGH — NY] H-I:s positiva resultat kan vara en embedding-geometri-artefakt, inte semantisk novelty
 
> **NY post (D-035).** H-I är projektets enda positiva novelty-resultat (poolat ρ=+0,260 mot AnomalyScore, robust över fyra τ-punkter). MEN korrelationen är mellan TVÅ GEOMETRISKA egenskaper hos samma embedding-rum: instabilitet (få nära grannar bland resamples) och AnomalyScore (långt från korpus-chunks). **PROBLEM:** embedding-rummet är ojämnt befolkat. Ett scenario som landar i en gles del av rummet av RENT YTLIGA skäl (ordval, syntax, meningslängd) får sannolikt BÅDE få nära resample-grannar (hög instabilitet) OCH långt avstånd till den lilla korpusen (hög AnomalyScore) — utan att ha något med begreppsmässig novelty att göra. Korrelationen kan alltså vara driven av textuell/geometrisk glesa, inte semantisk nyhet.
>
> **REQUIRED (två oberoende vägar, ingendera gjord):**
> 1. **Textstatistik-kontroll (billig, ingen API-kostnad):** mät om instabilitet korrelerar med ytlig textstatistik (ordlängd, meningskomplexitet, andel sällsynta ord via word-frequency). Om instabilitet mest spårar "ovanligt FORMULERAT" snarare än "ovanligt TÄNKT" → signalen är till stor del en artefakt.
> 2. **Mänsklig/domare-bedömning (dyrare):** blind bedömning av begreppsmässig nyhet på de 20 mest och 20 minst instabila scenarierna. Om hög instabilitet matchar mänskligt bedömd nyhet → confoundern är utesluten.
>
> **STATUS: öppet.** Tills detta är stängt får H-I beskrivas som "robust samband mellan två embedding-mått", INTE som "bevisad korpus-fri semantisk novelty-detektion". Detta är den enskilt viktigaste öppna frågan för projektets enda positiva resultat.
 
-----
 
## TIER 3 — MEDIUM: RIGOR, GENERALISERBARHET, MÄTNING
 
### M1. [MEDIUM] Domänagnosticism är påstådd men bara risk är instansierad
 
> *[OPEN — PoC medvetet begränsad till BCM/risk. Rekommendation: smalna påståendet till "domänportabel, demonstrerad i risk".]*
 
### M2. [MEDIUM] Impact-scoring är domänspecifik och inte operationaliserad
 
> **→ PARTIAL (glossar).** Impact definierad som domänadapter med kontrakt (scenario, domain_context) → [0,1]. **Prioriterad nästa axel (D-032): impact-domare → 2D risk-matris.** Implementation skjuts till Del 2.
 
### M3. [MEDIUM] Hyperparametrar är fria och okalibrerade
 
Novelty-poängens beteende domineras av val med "inget universellt rätt värde".
 
**REQUIRED:** känslighetsanalys; rapportera hur rankningar rör sig; undvik att tuna på testsetet; pre-registrera.
 
> ~~**→ PARTIAL (D-011). Värden öppna.**~~ → **RESOLVED (D-021).** M3 sensitivity analysis körd mot 500 parameteruppsättningar × 8 testfall × 7 designkrav. **Värden låsta: α=5,0, β=0,5, ε=0,05, k=3, m=2.** 455/500 klarade alla krav → stability-by-design (systemet är inte precisionskänsligt i detta rum). Pre-registrering hölls — inga retroaktiva tweaks (förstärkt av D-032: parametrarna fick INTE justeras för att jaga bättre ρ; och av D-033: H-S:s LM fick INTE bytas för att jaga bättre ankarseparation).
 
### M4. [MEDIUM] Semantisk dedup-tröskel delta kan både blåsa upp och förstöra signal
 
För hög: dubbelräkning. För låg: distinkta sällsynta scenarier slås samman och försvinner.
 
**REQUIRED:** mät dedups effekt på rankningen; visa robusthet i ett band.
 
> *[~~OPEN — δ = 0.85 startvärde~~ → **δ LÅST till 0,70 (D-017)**, kalibrerat mot embedding-geometrin (related max 0,730).]* **Not (D-029):** i förorenad data kan delade boilerplate-fraser ha inflaterat cross-agent similarity och dragit fler kluster över δ — indirekt stöd för att φ belönade formatering, inte semantik. Effekt-på-rankning-mätning i ett δ-band återstår formellt.
 
### M5. [MEDIUM] Frekvensbaserad plausibilitet antar generationsfrekvens ≈ epistemisk plausibilitet
 
Generationsfrekvens speglar träningsdata-frekvens och prompt-ankring, inte verklig plausibilitet.
 
**REQUIRED:** separera "generationsfrekvens" från "plausibilitet"; validera om frekvens korrelerar med en extern signal.
 
> **→ ACKNOWLEDGED + DJUPARE VARIANT BESVARAD (D-010, D-031, D-032).** P(j) mäter generationsfrekvens, inte plausibilitet — skrivs ut explicit. D-010 separerade N(j) från corpus-novelty-definitionen. **Den djupaste varianten är nu empiriskt besvarad:** N(j) (en frekvens/skevhet-baserad signal) korrelerar INTE tillförlitligt med AnomalyScore — ρ≈0,18 över tre mätningar → N(j) retirerad (D-032). Det är exakt M5:s farhåga, bekräftad: frekvens mäter inte novelty. **Kontrast (D-035):** H-I, som INTE är frekvensbaserad utan mäter kontinuerlig återkomst-instabilitet, gör det N(j):s frekvensterm inte kunde — ett svagt men robust samband med AnomalyScore. Det skärper M5:s lärdom: det var den binära/frekvensbaserade karaktären hos N(j) som var problemet, inte idén om en ensemble-intern signal i sig.
 
### M6. [MEDIUM] Inget mått på recall — du ser bara vad systemet genererar
 
**REQUIRED:** använd backtestets kända-utfall-set för att estimera recall.
 
> *[OPEN — PoC mäter ett event (SVB) = en datapunkt för recall, inte en kurva. Recall över flera events skjuts till Del 2 (Tillägg 7).]* **Skärpt av D-026:** systemet genererade inget scenario som matchade SVB-targetet (0,387 < 0,55) — en konkret recall-miss på det enda testade eventet.
 
### M7. [MEDIUM] Kostnad, skala och det kontinuerliga-gräns-påståendet behöver grundas
 
> *[OPEN — relevant för entropy-kalibreringen och budgetmålet 500 kr.]* **Not (D-020):** kalibrerings-sweeparna drabbades av API-kreditbrist och en hård τ≤1,0-gräns på Anthropic. **Not (D-035):** H-I-robusthetsutökningen kostade ~140 API-anrop för 700 scenarier — en konkret datapunkt på att resample-baserade analyser är billiga relativt sitt bevisvärde.
 
### M8. [MEDIUM] Truncation-confounder ofullständigt förklarad
 
> **Post (D-028c).** Alla 29 Claude-agenter träffade max_tokens=2048 i den första körningen → c_aud systematiskt deflaterad → N(j) biasad uppåt. Åtgärdat med ren omkörning (max_tokens=8192, D-031). MEN: ord/scenario-mekanismen förklarar trunkeringens *riktning* (auditors högst) men inte hela *gapet* (87,5 % auditors vs 50 % chaos). En andra faktor är oidentifierad. Inte projekt-invaliderande (resultaten omkörda rent), men mekanismen ska inte skrivas som fullständigt förklarad.
 
-----
 
## TIER 4 — LOW: FRAMING, POSITIONERING, DEFENSIVE DEPTH
 
### L1. [LOW] Related-work-positionering saknas
 
> *[OPEN — situera mot novelty-search (Lehman & Stanley), QD, conformal prediction, red-teaming, OOD-detektion. Skjuts till thesis-skrivande.]* **Tillägg (D-035):** H-I:s resample-instabilitet ligger nära litteraturen om hallucination-detektion via self-consistency/sampling-varians — relevant related work för det positiva fyndet.
 
### L2. [LOW] "Hallucination = serendipity" är ett retoriskt drag som behöver evidens
 
> **→ PARTIAL.** PoC-fråga 1 ("genererar hög-temp genuint annorlunda innehåll?") besvarad JA med data (D≈0,63–0,72). **Men (D-032):** att outputen är *annorlunda* betyder inte att den interna signalen kan *ranka* den användbart — N(j) föll. **Skärpt (D-033/D-035):** H-S-resultatet ger detta retoriska drag dess mest precisa empiriska innehåll hittills — novelty och konfabulering har bevisligen samma signatur för ett perplexitets-instrument (det kunde inte skilja NOVEL från NONSENS). "Hallucination ≈ serendipity" är alltså inte bara en metafor utan ett mätt fenomen — men det skär åt BÅDA håll: det betyder att en novelty-signal också är en bullshit-signal, vilket är en begränsning lika mycket som en poäng.
 
### L3. [LOW] Evaluerings-subjektivitet / human-in-the-loop-bias
 
> **→ ADDRESSED (W3-B, glossar).** Inter-rater kappa (κ ≥ 0.6) ingår som proxy 4. **Not (D-035):** H7:s föreslagna mänskliga bedömning av instabilitets-scenarier skulle ärva samma subjektivitetsfråga — blind bedömning och inter-rater-kontroll krävs där också.
 
### L4. [LOW] Etisk / dual-use- och failure-mode-framing
 
> *[OPEN — bör adresseras i PoC-rapportens diskussionsavsnitt.* **Skärpt relevans (D-030/D-033):** signaturen för novelty och signaturen för konfabulering är identiska — nu inte bara som hypotes utan som mätt resultat (H-S kunde inte skilja NOVEL från NONSENS). Ett system som flaggar "ovanligt" kan lika gärna flagga övertygande nonsens. Detta är både en etisk poäng (en blind-fläck-produkt kan generera självsäkra men falska luckor, jfr C6) och en metodologisk.]
 
### L5. [LOW] Terminologidisciplin över dokument
 
> **→ RESOLVED (D-004, D-007, glossar).** Glossar (v5.0) låst som enda auktoritativa terminologikälla. **Not:** synken D-033→D-035 (denna omgång) drog plandokumenten i kapp med loggen igen — novelty_concepts → v4, glossar → v5, denna fil → v1.4 — efter att H-I/H-S-resultaten hade gjort den tidigare "EJ kört"-statusen inaktuell.
 
-----
 
## DE TRE (NU FYRA) FRÅGORNA SOM MÅSTE HA SVAR FÖRE NÅGON SERIÖS PITCH
 
1. Jämfört med VAD, och mätt HUR, är detta bättre? (C2) → 3 baselines + experimentprotokoll. **Ärligt: 0/3 på SVB; påståendet vilar på mångfald + AnomalyScore, inte N(j).**
2. Hur vet du att ett "novelt" output är verkligt och inte rimligt nonsens? (C3, H1) → backtesting + proxy-batteri + NONSENS-kontroll. **Ärligt svar efter D-033: för ett perplexitets-instrument KAN du inte skilja dem — det är ett mätt resultat, inte en öppen fråga. För H-I är frågan ännu öppen (H7).**
3. Vad betyder "novelty" här, precist, och vad påstår det INTE? (C1, H5) → D-001 + glossar v5.0 + D-024 (relativ, inte binär) + **D-035 (tre distinkta definitioner).**
4. **(NY, D-035)** Vilken av de tre novelty-definitionerna säljer du, och kan du mäta den? → avstånd-från-innehåll (AnomalyScore, validerad, säljbar nu); ovanlighet-i-generering (H-I robust men confoundad, H-S inkonklusiv); lucka-i-täckning (mest säljbar för BCM, men ej byggd och svårast att verifiera). **Var explicit om vilken du pitchar — blanda dem inte.**
Att stänga dem är skillnaden mellan en karriär-lansering och ett klyftigt samtal. **Det starkaste i tesen efter D-035 är inte att systemet vann — det är (a) det ärliga negativa fyndet (frekvens spårar inte novelty; novelty kräver en namngiven referens), (b) det ärliga positiva fyndet (en kontinuerlig korpus-fri signal, H-I, spårar faktiskt corpus-novelty robust, om än modest och med en olöst confounder), och (c) det disciplinerade inkonklusiva fyndet (perplexitet kan inte skilja novelty från konfabulering) — alla tre korrekt pre-registrerade och rapporterade.**
 
-----
 
*Embracing the Novelty of Noise · Prioriterade forskningsproblem & öppna kritiker · v1.4 · Uppdaterad för D-033–D-035 (H-I robust + H7-confounder, H-S inkonklusiv, C6 lucka-i-täckning, tre-definitioner-ramverket)*
