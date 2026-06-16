# Embracing the Novelty of Noise — Besluts-logg
 
Levande dokument. Uppdateras direkt när beslut fattas — aldrig retroaktivt.
Varje ändring bevarar tidigare beslut — aldrig tysta överskrivningar.
 
## Schema per beslut
 
- **ID**: D-XXX (sekventiellt, aldrig återanvänt)
- **Datum**: YYYY-MM-DD
- **Kategori**: Arkitektur / Metod / Terminologi / Kalibrering / Korpus / Infrastruktur
- **Fråga**: Vad behövde beslutas?
- **Valt alternativ**: Vad valdes?
- **Förkastade alternativ**: Vad övervägdes men valdes bort?
- **Motivering**: Varför detta alternativ?
- **Påverkar moduler**: Vilka filer/moduler berörs?
- **Beslutat av**: Projektägare + AI-kollaboratör / Claude Code
-----
 
## D-001 — Operationell definition av novelty
 
- **Datum**: 2026-06-15
- **Kategori**: Metod
- **Fråga**: Hur definieras 'novelty' operationellt i projektet?
- **Valt alternativ**: Corpus-novelty: Novelty(s_j | C) = (1 − max CosSim(e_j, e_d)) · Coherence(s_j), där C är baseline-korpusen.
- **Förkastade alternativ**: Black Swan-framing (Taleb), 'unknown unknown', 'fat-tail event'
- **Motivering**: Mest defensibel definition. Kan formaliseras, mätas och falsifieras. Övriga begrepp är oförenliga med sampling-baserad metod och fångas omedelbart av expert-reviewer.
- **Påverkar moduler**: scorer.py, backtester.py, README.md, alla formella texter
- **Beslutat av**: Projektägare + AI-kollaboratör
-----
 
## D-002 — Empirisk entropy-kalibrering av τ-värden före config-lås (GPT-4o)
 
- **Datum**: 2026-06-15
- **Kategori**: Kalibrering
- **Fråga**: config.py specificerar τ = 0.2 / 0.7 / 1.3. Dessa ska motiveras empiriskt, inte intuitivt. Ska kalibreringen (Modul 6 / entropy_curve) köras innan pipelinen byggs, och i så fall hur — givet att Shannon-entropi H(τ) kräver token-logprobs som bara GPT-4o exponerar?
- **Valt alternativ**: Entropy-kalibrering körs FÖRE config.py låses, som första kodaktivitet (Modul 6 flyttas från Fas 3 till Fas 0/1). Omfattning:
  - **Token-mått — full kurva, endast GPT-4o.** För τ ∈ {0.1, 0.3, 0.5, 0.7, 0.9, 1.1, 1.3, 1.5, 1.7, 2.0}, N=50 samplingar per τ. Beräknas som per-steg-entropi via top_logprobs (topp-20 kandidater per position) — se D-016 för reviderad namngivning.
  - **D(τ) — full kurva, BÅDA modellerna.** Semantisk diversitet D(τ) = mean pairwise cosine distance mäts på outputs för både GPT-4o och Claude Sonnet, eftersom D inte kräver logprobs.
  - τ-värdena för Auditors/Innovators/Chaos Pilots låses i config.py FÖRST efter att kurvorna är producerade, motiverade av var kurvorna visar låg/medel/hög-regimer samt var marginalavkastningen planar ut.
- **Förkastade alternativ**: (a) Provisoriska värden som låses senare. (b) Full Shannon-entropi på båda modellerna — tekniskt omöjligt. (c) Minimal sondering.
- **Motivering**: W2-A är en CRITICAL-svaghet. Att köra kalibreringen först gör τ-valen till ett empiriskt resultat istället för ett antagande.
- **KÄND BEGRÄNSNING**: De låsta τ-värdena motiveras primärt av GPT-4o:s kurva. D(τ)-kurvan för Claude används som korskontroll. Per-modell-kalibrering skjuts till fullskalig fas.
- **Påverkar moduler**: analysis/entropy_curve.py, config.py, agents/runner.py, Byggplan, PoC-rapport
- **Beslutat av**: Projektägare + AI-kollaboratör
- **REVIDERAD AV D-007, D-016**: Token-måttets namngivning och implementation korrigerad. Se D-007 och D-016.
-----
 
## D-003 — Baseline-implementationer som explicit byggsteg
 
- **Datum**: 2026-06-15
- **Kategori**: Metod
- **Fråga**: C2 kräver att systemet slår minst en baseline. Hur och var byggs baselines?
- **Valt alternativ**: Baselines byggs som validation/baselines.py med: (1) naiv singelmodell — Claude Sonnet τ=1.3, inga kohorter, rankad efter generationsfrekvens; (2) Isolation Forest över embeddings av korpusdokumenten; (3) platt-τ-ablation — alla agenter vid innovators-τ, ingen kohortstruktur (tillagt D-013). Filen byggs i Fas 5, FÖRE Modul 8.
- **Förkastade alternativ**: Bygga baselines inuti backtester.py; skjuta baselines till fullskalig fas.
- **Motivering**: C2 är CRITICAL. Baselines är grunden för att kunna påstå att systemet är bättre än något.
- **Påverkar moduler**: validation/baselines.py (NY), validation/backtester.py, Byggplan Fas 5
- **Beslutat av**: Projektägare + AI-kollaboratör
- **REVIDERAD AV D-013**: Platt-τ-ablation tillagd som tredje baseline.
-----
 
## D-004 — Status för Project_briefing.pdf relativt terminologidisciplinen
 
- **Datum**: 2026-06-15
- **Kategori**: Terminologi
- **Fråga**: Project_briefing.pdf använder gammalt expansivt språk i konflikt med glossaret.
- **Valt alternativ**: Project_briefing.pdf märks HISTORISKT VISIONSDOKUMENT — ICKE-NORMATIVT. Glossar och beslutslog är de enda normativa källorna. Briefen behålls i PDF-format som frusen artefakt.
- **Förkastade alternativ**: Skriva om briefen; radera briefen.
- **Motivering**: Motstridiga signaler till Claude Code är en konkret risk. Billigaste åtgärd som tar bort motsägelsen.
- **Påverkar moduler**: Project_briefing.pdf, project_instructions_2.md
- **Beslutat av**: Projektägare + AI-kollaboratör
-----
 
## D-005 — Modellval för PoC-ensemble
 
- **Datum**: 2026-06-15
- **Kategori**: Arkitektur
- **Fråga**: Vilka basmodeller ingår i PoC-ensemblen? (W1-A)
- **Valt alternativ**: Claude Sonnet (Anthropic) + GPT-4o (OpenAI) — två modeller från olika organisationer.
- **Förkastade alternativ**: Tre modeller (+ Gemini/Mistral) — för PoC; enbart Claude Sonnet — monokultur; enbart open-source — ökad friktion.
- **Motivering**: Välunderhållna SDK:er, inom kostnadsmålet, tillräcklig fel-dekorrelering för PoC. GPT-4o exponerar top_logprobs.
- **Påverkar moduler**: config.py, agents/runner.py, experiment_protokoll
- **Beslutat av**: Projektägare + AI-kollaboratör
-----
 
## D-006 — Event-lås för backtesting: SVB framför COVID
 
- **Datum**: 2026-06-16
- **Kategori**: Korpus
- **Fråga**: Vilket ENA event låses för PoC-backtestet?
- **Valt alternativ**: Silicon Valley Bank-kollapsen (SVB), cutoff T = mars 2023. Baseline-korpus C utgörs av riskdokument publicerade FÖRE T (under eller före 2022).
- **Förkastade alternativ**: COVID-19 — pandemidriven systemrisk var inte frånvarande i WEF-rapporter före 2019; absens-kravet skulle troligen misslyckas.
- **Motivering**: SVB:s mekanism är specifik och underrepresenterad i generisk BCM-litteratur från 2022. Absens mot korpusen mer sannolik att verifieras empiriskt.
- **Påverkar moduler**: validation/backtester.py, experiment_protokoll, Byggplan, data/corpus/
- **Beslutat av**: Projektägare + AI-kollaboratör
-----
 
## D-007 — Korrigerad namngivning av temperaturberoende output-mått
 
- **Datum**: 2026-06-16
- **Kategori**: Terminologi / Kalibrering
- **Fråga**: D-002 kallade måttet i Modul 6 för "Shannon-entropi H(τ)". Det som faktiskt beräknas är inte Shannon-entropin av modellens fulla per-steg-distribution.
- **Valt alternativ**: Måttet döps om till "sampled-token-diversitet". D(τ) bär det primära argumentet för τ-valen. Full Shannon-entropi erkänns som otillgänglig. Top-k-approximation noteras som framtida förbättring.
- **Förkastade alternativ**: Behålla "Shannon-entropi" utan kvalificering; lova full Shannon-entropi som framtida leverans; droppa token-måttet helt.
- **Motivering**: W2-svagheten handlar om att inte låta metafor maskera sig som mekanism.
- **Påverkar moduler**: analysis/entropy_curve.py, config.py, glossar, claude_code_prompt, PoC-rapport
- **Beslutat av**: Projektägare + AI-kollaboratör
- **REVIDERAD AV D-016**: Token-måttet uppgraderat till per-steg-entropi via top_logprobs. "Sampled-token-diversitet" (poolat mått) stryks som primärt mått; top-k-approximation är nu PoC-leverans, inte framtida.
-----
 
## D-008 — Embedding-karakterisering som gate före all annan kodning
 
- **Datum**: 2026-06-16
- **Kategori**: Kalibrering / Metod
- **Fråga**: H4: embedding-modellvalet bestämmer tyst all geometri. Trösklarna 0.5 och 0.75 är valda, inte härledda. När karakteriseras embedding-modellen?
- **Valt alternativ**: Embedding-karakterisering körs som allra första empiriska aktivitet. Kräver bara embeddern, kostar 0 kr. Trösklarna 0.5 och 0.75 nedgraderas till PROVISORISKA och kalibreras mot observerad fördelning.
- **Förkastade alternult**: Behandla H4 enbart som rapporteringsfråga; skjuta allt embedding-arbete till fullskalig fas; försvara 0.5/0.75 som fasta värden.
- **Motivering**: Embedding-modellen är mätstickan. Om mätstickan är skev är varje mätning nedströms skev.
- **Påverkar moduler**: processing/embedder.py, embedding_characterization.py, experiment_protokoll, claude_code_prompt
- **Beslutat av**: Projektägare + AI-kollaboratör
- **REVIDERAD AV D-012**: Karakteriseringen utökas till samtliga fyra cosine-trösklar (δ, θ_absens, θ_match, θ_novelty). Basel III-absens verifieras FÖRE korpuslås.
-----
 
## D-009 — git-initiering och första commit i Step 0 (IP-tidsstämpel)
 
- **Datum**: 2026-06-16
- **Kategori**: Infrastruktur
- **Fråga**: Step 0 skapar bara .gitignore — ingen git init och ingen första commit. Hur säkras tidsstämpeln?
- **Valt alternativ**: Step 0 utökas med git init, första commit "Initial scaffold", rekommendation att koppla till privat GitHub-repo.
- **Förkastade alternativ**: Skjuta git till efter koden är skriven; publikt repo direkt.
- **Motivering**: Första commit-timestamp är hela IP-argumentet. .gitignore skyddar API-nycklarna.
- **Påverkar moduler**: claude_code_prompt (Step 0), README.md
- **Beslutat av**: Projektägare + AI-kollaboratör
-----
 
## D-010 — Separera novelty-definitionen (D-001) från rankningssignalen N(j)
 
- **Datum**: 2026-06-16
- **Kategori**: Metod
- **Fråga**: D-001 låste novelty som corpus-novelty: `Novelty(s_j | C) = (1 − max CosSim(e_j, e_d)) · Coherence(s_j)`. Men pipelinen rankar efter `N(j) = (1 − P(j)) · σ(α·φ(j) − β)`, som varken rör korpusen C eller Coherence. Glossar och novelty_concepts påstår att N(j) är "en operationalisering av AnomalyScore" — men AnomalyScore = 1 − max CosSim(C). Likställandet antar att generationsfrekvens ≈ korpusavstånd, vilket är exakt konflationen M5 varnar för. Vad ska scorer.py beräkna och vad får N(j) påstås mäta?
- **Valt alternativ**: **Option A — Separera roller.** D-001 (corpus-novelty) är utvärderingsmålet och ground truth. N(j) är en ensemble-intern novelty-signal (sällsynthet × temperaturskevhet) vars förmåga att rangordna corpus-novela scenarier högt är en empirisk hypotes som backtestet prövar — inte en definition. scorer.py beräknar både N(j) (rankning) och AnomalyScore = 1 − max CosSim(e_j, C) (utvärdering) som separata kolumner. Påståendet "N(j) är en operationalisering av AnomalyScore" tas bort ur glossar och novelty_concepts och ersätts med att korrelationen mellan N(j) och AnomalyScore är okänd och mäts.
- **Förkastade alternativ**: Option B (fäll in AnomalyScore i rankningen som N'(j) = AnomalyScore · σ(...)) — kollapsar mot Isolation Forest-baselinen och förlorar systemets distinkta bidrag (två rankningar). Status quo (låt N(j) tyst representera D-001-definitionen) — är M5-konflationen; en granskare ser den direkt.
- **Motivering**: Option A bevarar systemets unika bidrag (frekvens-och-skevhet-signalen) och förvandlar det svagaste konceptuella glappet till ett testbart påstående: "rangordnar en billig ensemble-intern signal corpus-novela scenarier lika bra eller bättre än ren korpusavståndsmätning?" Det är ett forskningspåstående, inte en definition som maskerar sig som mätning.
- **Påverkar moduler**: processing/scorer.py (N(j) OCH AnomalyScore som separata kolumner), validation/backtester.py, glossar (ta bort "operationalisering"-påståendet), novelty_concepts (avsnitt 5, 8), PoC-rapport
- **Beslutat av**: Projektägare + AI-kollaboratör
-----
 
## D-011 — Omkalibrering av N(j): ε som shrinkage, count-golv, höjd kohortstorlek
 
- **Datum**: 2026-06-16
- **Kategori**: Kalibrering
- **Fråga**: Med provisoriska värden (α=5, β=0.5, ε=0.01) och kohortstorlek 6/13/6 per modell belönar N(j) en enstaka hög-temp-träff (N≈0.97) högre än ett bättre belagt scenario (N≈0.80). ε=0.01 är numeriskt skydd, inte shrinkage. Formeln motsäger Faktor 2 i novelty_concepts ("en enstaka träff ska inte ge hög novelty") och gör top-rankningen brusdriven.
- **Valt alternativ**:
  - ε omtolkas som explicit Laplace-shrinkage i φ-nämnaren — kalibreras mot data, inte fast 0.01.
  - Count-golv: scenarier med c_total < m (start m = 2–3) rankas inte i top-listan utan flaggas som "single-agent, ofiltrerat". Alternativt shrinkage-faktor: N(j) · c_total/(c_total + k).
  - α och β kalibreras via sensitivity analysis (M3) — inte låsta på intuition.
  - Agenter per kohort i ytterkohortterna höjs (Auditors/Chaos Pilots) så φ inte domineras av {0, ±0.89}.
- **Förkastade alternativ**: Behålla α=5/β=0.5/ε=0.01 — producerar precis den brusbelöning Faktor 2 varnar mot. Enbart höja β — otillräckligt.
- **Motivering**: ε-som-shrinkage + count-golv adresserar stabilitet (PoC-fråga 3) och Faktor 2:s designintention. Höjd kohortstorlek gör φ statistiskt meningsfull — annars vilar W1-B-diversitetsmåtten på sand.
- **Påverkar moduler**: config.py (ALPHA/BETA/EPSILON provisoriska, AGENTS_PER_COHORT höjs, COUNT_FLOOR), processing/scorer.py, M3-sensitivity-steg före scorer-lås, novelty_concepts, PoC-rapport
- **Beslutat av**: Projektägare + AI-kollaboratör
-----
 
## D-012 — Embedding-karakteriseringen kalibrerar ALLA fyra cosine-trösklar; Basel III-absens verifieras före korpuslås
 
- **Datum**: 2026-06-16
- **Kategori**: Kalibrering / Korpus
- **Fråga**: D-008 lät karakteriseringen kalibrera θ_absens och θ_match. Men systemet har fyra trösklar i samma anisotropiska MiniLM-rum: δ (dedup, 0.85), θ_absens (0.5), θ_match (0.75) och θ_novelty (glossar). δ=0.85 kan stänga av dedupliceringen helt om parafraser hamnar på 0.6–0.7, vilket deflaterar frekvenser och gör (1−P)≈1 för allt. Dessutom verkar θ_novelty och θ_absens vara samma storhet under två namn. Basel III LCR/NSFR modellerar duration- och run-risk; SVB-target riskerar CosSim ≥ θ_absens mot Basel III-texten.
- **Valt alternativ**:
  - Embedding-karakteriseringen utökas till samtliga fyra trösklar med konsistenskrav: θ_match > mellanläge-fördelningen > θ_absens, och δ satt så att parafraser slås ihop men distinkta scenarier inte gör det.
  - θ_novelty och θ_absens slås ihop till ett namn (θ_absens) eller relationen definieras explicit i glossaret.
  - Basel III-absens verifieras FÖRE korpuslås: mät SVB-target mot Basel III-sammanfattningen direkt. Om CosSim ≥ θ_absens: precisera utdraget, byt dokumentet, eller justera påståendet från "frånvarande" till "underrepresenterat". Utfallet loggas som egen post.
- **Förkastade alternativ**: Kalibrera bara θ_absens/θ_match (D-008 som det stod) — otillräckligt; δ och θ_novelty lever i samma rum. Anta att Basel III inte överlappar — måste mätas, inte antas.
- **Motivering**: Embedding-modellen är mätstickan för allt. En inkonsekvent tröskeluppsättning gör hela nedströmskedjan tyst skev. Basel III-frågan konfronteras före körning, inte vid verifieringssteget.
- **Påverkar moduler**: analysis/embedding_characterization.py, experiment_protokoll (avsnitt 0, 2), glossar, config.py (DEDUP_THRESHOLD), data/corpus/
- **Beslutat av**: Projektägare + AI-kollaboratör
-----
 
## D-013 — Ablation i PoC; baseline-riktning; IF-förlust som tillåtet utfall
 
- **Datum**: 2026-06-16
- **Kategori**: Metod
- **Fråga**: Naiv baseline rankar efter frekvens, systemet efter sällsynthet, testet är ett sällsynt target — att sällsynthet vinner är nära tautologiskt. Ablationerna (ta bort temperaturvariation; ta bort φ-termen) är hypotestestet men skjutna till fullskalig fas. Isolation Forest beräknar korpusavstånds-anomali ≈ D-001 mer direkt än N(j); om IF slår N(j) är det ett meningsfullt fynd.
- **Valt alternativ**:
  - Minst en ablation dras in i PoC: en "platt-temperatur"-körning där alla agenter kör vid ett enda innovators-τ, samma antal anrop, ingen kohortstruktur. Isolerar vad temperaturspridningen tillför (PoC-fråga 1).
  - Backtestet ramas om: IF-förlust (IF rankar SVB-scenariot högre än N(j)) är ett tillåtet och rapporterbart utfall som informerar D-010. Accept/reject-tabellen utökas med raden "IF > N(j)" som distinkt tolkad utfall.
- **Förkastade alternativ**: Skjuta alla ablationer till fullskalig fas — PoC saknar då det enda test som skiljer hypotesen från en dyr frekvensräknare. Behandla IF-förlust som nollresultat att tona ner.
- **Motivering**: Ablationen är den billiga, definitiva versionen av PoC-fråga 1. IF-förlust som informativt utfall binder projektet vid sin egna standard.
- **Påverkar moduler**: validation/baselines.py (platt-τ-ablation som tredje jämförelse), main.py (--ablation-flagga), experiment_protokoll (avsnitt 6, 7), PoC-rapport
- **Beslutat av**: Projektägare + AI-kollaboratör
-----
 
## D-014 — Synka och lås EN agent-prompt; generisk framing för discovery-testet
 
- **Datum**: 2026-06-16
- **Kategori**: Metod
- **Fråga**: main.py har en generisk BCM-prompt; experiment_protokoll avsnitt 4 har en finansspecifik prompt ("rapidly threaten the solvency..."). Två problem: motstridiga signaler (D-004:s failure-mode), och den finansiella prompten pekar agenterna rakt mot bank-soliditet vilket blåser upp skenbar SVB-recall ovanpå tränings-confounden.
- **Valt alternativ**: En enda prompt låses i config.py och refereras därifrån — inte dupliceras. För SVB-discovery-testet används den generiska BCM-prompten (ingen "financial institution / solvency"-styrning). Den finansspecifika förkastas som test-prompt men får finnas som separat, explicit domänbetingad körning om man vill mäta något annat, rapporterad som sådan.
- **Förkastade alternativ**: Behålla båda prompterna — motstridig signal. Använda den finansspecifika som test-prompt — läcker target, gör recall-siffran meningslös.
- **Motivering**: Discovery-påståendet kräver att target inte är inbyggt i prompten. En prompt, en källa.
- **Påverkar moduler**: config.py (TEST_PROMPT centraliserad), main.py, experiment_protokoll (avsnitt 4)
- **Beslutat av**: Projektägare + AI-kollaboratör
-----
 
## D-015 — Uppdatera project_instructions_2.md och rensa kvarvarande terminologibrott
 
- **Datum**: 2026-06-16
- **Kategori**: Infrastruktur / Terminologi
- **Fråga**: project_instructions_2.md pekar på ersatta filer (glossar_v1.pdf, experiment_protokoll_v1.pdf, claude_code_prompt_v2.md) och har en öppna-beslut-tabell från före D-006–D-009. claude_code_prompt_v3 Step 3 säger fortfarande "Shannon-entropi H(τ)" — D-007-brott.
- **Valt alternativ**: project_instructions_2.md → v1.2: dokumenttabellen pekar på faktiska filer (v2/v3/.md-versioner); öppna-beslut-tabellen synkas mot beslutslog.md:s aktuella öppna poster; "entropy-kurvan" → "diversitets-kurvan". claude_code_prompt_v3 Step 3 och alla Modul-6-referenser: "Shannon-entropi" → korrekt terminologi (D-007, D-016).
- **Förkastade alternativ**: Lämna instruktionsfilen som den är — föråldrade pekare i just den fil som styr varje session.
- **Motivering**: Instruktionsfilen är inkörsporten till varje session. Pekare som pekar fel undergräver terminologidisciplinen vid roten.
- **Påverkar moduler**: project_instructions_2.md (→ v1.2), claude_code_prompt_v3.md (→ v4)
- **Beslutat av**: Projektägare + AI-kollaboratör
-----
 
## D-016 — Per-steg-entropi via top_logprobs som PoC-leverans (reviderar D-007:s token-mått)
 
- **Datum**: 2026-06-16
- **Kategori**: Kalibrering / Terminologi
- **Fråga**: D-007 arkiverade top_logprobs-approximationen som "framtida förbättring". Men det poolade sampled-token-måttet mäter mest Zipf-fördelad vokabulärfrekvens och kan vara nära platt över τ — stödjer då inte τ-låset. top_logprobs (topp-20 per position) är tillgängligt nu via OpenAI-API:t och ger faktiskt temperaturkänslig per-steg-osäkerhet.
- **Valt alternativ**: Per-steg-entropi över den trunkerade topp-k-fördelningen (top_logprobs, topp-20) blir det primära token-måttet i PoC, benämnt som vad det är: en trunkerad topp-k-approximation av per-steg-entropi — INTE full Shannon-entropi (förblir otillgänglig via API:t). Det poolade sampled-token-måttet stryks om det inte tillför något utöver detta. D(τ) förblir det primära underlaget för τ-låset.
- **Förkastade alternativ**: Behålla poolat mått som enda token-mått — riskerar att vara platt över τ. Lova full Shannon-entropi — tekniskt ogenomförbart.
- **Motivering**: W2-A vill mäta per-steg-osäkerhet som funktion av τ. top_logprobs-approximationen mäter närmare rätt sak. Uppgraderingen sker under ärligt namn.
- **Påverkar moduler**: analysis/entropy_curve.py, agents/runner.py (top_logprobs aktiveras), glossar (sampled-token-posten), claude_code_prompt Step 5, D-007 (se not ovan), PoC-rapport
- **Beslutat av**: Projektägare + AI-kollaboratör
-----

## D-017 — Lås alla fyra cosine-trösklar; Basel III-gate-utfall

- **Datum**: 2026-06-16
- **Kategori**: Kalibrering / Korpus
- **Fråga**: Embedding-karakteriseringen (Step 4.5) kördes mot all-MiniLM-L6-v2. Observerade fördelningar: known-related mean=0.657 max=0.730, middle-ground mean=0.390, known-unrelated mean=0.041 max=0.261. Provisorisk DEDUP_THRESHOLD=0.85 empiriskt motbevisad — related max=0.730 innebär att ingenting dedupliceras vid 0.85. Basel III gate: CosSim(SVB_target, Basel_III)=0.591 (borderline). Vilket värde på delta, theta_match, theta_absens? Vad görs med Basel III-överlappet?
- **Valt alternativ**:
  - delta (DEDUP_THRESHOLD) = **0.70** — fångar nära-identiska outputs; related max=0.730 sätter taket
  - theta_match = **0.55** — midpunkt related mean (0.657) och middle-ground mean (0.390)
  - theta_absens = **0.30** — konservativt under middle-ground mean (0.390); minskar falska absens-claims
  - theta_novelty = theta_absens = **0.30** per D-012 (ett namn, inte två)
  - Basel III-gate: **Alternativ A** — justera påståendet från "frånvarande" till "underrepresenterat". Basel III stannar i korpusen; PoC-rapporten formulerar att SVB-mekanismen är underrepresenterad snarare än frånvarande i Basel III-ramverket.
- **Förkastade alternativ**: Behålla delta=0.85 (empiriskt motbevisat). Precisera Basel III-utdrag (alt. B) eller byta dokument (alt. C) — onödig friktion; "underrepresenterat" är ett ärligare och mer defensibelt påstående.
- **Motivering**: Konsistenskravet håller: theta_match (0.55) > middle-ground mean (0.390) > theta_absens (0.30). delta=0.70 strax under related max — fångar sanna parafras-outputs utan att slå ihop distinkta scenarier.
- **Påverkar moduler**: config.py (DEDUP_THRESHOLD=0.70, THETA_MATCH=0.55, THETA_ABSENS=0.30 — nu låsta), processing/deduplicator.py, validation/backtester.py, PoC-rapport
- **Beslutat av**: Projektägare + AI-kollaboratör
-----
 
## Öppna beslut (ej fattade — Claude Code ska INTE anta dessa)
 
| Ref | Fråga | Blockerar | Status |
|-----|-------|-----------|--------|
| W2-A | τ-värden låses efter per-steg-entropi (top_logprobs) + D(τ)-kurvan (Modul 6) | config.py | D-002/D-007/D-016 fattade; τ-lås väntar på kurvorna |
| M3 | Hur kalibreras α, β, δ, ε (shrinkage), m (count-golv)? Sensitivity analysis-plan? | scorer.py | Öppet — schemalägg explicit före scorer-lås |
| Trösklar | Alla fyra cosine-trösklar | backtester.py, deduplicator.py | **LÅST D-017**: delta=0.70, theta_match=0.55, theta_absens=theta_novelty=0.30 |
| Basel III | SVB-target-absens mot Basel III | data/corpus/ | **FATTAT D-017**: "underrepresenterat" — Basel III stannar i korpusen |
 
-----