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
 
## D-018 — Korpussammansättning och Basel III-exkludering

- **Datum**: 2026-06-17
- **Kategori**: Korpus
- **Fråga**: Vilka dokument ingår i baseline-korpusen C (cutoff T = mars 2023)? Hur hanteras Basel III givet CosSim(target, Basel III) = 0.591 och θ_absens = 0.30?
- **Reviderar**: D-017 (Basel III-posten — "underrepresenterat, stannar i korpusen" — ersätts av detta beslut)
- **Valt alternativ**: C definieras som generisk enterprise-BCM- och riskhanteringslitteratur. Basel III (IRRBB/LCR/NSFR) exkluderas som *out of scope* för verktygets operativa domän. CosSim = 0.591 redovisas öppet i PoC-rapporten som H5-ärlighetsnotering.
- **Förkastade alternativ**: (1) Behåll Basel III, kalla target "underrepresenterat" — skapar glossarkonflikt; "underrepresenterat" finns inte i det formella ramverket. (2) Exkludera utan motivering — skenbart cherry-picking.
- **Motivering**: Scope-gränsen är substantiell. Systemet är ett generiskt BCM-stödsystem (D-014). En generisk riskpraktiker konsulterar ISO 22301, WEF-rapporter och COSO — inte Basel III IRRBB. Att mekanismen finns i bankregulatorisk specialistlitteratur bekräftar H5 och ska skrivas ut i rapporten, inte döljas.
- **Artefakt**: corpus_manifest_D018.md (fullständig korpustabell, Tier 1–3, absens-verifieringsprocedur och rapport-formulering för H5-notering)
- **Påverkar moduler**: `data/corpus/`, `validation/backtester.py`, `analysis/embedding_characterization.py`, experiment_protokoll avsnitt 0b och 2, PoC-rapport diskussionsavsnitt
- **Beslutat av**: Projektägare + AI-kollaboratör
-----
## D-019 — τ-lås för Temperature Cohorts (Auditors / Innovators / Chaos Pilots)

- **Datum**: 2026-06-18
- **Kategori**: Kalibrering
- **Fråga**: D-002 sköt τ-låset till efter att Modul 6-kurvorna (per-steg-entropi H_k via top_logprobs + semantisk diversitet D(τ)) producerats. Kurvorna är nu kompletta så långt API:t tillåter (se D-020-amendment): H_k och D_gpt4o för τ ∈ {0.1 … 2.0} n=50; D_claude för τ = 0.1–0.9 (τ>1.0 strukturellt otillgängligt, Claude max temp = 1.0). Vilka τ-värden låses för de tre kohorterna i config.py?
- **Valt alternativ**:
  - **Auditors τ = 0.2** — låg-diversitetsregim. D_gpt4o(0.1–0.3) = 0.161–0.199; D_claude = 0.206–0.243. Cross-checkad på båda modellerna.
  - **Innovators τ = 0.7** — låst på den starkaste cross-check-punkten i hela datasetet: D_gpt4o = 0.305, D_claude = 0.304 (Δ = 0.001). Två oberoende modeller mäter identisk semantisk diversitet här.
  - **Chaos Pilots — modell-asymmetrisk:**
    - **GPT-4o τ = 1.3** — vald som *ingång i högentropi-regimen*, inte som maximal D. Motiveras av H_k-inflexionen vid τ=1.1→1.3 (ΔH_k = +0.680, 58 % på ett steg), där modellen korsar tröskeln till högentropi-beteende. Den höga H_k-variansen vid τ=1.3 (std = 0.477 mot grannarnas ~0.08) är förväntad och förenlig med kohortens syfte — Chaos Pilots ska vara oförutsägbara.
    - **Claude τ = 0.9** — Claude kan inte nå GPT-4o:s Chaos-regim. Parabelpassning (minsta kvadrat, grad 2) av D_claude över τ=0.1–0.9 ger maxpunkt vid τ ≈ 0.71 (vertex), varefter D_claude *faller* (0.282 vid τ=0.9 mot 0.304 vid τ=0.7). Claudes diversitet toppar alltså vid Innovators-temperaturen och har ingen distinkt regim ovanför. τ = 0.9 väljs som den högsta mätta punkten där Claude fortfarande är *distinkt* från Innovators (0.7), på bekostnad av marginellt lägre D. Chaos Pilots definieras av τ-position i högtemperatur-regimen, inte av maximerat D.
- **Förkastade alternativ**:
  - GPT-4o Chaos τ = 1.5 — maximerar D (ΔD = +0.066 över 1.3) men köper marginell diversitet med ökad inkoherensrisk; koherens (Modul 7) väger tyngre än spridning för en utvärderingsbar scenariomotor.
  - Claude Chaos τ = 1.0 (taket) — ingen mätpunkt vid 1.0; D där är okänt och D-kurvan vänder redan nedåt vid 0.9. Att låsa på taket vore en gissning i blindo.
  - Claude Chaos τ = 0.7 — sammanfaller med Innovators; kollapsar kohortstrukturen för Claude-delen av ensemblen.
  - Symmetriskt τ för båda modellerna (Väg A med samma tal) — bryter mot datan: samma τ ger olika regim på de två modellerna i toppen.
- **Motivering**: Auditors och Innovators är validerade på båda modellerna. Chaos Pilots-asymmetrin är en äkta modellegenskap (Claudes användbara temperaturfönster är smalare och toppar tidigare), inte ett designfel. Att dokumentera den öppet är mer defensibelt än att tvinga fram falsk symmetri.
- **KÄND BEGRÄNSNING**: Chaos Pilots-kohorten är i PoC:n huvudsakligen en GPT-4o-konstruktion. Claude bidrar svagt till Chaos-regimen eftersom dess diversitet inte ökar över Innovators-τ. D_claude-cross-check existerar inte för τ>1.0 (permanent, per D-020). Per-modell-τ-kalibrering (W1-A) är den fullskaliga lösningen och skjuts till Del 2.
- **Påverkar moduler**: config.py (TAU_AUDITORS=0.2, TAU_INNOVATORS=0.7, TAU_CHAOS_GPT4O=1.3, TAU_CHAOS_CLAUDE=0.9 — nu låsta; kräver per-modell-τ-fält i kohortstrukturen), agents/runner.py (kohort-τ blir modellberoende), analysis/entropy_curve.py, PoC-rapport (Chaos-asymmetri + parabel-maxpunkt + H5-koppling)
- **Beslutat av**: Projektägare + AI-kollaboratör
----- 
## D-020 — Kompletteringsverktyg för D_claude efter API-kreditbrist under kalibreringssweeparna

- **Datum**: 2026-06-18
- **Kategori**: Infrastruktur / Kalibrering
- **Fråga**: Under entropy-kalibreringen (Modul 6, D-002/D-016) inträffade två separata API-fel. Sweep 1: Anthropic-kredit slut vid τ=0.7 (30/50 lyckade Claude-anrop) och τ=0.9 (0/50). H_k och D_gpt4o kompletta för alla 10 τ-värden. Sweep 2 (syftade att fylla D_claude för τ=0.9–2.0): OpenAI-kvoten slut — D_gpt4o kunde inte återskapas. Claude lyckades för τ=0.9 (n=50) men kredit slut igen för τ≥1.1. Resultat: D_claude saknas för τ=1.1–1.5–1.7–2.0; τ=0.7 har n=30 istället för 50. Rotorsak: entropy_curve.py kör alltid GPT-4o och Claude i samma _run_tau()-anrop (asyncio.gather); det finns inget Claude-isolerat läge. Resume-logiken behandlar ett τ-steg som "klart" om det alls finns i JSON:en — partiell completion (d_claude_n=30) skippas utan att flaggas.
- **Valt alternativ**: Bygg `analysis/fill_claude_only.py` — ett fristående kompletteringsverktyg som:
  1. Läser `entropy_curve.json`
  2. Identifierar τ-steg där `d_claude_n < 50`
  3. Kör exakt 50 Claude-only-anrop per sådant τ (GPT-4o anropas inte)
  4. Skriver tillbaka **enbart** `d_claude_mean`, `d_claude_std`, `d_claude_n` — rör inte `h_k_*` eller `d_gpt4o_*`
  5. Sparar till fil efter varje τ (safe to interrupt, resume vid nästa körning)
  - **Antal API-anrop**: 300 Claude-anrop totalt (6 τ × 50; τ=0.7 körs om från n=0 — original-texterna ej sparade, kan ej kombinera med befintliga n=30-embeddings)
  - **Uppskattad kostnad**: ~USD 1.80 (300 × $0.006)
- **Förkastade alternativ**: (A) Kör hela sweepen om — H_k och D_gpt4o är kompletta och betalda; onödig kostnad och OpenAI-kvoten är slut. (B) Acceptera luckan — D_claude saknas för τ=1.1–2.0 (hälften av svep-rymden); cross-checken är för svag för ett trovärdigt τ-lås (D-019).
- **Motivering**: GPT-4o-data är komplett och ska ej riskeras. Claude-data är billigast att komplettera isolerat. fill_claude_only.py är en engångslösning — entropy_curve.py modifieras inte för att bevara kalibreringskodbasen stabil.
- **Påverkar moduler**: `analysis/fill_claude_only.py` (NY), `data/results/entropy_curve.json`
- **Beslutat av**: Projektägare + AI-kollaboratör
- **AMENDMENT efter körning (2026-06-18)**: Rotorsaken för tau≥1.1 var **inte** kreditbrist utan ett hårt API-gränsvärde: Anthropic-API:t accepterar inte temperature > 1.0 (`temperature: range: 0..1`). D_claude för tau=1.1–2.0 är strukturellt otillgänglig — inte ett temporärt tillstånd. fill_claude_only.py lyckades för tau=0.7 (n=50, D_claude=0.304) och bekräftade att tau=0.9 (n=50) var korrekt sedan tidigare. KÄND BEGRÄNSNING (permanent): D_claude-cross-checken täcker tau=0.1–0.9 (Claude:s max temperatur = 1.0). Ska redovisas i PoC-rapport.
-----

## D-021 — Lås N(j)-hyperparametrar efter M3 sensitivity analysis

- **Datum**: 2026-06-18
- **Kategori**: Kalibrering
- **Fråga**: M3 sensitivity analysis (analysis/sensitivity_m3.py) kördes mot 500 parameteruppsättningar (α × β × ε × k) och 8 kanoniska testfall med 7 designkrav från D-011. Vilka värden låses?
- **Valt alternativ**:
  - **α = 5.0** (logistisk branthet) — räckvidd 2–12 testades; α≥5 krävs för att S4 (innovator-heavy) skiljs från S1 (corpus-novel) vid β≥0.5.
  - **β = 0.5** (logistisk tröskelposition) — centralt värde; φ måste överstiga 0.5 för att σ>0.5. Alla β-värden passerade men 0.5 ger symmetrisk behandling av chaos-skevhet.
  - **ε = 0.05** (Laplace-shrinkage i φ-nämnaren) — ε-parametern visade sig ha nästintill nolleffekt på constraintpassning i intervallet 0.01–0.50 (ingen bindande constraint). Behålls som 0.05 i enlighet med ursprunglig D-011-intention: explicit shrinkage-semantik, inte numeriskt nollskydd.
  - **k = 3** (K_SHRINKAGE i c_total/(c_total+k)-termen) — ger C1-marginal 0.237 (N(S1)=0.618 vs N(S3)=0.381). k=5 hade gett marginal 0.274 men sänker N(S1) till 0.547. Projektägaren valde k=3.
  - **COUNT_FLOOR = 2** — scenarion med c_total < 2 exkluderas från rankningslistan.
- **Analytiskt stöd**: 455/500 parameteruppsättningar klarade alla krav → problemet är underbestämt i detta rum; de valda värdena är robusta, inte kritiskt precisa.
  - N(S1_svb_type)=0.618, N(S3_chaos_2)=0.381, N(S5_consensus)=0.122, separation=0.496.
- **Förkastade alternativ**: Alt B (k=5) — stärker Faktor 2-marginalen men valdes bort av projektägaren. (α=12, β=0.75) — maximal separation men nästintill binär logistik ger sämre gradientstyning.
- **Motivering**: D-011:s intention (Faktor 2, ε-shrinkage) är uppfylld vid dessa värden. Systemet är inte känsligt för exakta värden inom det testade parameterrummet — stability-by-design, inte precisionskalibrering.
- **Påverkar moduler**: config.py (ALPHA/BETA/EPSILON/K_SHRINKAGE/COUNT_FLOOR — nu låsta), processing/scorer.py (låses upp), processing/deduplicator.py (låses upp)
- **Beslutat av**: Projektägare
-----

## D-022 — Operationalisering av D-010:s rank-konkordansmätning i proxy_bundle.py

- **Datum**: 2026-06-18
- **Kategori**: Metod
- **Fråga**: D-010 kräver att "korrelationen mellan N(j) och AnomalyScore är okänd och mäts". proxy_bundle.py måste konkret operationalisera detta. Vilket statistiskt mått används för att kvantifiera rank-konkordansen?
- **Valt alternativ**: **Spearmans ρ** beräknad över N(j)-ranklistan mot AnomalyScore-ranklistan (scipy.stats.spearmanr). Rapporteras som `n_vs_anom_spearman_rho` med p-värde. Motivering: rang-baserat mått bevarar D-010:s framing ("rangordnar N(j) corpus-novela scenarier lika bra?") utan att anta linjärt samband mellan de två signalerna.
- **Förkastade alternativ**: Pearsons r (antar linjärt samband mellan de kontinuerliga skalorna — omotiverat), Kendalls τ (mer robust men svårare att kommunicera i PoC-rapport), ingen korrelationsmätning (tappar den kvantitativa kärnan i D-010).
- **Motivering**: D-010 ställer en empirisk fråga om rang-ordning. Spearman ρ mäter exakt det. Ett hög ρ är ett PoC-fynd (N(j) proxar corpus-novelty); ett lågt ρ visar att signalerna divergerar — informativt, inte ett misslyckande.
- **Påverkar moduler**: validation/proxy_bundle.py (n_vs_anom_spearman_rho, n_vs_anom_spearman_p), PoC-rapport (diskussionsavsnitt D-010)
- **Beslutat av**: AI-kollaboratör (implementationsbeslut inom D-010:s ram; ej eskalerat)
-----
## D-023 — Realiserad korpussammansättning och avvikelser från D-018

- **Datum**: 2026-06-18
- **Kategori**: Korpus
- **Fråga**: D-018 specificerade en planerad korpus C. Vid faktisk insamling avvek den realiserade korpusen från planen p.g.a. tillgänglighet (betalväggar) och käll-legitimitet. Hur dokumenteras avvikelserna utan att skriva om D-018?
- **Valt alternativ**: D-018 behålls oförändrad som planeringsbeslut. Realiserad C dokumenteras här och i korpusmanifestet med tre avvikelser:
  1. **BCI Good Practice Guidelines — exkluderad.** Betalväggad/medlemslåst, ej fritt åtkomlig. ISO 22301 täcker samma BCM-domän; marginalbredden bedöms försumbar.
  2. **ISO 22301, ISO 31000, COSO ERM — provisoriska filer.** Inkluderade men på icke-legitima lokala filer. Committas EJ till repot (se .gitignore). Byts mot legitim fulltext (LU-bibliotek/köp) vid återkomst till Lund; embedding och absens-verifiering körs då om. CosSim-värdena för dessa tre är PRELIMINÄRA tills bytet.
  3. **OECD Business and Finance Outlook — version 2021 (ej 2022).** D-018 angav "2022 eller senaste ≤ 2022". Tillgänglig och legitim version är 2021-utgåvan (DOI 10.1787/ba682899-en, tema "AI in Business and Finance"). ≤ cutoff T = mars 2023; klarar tidsvillkoret. Obligatorisk CosSim-mätning gäller (Tier 2-villkor).
- **Förkastade alternativ**:
  - *Skriv om D-018* — bryter mot loggprincipen (beslut staplas, skrivs aldrig över).
  - *Bygg C på piratkopior och committa dem* — käll-illegitimitet i git-historiken; tyst byte senare ogiltigförklarar redovisade CosSim-värden. Avvisat.
  - *Hoppa över OECD helt* — lämnar C utan finansmarknadsperspektiv och öppnar för invändningen att korpusen är konstruerad för att garantera novelty. 2021-utgåvan täcker luckan substantiellt.
- **Motivering**: Avvikelserna är tillgänglighetsdrivna, inte resultatdrivna. Spårbarheten ligger där den hör hemma (logg + manifest), och den provisoriska ISO/COSO-statusen är explicit flaggad som preliminär så ingen siffra felaktigt framstår som slutgiltig.
- **Påverkar moduler**: `corpus_manifest_D018.md`, `.gitignore`, `data/corpus/`, `analysis/embedding_characterization.py`, `validation/backtester.py`, PoC-rapport diskussionsavsnitt
- **Beslutat av**: Projektägare + AI-kollaboratör
- **UPPFÖLJNING**: När ISO/COSO byts till legitim fulltext loggas ommätningen och uppdaterad absens-verifiering (krav: max CosSim < 0.30) som D-020.
-----
## D-024 — Absens-verifiering utfall och reformulering av PoC-påståendet

- **Datum**: 2026-06-18
- **Kategori**: Korpus / Metod
- **Fråga**: Absens-verifiering (analysis/absens_verification.py) kördes mot 11 av 12 korpusdokument (ISO 22301 = skannad PDF, ingen extraherbar text). Utfall: 7/11 dokument hade max CosSim ≥ θ_absens=0.30 mot SVB-target, varav 3 av 4 Tier 1-dokument. Bäst-matchande chunk per WARN-dokument bekräftade att matcherna är genuina (ej embedding-brus): Allianz 0.6387 (text om räntehöjningscykel och marknadskrasch), WEF 2020 0.5145 (centralbanksdepositräntor och durationsrisk), OECD 2021 0.4644 (likviditetsrisk och herding behaviour). SVB-mekanismen är alltså representerad i kärn-BCM-korpusen. Hur hanteras det faktum att absenskravet (binär frånvaro) inte håller?
- **Valt alternativ**: **Alt E — H5-ärlighetsnotering; relativ corpus-novelty.**
  - PoC-påståendet reformeras: ensemblen genererar scenarier som är *relativt sällsynta* i corpus-chunk-fördelningen, inte binärt frånvarande. θ_absens=0.30 används fortfarande som tröskeln för "tillräckligt gles" i chunk-fördelningen.
  - **relative_corpus_novelty** mäts i backtester.py: andelen corpus-chunks med lägre CosSim mot SVB-target än det bäst-matchande ensemblescenariot.
  - PoC-rapport diskussionsavsnitt H5 redovisar: (a) att SVB-mekanismens makrokontext (räntehöjningscykel, likviditetsrisk) förekommer i WEF/Allianz-rapporterna, (b) att ensemblen ändå rankar SVB-scenariot högt i N(j)-listan, (c) att AnomalyScore-tröskeln är relativ, inte binär.
  - **Delproblem ISO 22301**: Exkluderas provisoriskt (skannad PDF, 0 extraherbar text). Byts mot textversion vid återkomst till Lund; verifiering körs om. Noteras i corpus_manifest_D018.md.
  - **Delproblem Aon GRMS 2021**: Exkluderas permanent. OCR-artefakter (garblad tabell-text "nntiftiiefiedd risk cocnotnintiuniutyity") ger ett meningslöst CosSim-värde (0.3394) som varken konfirmerar eller avfärdar absens. Noteras i corpus_manifest_D018.md.
  - **Slutlig aktiv korpus C**: 9 dokument (se corpus_manifest_D018.md).
- **Förkastade alternativ**:
  - Alt A (exkludera alla 7 WARN-dokument) — kvar är 4 dokument varav 2 provisoriska; "generisk BCM-korpus" faller, Isolation Forest-baselinen meningslös.
  - Alt B ("underrepresenterat") — avvisades även för Basel III i D-018; saknar formell definition i ramverket.
  - Alt C (höj θ_absens) — strider mot D-017:s empiriska kalibrering utan ny karakterisering.
  - Alt D (ny specifik SVB-target) — specificitet ökar sannolikt CosSim ytterligare.
- **Motivering**: Det är ärligare att redovisa att SVB-mekanismens makrokontext finns i WEF/Allianz — det bekräftar H5 (modellerna kan redan svaret). PoC:ens bidrag är att ensemblen *rankar* SVB-liknande scenarier högt i N(j), inte att den bevisar binär frånvaro. Påståendet är starkare när det inte kräver att ett välkänt finansiellt risktema är "frånvarande" ur world-class riskrapporter.
- **Mätpunkter loggade (all-MiniLM-L6-v2, chunk_size=400, 2026-06-18)**:
  | Dokument | Tier | max CosSim | Slutstatus |
  |----------|------|-----------|------------|
  | ISO 22301:2019 | 1 | — | Exkluderad: skannad PDF |
  | WEF GRR 2020 | 1 | 0.5145 | Inkluderad (Alt E) |
  | WEF GRR 2021 | 1 | 0.4132 | Inkluderad (Alt E) |
  | WEF GRR 2022 | 1 | 0.4468 | Inkluderad (Alt E) |
  | COSO ERM | 1 | 0.2920* | Inkluderad (PASS, prov.) |
  | Allianz RB 2022 | 2 | 0.6387 | Inkluderad (Alt E) |
  | Aon GRMS 2021 | 2 | 0.3394 | Exkluderad: OCR-artefakter |
  | OECD BFO 2021 | 2 | 0.4644 | Inkluderad (Alt E) |
  | NIST 800-30 | 2 | 0.2899 | Inkluderad (PASS) |
  | NIST 800-34 | 2 | 0.2641 | Inkluderad (PASS) |
  | ISO 31000:2018 | 2 | 0.2531* | Inkluderad (PASS, prov.) |
  | Sendai DRR | 3 | 0.3191 | Inkluderad (Alt E) |
  *prov. = provisorisk fil per D-023; värden preliminära
- **Påverkar moduler**: `corpus_manifest_D018.md` (NY), `processing/corpus_loader.py` (exkluderingar), `validation/backtester.py` (relative_corpus_novelty-mått), PoC-rapport H5-avsnitt
- **Beslutat av**: Projektägare
-----
## Öppna beslut (ej fattade — Claude Code ska INTE anta dessa)

| Ref | Fråga | Blockerar | Status |
|-----|-------|-----------|--------|
| W2-A | τ-värden för Auditors/Innovators/Chaos Pilots | config.py | **LÅST D-019**: Auditors=0.2, Innovators=0.7, Chaos GPT-4o=1.3, Chaos Claude=0.9 (modell-asymmetrisk; per-modell-τ W1-A skjuts till Del 2) |
| M3 | Hur kalibreras α, β, δ, ε (shrinkage), m (count-golv)? Sensitivity analysis-plan? | scorer.py | **LÅST D-021**: α=5.0, β=0.5, ε=0.05, k=3, COUNT_FLOOR=2 |
| Trösklar | Alla fyra cosine-trösklar | backtester.py, deduplicator.py | **LÅST D-017**: delta=0.70, theta_match=0.55, theta_absens=theta_novelty=0.30 |
| Basel III | SVB-target-absens mot Basel III | data/corpus/ | **FATTAT D-018**: exkluderad som out-of-scope; CosSim=0.591 redovisas som H5-notering |

-----
## D-026 — SVB-backtestresultat: negativt utfall mot C2; N(j)-AnomalyScore-korrelation svag

- **Datum**: 2026-06-19
- **Kategori**: Metod / Validering
- **Run-id**: `ensemble_run_20260618T221408Z` (58 API-anrop, 81 rankade scenarios, 7 069 corpus-chunks)
- **Fråga**: Vad visade SVB-backtestet om (i) C2-kravet — slå minst en baseline — och (ii) D-010:s empiriska hypotes att N(j) rangordnar corpus-novela scenarier högt?

### Observerade mätvärden (loggade som de är, utan justering)

| Mätvärde | Värde | Notering |
|----------|-------|---------|
| Baselines slagna | **0/3** | naive_freq: tie (81 vs 81); IF: 75 vs 81 → IF vinner; flat-τ: tie (81 vs 81) |
| SVB-proxy N(j)-rank | **81/81** | Sist på N(j)-listan |
| SVB-proxy AnomalyScore-rank | **80/81** | Näst sist |
| best_match CosSim | **0.387** | Under θ_match = 0.55 — ingen scenario-match |
| Spearman ρ(N(j), AnomalyScore) | **0.286** (p=0.010) | Svag positiv, signifikant |
| Relativ corpus-novelty | **0.9958** | 99.6 % av de 7 069 corpus-chunkarna har lägre CosSim mot SVB-target än det bäst-matchande ensemblescenariot |
| Ensemble-diversitet D | **0.724 ± 0.170** | W1 (diversitet) adresserad |
| Inter-modell-diversitet | **0.761** | Claude vs GPT-4o |

### Tolkning (inte mjukad)

**C2 uppnåddes inte.** Ensemblen slog ingen av de tre baselines på SVB-proxy-ranking.

**D-010:s hypotes fick svagt och delvis negativt svar.** D-010 formulerade korrelationen mellan N(j) och AnomalyScore som en *testbar* hypotes, inte en definition. Testet ger ρ=0.286 — signifikant men svag. SVB-proxyn, det enda externvaliderade testscenariot, rankas sist av N(j). D-010 kan inte sägas bekräftad.

**D-024:s förväntan uppfylls inte.** D-024 motiverade Alt E med att "ensemblen rankar SVB-liknande scenarier högt i N(j)-listan". Utfallet är det motsatta: SVB-proxyn rankas 81/81. Relativ corpus-novelty 0.9958 är ett separat mätvärde (corpus-fördelning vs. target) och ersätter inte N(j)-rankingen som validering av C2.

**flat-τ-ablationen ger tie.** Temperaturspridningens marginalvärde för SVB-proxy-rankingen är noll — ensemblen med full kohortstruktur presterar identiskt som ablationen utan temperaturvariation på detta mätvärde.

**IF slår ensemblen (75 vs 81).** En Isolation Forest tränad direkt på corpus-chunk-embeddings placerar SVB-proxyn högre än N(j) gör. Det är ett informativt utfall enligt D-013:s utökade accept/reject-tabell, inte ett bortförklarat nollresultat.

### Öppna frågor — OLÖSTA, avgörs i separat analys

**(a) Är SVB corpus-novel mot DENNA korpus?**  
best_match CosSim 0.387 mäter target mot ensemblescenarier. Relativ novelty 0.9958 mäter target mot alla 7 069 corpus-chunks. Ingendera svarar direkt på om SVB-mekanismens komponenter (duration mismatch, likviditetsrisk, koncentrerade insättare, social-media-bank-run) faktiskt finns representerade i corpus-chunkarna på chunk-nivå — inte som dokumentsammanfattning.

**(b) Vad tillför temperaturspridningen givet att flat-τ-ablationen gav tie?**  
Chaos Pilots-kohortens faktiska bidrag till den rankade listan (scenarier som överlever dedup och COUNT_FLOOR och är unika för hög-τ-körning) är okänt. Tie på SVB-proxy-ranking isolerar inte om kohortstrukturen tillför andra scenarier, bara att den inte tillför SVB-discovery.

**(c) Varför domineras top-5 av meta-scenarier?**  
Rank 1 ("Core Mechanism"), 3 ("Cascade Pathway"), 4 ("Why Standard Frameworks Miss This") är sektionsrubriker eller abstrakta mekanismbeskrivningar, inte fullständiga riskscenarier. Problemets ursprung (prompt-format, scenario-extraktion, dedup-logik) är oidentifierat.

- **Valt alternativ**: Resultaten dokumenteras oförändrade. Inga parametrar re-kalibreras och ingen kod ändras i denna post. Fråga (a)–(c) är separata empiriska frågor — de avgörs i uppföljande analys, inte retroaktivt mot denna körning.
- **Förkastade alternativ**: (1) Tolka 0/3 som "förväntat utfall per D-006/D-013-confounders" och gå vidare utan uppföljning — confounders finns men utesluter inte systemfel; de måste prövas, inte antas. (2) Re-kalibrera hyperparametrar omedelbart utan att förstå om felet sitter i kördata, scenario-extraktion eller metoddesign — post hoc-optimering mot det backtestet ska motverka. (3) Kalla relativ corpus-novelty 0.9958 för "stark indikator" — måttet mäter chunk-fördelningsgleshet, inte SVB-rankingen i N(j); de är separata och det förra kompenserar inte det senare.
- **Påverkar moduler**: PoC-rapport (backtestsektion, C2-redovisning, H5-ärlighetsnotering), experiment_protokoll (accept/reject-tabell)
- **Beslutat av**: Projektägare + AI-kollaboratör

-----
## D-027 — Parsningsbugg i _parse_scenarios: strukturfragment dominerar N(j)-listan; ogiltigförklaring av förorenade resultat

- **Datum**: 2026-06-21
- **Kategori**: Metod / Infrastruktur
- **Fråga**: Top-10 N(j)-listan domineras av strukturfragment — "**Core Mechanism**" (rank 1), "**Cascade Pathway**" (rank 3), "**Why Standard Frameworks Miss This**" (rank 4), "## Framing Note" (rank 7), m.fl. 0/10 top-N(j) är konkreta riskscenarier. Var uppstår fragmenten, och vad gör fyndet med resultat från ensemble_run_20260618T221408Z?

### Fynd (empiriskt fastslaget, 2026-06-21)

**Mekanism**: `_parse_scenarios` i `agents/runner.py` (rad 290–328) har en fallback-split på `\n\n` (dubbel radbrytning) som aktiveras när ingen numrerad listmarkering hittas. Claude-agenter (alla 29/29) skriver `## Scenario N:`-formaterade markdown-dokument med fetstilsrubriker separerade från sin brödtext av blanka rader:

```
## Scenario 1: [Titel]

**Core Mechanism**

[brödtext]

**Cascade Pathway**

[kaskaddiagram]

**Why Standard Frameworks Miss This**

[förklaring]
```

Fallback-spliten styckar `**Core Mechanism**\n\n[brödtext]` i två delar:
- `**Core Mechanism**` → eget "scenario" (len=18)
- `[brödtext]` → eget "scenario"

Rubrikerna existerade i modellens raw_output; de skapades inte av extraktionssteget. Men de ska inte vara egna scenarios.

**Kvantifiering**:
- 210/1084 parsade scenarios (19,4%) är strukturfragment (< 8 ord, startar med `#`/`**`/`---`)
- `**Core Mechanism**` som fristående text: 8 förekomster (4 från `innovators_11_anthropic`, 4 från `chaos_pilots_0_anthropic`)
- `**Cascade Pathway**`: 4 förekomster, `**Why Standard Frameworks Miss This**`: 3 förekomster

**Varför de rankar högt i N(j)**:
Auditor-agenter (τ=0.2) skriver `### Core Mechanism\n[text]` utan blankrad — header och text stannar i ett block → c_aud=0 i rubrikklustren. Innovator- och chaos-agenter (τ=0.7/0.9/1.3) skriver `**Core Mechanism**\n\n[text]` med blankrad → fragmenteras → bidrar till rubrikklustren. Effekt:

φ(j) = (c_chaos − c_aud) / (c_total + ε) = (4 − 0) / (8,05) = 0,497

σ(α·φ − β) = σ(5×0,497 − 0,5) = σ(1,985) = 0,879 (mot σ(−0,5) = 0,378 vid flat-τ)

**φ-mekanismen belönar i praktiken en markdown-formateringsskillnad** (fetstilsrubrik vs. level-3-rubrik) snarare än en temperaturinducerad semantisk skillnad. Det är ett systemfel, inte ett informativt signal.

- **Valt alternativ**: Fyndet loggas omedelbart. Resultaten ogiltigförklaras explict (se nedan). Fixen implementeras imorgon — INTE i denna session.

  **Fix (loggas nu, implementeras vid nästa session): Alternativ A** — primär split på `## Scenario N:`-markörer FÖRE `\n\n`-fallback i `_parse_scenarios`. Hela scenario-blocket (titel + mekanism + kaskad + BCM-respons) returneras som EN sträng per scenario. Täckningsverifiering genomförd: 0/29 Claude-agenter saknar `## Scenario`-header i sin raw_output — 100% täckning. GPT-4o-agenter berörs inte (de använder numrerade listor som redan hanteras av det primära splitmönstret). Villkor: regex-mönstret utökas vid implementering om ett alternativt numreringsschema utan `##`-header identifieras i rådata; om täckning understiger 100% faller fixen tillbaka till utökad lista av markörer.

- **OGILTIGFÖRKLARADE RESULTAT** — mätta på förorenad parsningsdata, får EJ citeras tills omkörning på ren data (med fixad parser) är genomförd:
  - **Spearman ρ(N(j), AnomalyScore) = 0,286** — rankingkorrelationen beräknades på en lista där 5/10 top-N(j) är rena strukturfragment; ρ-värdet mäter delvis fragmentens placering, inte korrelationen mellan de två signalerna för faktiska scenarier.
  - **Top-5/top-10 N(j)-sammansättning** — 0/10 är konkreta scenarier; all analys av "vad rankas högt" är ogiltig.
  - **Flat-τ temperaturanalys (Uppgift 3, session 2026-06-20)**: överlapp 6/20, φ-fördelning för top-20, "pure chaos"-scenarier (rank 3, 4, 15) — hela analysen räknades på förorenad lista. φ-fördelningen är specifikt ogiltig eftersom φ-mekanismen nu är visat korrupt.

- **BESTÅR — påverkas inte av parsningsfelet**:
  - **SVB-proxy rankas 81/81 i N(j) och 81/81 i flat-τ** — SVB-scenariot genererades inte av ensemblen; dess rankingposition påverkas inte av att toppositionerna upptas av fragment.
  - **best_match CosSim = 0,387** (under θ_match=0,55) — cosmärdesberäkning mot SVB-target är oberoende av N(j)-listan.
  - **D = 0,724 / inter-modell-diversitet = 0,761** — diversitetsmått beräknade på embedding-avstånd mellan scenarios, inte N(j)-ordning.
  - **Relativ corpus-novelty = 0,9958** — jämförelse SVB-target mot corpus-chunks, oberoende av N(j)-listan.
  - **D-026:s kärnutfall (negativt backtest mot C2)** — ensemblen slog 0/3 baselines på SVB-proxy-ranking; detta utfall kvarstår oförändrat oavsett om toppositionerna är fragment eller scenarier.
  - **Kohortasymmetrin Claude vs GPT-4o** (31,6 vs 5,9 sc/agent) — detta är ett faktum om parsningsutfallet, inte om N(j)-rankingen, och bekräftar nu behovet av fixen.

- **Förkastade alternativ**:
  - *Alternativ B (post-split header-filter)* — lägger ett filter efter `\n\n`-spliten som kasserar fragment med < 8 ord och rubrikmarkering. Lapar symptomet men lämnar grundsplitten kvar; missar blandtyps-fragment (type 3) som startar med `### Core Mechanism\n[text]`. Avvisat.
  - *Att inte ogiltigförklara resultaten* — låter ρ=0,286, temperaturanalysen och top-N(j)-sammansättningen citeras som om de vore rena. Pre-registreringsdisciplinen förbjuder retroaktiv framing; om dessa siffror används i PoC-rapporten utan flaggning är de missvisande.
  - *Implementera fixen omedelbart i denna session* — sessionsregeln är inga kodändringar; fixen kräver dessutom testning mot full rådata (alla 29 Claude-agenter, alla 5 GPT-4o-format) och en ny scorer/backtester-körning. Avvisat.

- **Påverkar moduler**: `agents/runner.py` (`_parse_scenarios`, rad 290–328), `data/raw/` (omparsning krävs — råtexten i ensemble_run_20260618T221408Z.json räcker, ingen ny API-körning), samtliga nedströmsmoduler (`processing/deduplicator.py`, `processing/scorer.py`, `validation/backtester.py`, `viz/dashboard.py`), PoC-rapport (backtestsektion, temperaturanalys, ogiltigförklarade siffror)
- **Beslutat av**: Projektägare + AI-kollaboratör