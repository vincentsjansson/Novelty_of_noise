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

  **Tillägg (2026-06-22):** Täckningskoll Steg 1 (omparsningssession). GPT-4o, D-027:s specifika buggklass (header skild från kropp via `\n\n`-fallback): 0/171 enheter — bekräftat, "berörs inte" gäller för DENNA buggklass. Separat, pre-existerande buggklass identifierad och INTE täckt av ovanstående påstående: preamble-läckage, 18/171 enheter (10,5%) — en introduktionsmening (20–47 ord) felaktigt inkluderad som scenario-enhet 0, eftersom parsarens längdvillkor (`len(p.split()) < 10`) endast filtrerar korta fragment, inte långa preambles. Loggas som D-028b; åtgärdas i Steg 2 av omparsningssessionen, samma körning som D-027 Alt A.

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
-----
## D-028 — FÖRSLAG (EJ FATTAT): A/B-prompt-test — konkreta incidenter vs. kategoriframing

- **Datum**: TBD (fastställs efter A/B-körningen)
- **Kategori**: Metod
- **Status**: FÖRSLAG — EJ FATTAT. Fastställs efter att A/B-körningen visat empirisk skillnad. TEST_PROMPT i config.py (D-014) ändras INTE förrän beslutet är fattat och loggat. Trösklarna märkta `[LÅS FÖRE KÖRNING]` ska sättas och låsas innan körningen startar — annars är jämförelsen efterhandsanpassad och bryter pre-registreringen.

- **Fråga**: TEST_PROMPT:s ordval ("cascading, systemic, or cross-domain risks") *korresponderar* med modellens sektionsrubriker i råoutput ("Cascade Pathway", "Cross-Domain Impact", "Why Standard Frameworks Miss This"). Korrespondensen är lexikal för "cascading"→"Cascade Pathway", "cross-domain"→"Cross-Domain Impact" och för villkorssatsen "would not appear in standard…"→"Why Standard Frameworks Miss This". För "systemic"→"Core Mechanism" är kopplingen en tolkningsbro (systemisk risk → mekanismförklaring), inte ett ordagrant eko, och behandlas som svagare bevis. **Korrespondens är inte kausalitet** — att rubrikerna liknar promptens ord visar inte att orden *orsakar* rubrikerna. Bidrar prompten till meta-tunga, kategoriska (snarare än konkreta) outputs oberoende av parsningsfelet (D-027), och ska den bytas inför nästa omgång?

- **Hypotes som testas i A/B**: ALT_PROMPT (processinstruktion + explicit "without headings"-direktiv) ger fler konkreta scenarier (typ 1 per Uppgift A-klassificeringen) och färre strukturfragment (typ 2) än TEST_PROMPT, mätt under den fixade parsern (D-027).

- **Tolkningsgräns / confounder (deklareras FÖRE körning)**: ALT_PROMPT skiljer sig från TEST_PROMPT på fyra dimensioner samtidigt:
  1. Framing: "risk scenarios" (kategori) → "concrete incidents" (instans)
  2. Tillagt formatdirektiv: "without headings or bullet points" (fanns ej i TEST_PROMPT)
  3. Innehållsdirektiv: kategoritermer ("cascading/systemic/cross-domain") → processinstruktion ("triggering event → failure chain → first failure")
  4. Ramverksreferens: namngiven ("ISO 22301 guidelines or WEF risk reports") → generisk ("standard business continuity planning processes")

  A/B:t är därför ett **paket-test, inte en enkelvariabel-ablation**. Det medvetna valet (kvotkostnad: 58 anrop/arm) är att inte isolera dimensionerna.
  - Designen KAN stödja: *"ALT_PROMPT ger renare och mer konkret output än TEST_PROMPT."*
  - Designen KAN INTE stödja: *"ordvalsekot (dimension 4) orsakade meta-texten."* Det kräver en isolerad enkelvariabel-körning. Det starkare kausala påståendet får **inte** skrivas ut i PoC-rapporten på denna körnings grund — det ska anges som confounder/öppen fråga.

- **Framgångskriterier**:

  *Primära — konkrethet (det A/B:t designades för):*
  - Strukturfragment (typ 2) sjunker **≥ 50%** i ALT-armen relativt TEST-armen. (OBS: baslinjen 19,4% gäller den *trasiga* parsern; jämförelsen ska göras under fixad parser i båda armarna — se Förkrav.)
  - **≥ 80%** av parsade enheter i ALT-armen är typ-1-scenarier (konkret incident med utlösare + kedja), inte rubrik-/mekanismblock.

  *Guard — icke-regression på produkten (får INTE offras för renhet):*
  - Intra-ensemble-diversitet D i ALT-armen får inte falla väsentligt under TEST-armen. Tröskel: **ΔD ≥ [LÅS FÖRE KÖRNING]** (förslag: relatera till observerad intra-ensemble-spridning σ = 0,170 från denna körning, t.ex. ΔD ≥ −0,05 ≈ −0,3σ; det exakta värdet sätts från Fas 0:s D(τ)-karaktärisering, **intuiteras inte** — cosine-avstånd i MiniLM:s komprimerade rum är inte portabla från magkänsla).
  - AnomalyScore-fördelningen över rankade scenarier i ALT-armen får inte vara väsentligt lägre/snävare än TEST-armen. Rapportera **median + IQR** i båda armarna; "väsentligt" konkretiseras som **[LÅS FÖRE KÖRNING]**.

  *Motivering för guarden:* ALT_PROMPT:s processinstruktion ("triggering event → step-by-step failure chain → which function fails first") styr mot **linjära kausalkedjor**. Den novelty systemet säljer sitter ofta i den oväntade *kombinationen* (bisociation, Koestler), inte i en ren orsakskedja. En prompt kan därför vinna på konkrethet och samtidigt trycka bort de kombinatoriskt nya fallen. Konkrethet utan novelty är inte produkten — därför mäts D och AnomalyScore i båda armarna, inte bara fragment/typ-1.

- **Beslutsregel** (tre utfall):
  1. **BYT** (TEST_PROMPT → ALT_PROMPT): om de primära kriterierna är uppfyllda (fragment −≥50%, typ-1 ≥80%) **OCH** guarden hålls (ΔD och AnomalyScore-fördelning inom låsta gränser). Logga som D-028 BESLUT med ny run-id; bytet i config.py görs i **samma commit** som loggraden.
  2. **BEHÅLL** (parsningsfixen räcker): om de primära kriterierna är marginella eller ej uppfyllda. Parsningsfixen (D-027) bär konkrethetsförbättringen; TEST_PROMPT behålls. Logga som D-028 BESLUT "ej byta".
  3. **BLOCKERAT BYTE** (renare men sämre produkt): om de primära kriterierna är uppfyllda **MEN** guarden bryts (ALT sänker D eller AnomalyScore väsentligt). TEST_PROMPT behålls trots renare output. Detta utfall dokumenteras explicit — det är hela poängen med guarden: en renare prompt som krymper scenariorymden är en **regression, inte en förbättring**. Logga som D-028 BESLUT "blockerat — renhet vs novelty-tradeoff".

- **Förkrav innan A/B:ts siffror får tolkas**:
  - **GPT-4o-täckningskollen** (omparsningssessionens Steg 1) MÅSTE vara körd och ren först. Annars är TEST-armens "rena" baslinje asymmetriskt smutsig (ren Claude, fragmenterad GPT-4o) och fragment-jämförelsen meningslös.
  - **ALT_PROMPT:s egen parser-täckning verifieras på faktisk ALT-output** innan siffrorna litas på. "Without headings" tar bort `## Scenario N:`-markören. Numreras incidenterna fångar den numrerade primärspliten dem; annars faller de till `\n\n`-fallbacken — korrekt endast om varje incident verkligen är *en* paragraf. Skriver modellen flera paragrafer per incident fragmenterar `\n\n` igen (nu på paragrafstycken i stället för rubriker) — samma buggklass som Uppgift A i ny förklädnad. Mät korrekt avgränsning av 5 incidenter per agent före A/B-tolkning.

- **Förkastade alternativ**:
  - *Byta TEST_PROMPT tyst utan A/B* — förbjudet per pre-registreringsdisciplinen.
  - *Behålla TEST_PROMPT utan att ens testa* — missar informationen om prompt-effekten är real.
  - *Skriva ut "ordvalsekot orsakade meta-texten" som kausalt fynd på paket-testets grund* — confoundat (se Tolkningsgräns); kräver enkelvariabel-ablation.
  - *Bedöma A/B enbart på konkrethet (fragment/typ-1) utan diversitets-/novelty-guard* — optimerar mot renhet och kan dölja en novelty-regression; avvisat.

- **Påverkar moduler**: config.py (TEST_PROMPT, D-014), data/raw/ (ny körning), agents/runner.py (parser-täckning för ALT-format), processing/scorer.py, processing/diversity.py, validation/backtester.py, PoC-rapport (A/B-sektion + tolkningsgräns/confounder-notering)
- **Beslutat av**: TBD efter A/B-körning
-----
## D-028b — Fix: preamble-läckage i GPT-4o-parsning (separat från D-027)

- **Datum**: 2026-06-22
- **Kategori**: Infrastruktur
- **Fråga**: Steg 1 (omparsningssessionen 2026-06-22) identifierade att `_parse_scenarios` felaktigt inkluderar GPT-4o-agenters introduktionsmening som scenario-enhet 0. Orsak: längdvillkoret `len(p.split()) < 10` filtrerar endast korta fragment — introduktionsmeningarna (23–47 ord) passerar och inkluderas. 18/171 enheter (10,5%) påverkade i originaldata. Buggklassen är separat från D-027:s header-body-fragmentering (Claude-specifik): här är det positional text *före* den numrerade listan (GPT-4o-specifik).
- **Valt alternativ**: Ändra preamble-droplogiken i `_split_by_numbered_list` (ny hjälpfunktion, separerad från D-027 Alt A:s `_split_by_section_headers`): drop enhet 0 om den INTE startar med en numrerad listmarkör, oavsett ordlängd. Fixen är positionell, inte längdbaserad — text före `1.` är alltid preamble. Implementerat i `agents/runner.py` i samma patch som D-027 Alt A, i tydligt avgränsad hjälpfunktion (`_split_by_numbered_list`).
- **Utfall**: 18/171 preambles → 0/272 efter fix. 0% preamble-läckage bekräftat på alla 29 GPT-4o-agenter.
- **Förkastade alternativ**: Höja längdtröskeln generellt (riskerar att filtrera korta, legitima scenarier — adresserar symptomet, inte mekanismen).
- **Motivering**: Buggen är positionell (text FÖRE listan), inte längdrelaterad — fixen ska matcha mekanismen, inte symptomet. Ingen ny scoring-körning krävs enbart för D-028b; preamble-enheter dedupades bort ändå (de är semantiskt lika och filteras av COUNT_FLOOR), men deras borttagning rensar N(j)-underlagets täljare/nämnare och minskar brus.
- **Kvarvarande notering**: 1/272 enheter är fortfarande ett fragment: `"## Scenario 5: Infrastructure Temporal Desynchronization"` (auditors_0_anthropic, token_count=2104, max_tokens=2048 — trunkerat). Det är ett datakvalitetsproblem (max_tokens), inte ett parserfel. Parsern returnerar korrekt exakt det som genererades.
- **Påverkar moduler**: `agents/runner.py` (`_split_by_numbered_list`, `_parse_scenarios`), `data/raw/ensemble_run_20260618T221408Z_reparsed.json`
- **Beslutat av**: Projektägare + AI-kollaboratör
-----
## D-028c — Trunkering: Claude output-kapad vid max_tokens=2048 (alla 29 agenter)

- **Datum**: 2026-06-22
- **Kategori**: Metod / Datakvalitet
- **Fråga**: K3–K4 (omparsningssessionen) visade att `token_count=2104` är konstant för samtliga 29 Claude-agenter. Fältet lagrar `msg.usage.input_tokens + msg.usage.output_tokens` (faktisk förbrukning, ej budget). 2104 = 56 prompt + **2048 output** → alla 29 Claude-agenter genererade exakt 2048 outputtokens = alla träffade `max_tokens=2048`-taket. `stop_reason` sparades ej i runner.py (GREN B — oåterkalleligt för denna körning). GPT-4o: variabla token_count (ex. 647 för auditors_0_openai) → GPT-4o är INTE vid taket. Vad innebär detta för resultaten?

### Fynd

**(a) Modellasymmetri (GREN B-proxy):**

Sann facit (stop_reason) saknas. Bästa proxy:
- Trunkerad: `## Scenario N:`-markeringar < 5 i raw_output, ELLER 5 markeringar men sista scenariots kropp < 15 ord
- Utfall per kohort (undre gräns — inte facit, men sannolik underskattning):

  | Kohort | Agenter | Proxy-trunkerade | Andel |
  |--------|---------|-----------------|-------|
  | Auditors (τ=0.2) | 8 | 7 | 87,5% |
  | Innovators (τ=0.7) | 13 | 7 | 53,8% |
  | Chaos Pilots (τ=0.9/1.3) | 8 | 4 | 50,0% |
  | **Totalt** | **29** | **18** | **62,1%** |

  **De facto-trunkering: 29/29, inte "sannolikt".** Alla 29 Claude-agenter förbrukade exakt 2048 output-tokens. En completion som avslutas naturligt (`end_turn`) landar i praktiken aldrig på exakt budget-taket; att 29 oberoende completions alla gör det är oförenligt med naturlig avslutning. Token-identiteten ger samma slutsats som `stop_reason` hade gett, via en annan väg — den saknade etiketten är inte längre avgörande. Proxy-tabellen ovan (87,5 / 53,8 / 50 %) mäter endast **rubrik-trunkering** (var femte `## Scenario`-rubriken aldrig skrevs) och är en undre gräns på rubriknivå — INTE completion-trunkering. 62,1 % får därför inte läsas som "37,9 % var kompletta"; completion-trunkeringen är 29/29. De 11 agenter som hann skriva alla fem rubrikerna avslutade ändå inom 2048 tokens och är inte bekräftade kompletta.

- GPT-4o: variabla token_count, bekräftat ej vid taket. Modellasymmetrin är ren: Claude kapad, GPT-4o klar.
- Corpus/SVB-måtten (best_match CosSim = 0,387, relativ corpus-novelty = 0,9958) är **opåverkade** — de mäter SVB mot corpus, oberoende av genererade scenarier.

**K5 (ord/scenario per kohort, reparsad data):**
Auditors 288 > Chaos 284 > Innovators 269 ord/scenario. K3:s mekanism (auditor-struktur är token-tung: ASCII-diagram, tabeller, nästlade listor) är **riktningsmässigt bekräftad** — auditors ligger högst. Men spännvidden är liten: 288 vs 284 är fyra ord, och den skillnaden bär inte ensam trunkeringsgapet 87,5 % (auditors) vs 50 % (chaos). Ord/scenario förklarar riktningen men inte hela gapet — en andra faktor måste finnas (fler scenario-ansatser, längre preamble, eller annan token-konsumtion före Scenario 5) och är ännu inte identifierad. Mekanismen skrivs INTE som fullständig förklaring av trunkeringssnedheten.

**(b) φ-riktning och rankingkänslighet:**

Trunkeringen innebär att c_aud är systematiskt underestimerat: auditor-agenter saknar en "röst" (Scenario 5) som de aldrig genererade. Vi vet inte om de kapade scenarierna hade matchat befintliga kluster eller öppnat nya. Effekt på φ(j) = (c_chaos − c_aud) / (c_total + ε): uppåtpress för scenarier som chaos genererade men auditor-Scenario-5:an eventuellt också hade gjort.

**K6-diagnostik (rate-normaliserad φ, INGA formeländringar):**
- φ_norm(j) = c_chaos(j)/N_chaos_total − c_aud(j)/N_aud_total, där N_aud=74, N_chaos=75
- Top-20 överlapp φ_raw vs φ_norm: **16/20** (4 byter in/ut ur listan)
- Störst skift: "Regulatory Simultaneity Shock" (c=30, aud=8, cha=8) rank 6→12; "Talent Topology Failure" (c=13, aud=2, cha=6) rank 5→1
- Slutsats: måttlig känslighet — top-20-överlappet (16/20) håller i stort, MEN känsligheten är **koncentrerad till toppen**, inte svansen: ett av de fyra skiften är "Talent Topology Failure" som hoppar rank 5→1 under rate-normalisering. Att förstaplatsen — det som skulle rapporteras som systemets mest novela fynd — är confounder-känslig är värre än om de fyra skiftena låg på plats 15–20. Rankingeffekten är inte negligerbar; den träffar specifikt det man faktiskt skulle lyfta fram.

**(c) Demotering av Steg 3-resultaten:**

Steg 3:s post-fix ρ(N(j), AnomalyScore) är en korrelation mellan ett trunkerings-biasat N(j) och ett rent AnomalyScore. Biaset kan dämpa ρ. Ett svagt ρ kan **INTE** rent läsas som "N(j) spårar inte novelty" — det kan lika gärna spegla att auditorernas underrepresentation förskjuter φ och därmed N(j)-rankingen. Steg 3 är ett **parse-delta** (mäter D-027-fördelen) och en **provisorisk signal**, inte ett definitivt detektionssvar på D-010-hypotesen.

**(d) Åtgärd — nästa kvotspend:**

Ren omkörning med `max_tokens=8192` (output-tokens billiga jämfört med ren data) krävs för det definitiva detektionskallet. Runner.py ska dessutom spara `msg.stop_reason` (Anthropic) och `resp.choices[0].finish_reason` (OpenAI) som ett nytt fält i resultatdictarna — annars upprepar nästa körning GREN B. Körningen får en ny run-id och en egen D-post. Ingen av dessa åtgärder ingår i omparsningssessionen.

- **Förkastade alternativ**:
  - *Ignorera trunkeringen och rapportera Steg 3:s ρ som finalt detektionssvar* — undanhåller confoundern från läsaren, bryter pre-registreringsdisciplinen.
  - *Rekonstruera stop_reason från token_count* — oåterkalleligt omöjligt; token_count=2104 är faktisk förbrukning, inte en proxy för completion-typ utan stop_reason-fältet.

- **Påverkar moduler**: `agents/runner.py` (stop_reason ska sparas i framtida körning, `max_tokens` höjs), `data/raw/` (ny körning krävs), PoC-rapport (trunkerings-confounder ska deklareras i backtestsektion och temperaturanalys)
- **Beslutat av**: Projektägare + AI-kollaboratör
-----
## D-029 — Omparsningsutfall: ren rescoring på reparsad data (Steg 3)

- **Datum**: 2026-06-23
- **Kategori**: Metod / Resultat
- **Fråga**: Efter parsningsfixen (D-027 Alt A + preamble-fix D-028b), hur skiljer sig de tidigare ogiltigförklarade måtten (ρ, top-N(j), flat-τ) på reparsad data jämfört med den förorenade körningen? OBS: denna körning är reparsad men INTE truncation-fixad — max_tokens=2048-confoundern (D-028c, de facto 29/29 Claude-trunkering) är fortfarande aktiv i underlaget. Detta är ett mellanresultat, inte det definitiva detektionssvaret på D-010.

### Invariantkontroll

**Nivå 1 — HÅRDA invarianter (identiska, som krävt):**

| Mått | Original | Reparsad | Status |
|---|---|---|---|
| best_match CosSim (SVB mot korpus) | 0,3869 | 0,3869 | ✓ IDENTISK |
| Relativ corpus-novelty | 0,9958 | 0,9958 | ✓ IDENTISK |

Båda mäter SVB-target mot korpusen, oberoende av genererade scenarier. Att de inte rört sig bekräftar: inga nya buggar introducerade av parsningsfixen.

**Nivå 2 — mjuka invarianter (förväntade röra sig, rörde sig som väntat):**

| Mått | Original | Reparsad | Delta |
|---|---|---|---|
| D (overall diversity) | 0,724 | 0,639 | −0,085 |
| Inter-modell diversitet | 0,761 | 0,692 | −0,069 |
| Rankade scenarios (COUNT_FLOOR≥2) | 81 | 27 | −54 |
| SVB-rank (N(j)) | 81/81 | 27/27 | sist i båda |
| SVB-rank (AnomalyScore) | 80/81 | 27/27 | nära sist → sist |
| Baselines slagna | 0/3 | 0/3 | oförändrat |

Inget Nivå-2-mått hoppar till orimligt värde (D väl under 0,95; SVB konsekvent sist/nära sist).

**Möjlig förklaring till 81→27-krympningen** (utöver väntad effekt av fragment-konsolidering): boilerplate-fraser delade mellan agenter (t.ex. gemensamma rubriketiketter som "**Cascading Effects**:") kan ha inflaterat cross-agent cosine-similarity i den förorenade datan, vilket drog fler kluster över dedup-tröskeln (δ=0,70) än genuint innehållsöverlapp motiverar. Ren, fullständig scenariotext är mindre benägen att spuriöst sam-klustra. Detta är en hypotes, inte mätt i denna session — om den stämmer är det ytterligare indirekt stöd för D-027:s grundfynd (φ belönade formatering, inte semantik), men det är inte verifierat här.

### Spearman ρ(N(j), AnomalyScore) — PROVISORISK, OKRAFTFULL

| Körning | ρ | p | N rankade |
|---|---|---|---|
| Original (förorenad) | 0,2859 | 0,0097 | 81 |
| Reparsad | 0,2283 | 0,252 | 27 |

ρ sjönk och förlorade signifikans. **N=27 är sannolikt den dominerande faktorn**, inte enbart en svagare sann korrelation: vid N=27 krävs ρ≥0,38 för p<0,05, och 95%-konfidensintervallet kring ρ=0,228 sträcker sig ungefär **(−0,17, 0,56)** — ett intervall som täcker allt från en svagt negativ till en moderat positiv korrelation. **Detta test är okraftfullt, inte bara "svagt positivt"** — det kan för närvarande inte skilja mellan "N(j) spårar AnomalyScore hyfsat väl" och "N(j) spårar inte AnomalyScore alls". Truncation-bias (D-028c) tillkommer ovanpå detta som ytterligare brus i N(j)-sidan av korrelationen. Båda ρ-värdena (original och reparsad) är **provisoriska** — det definitiva detektionssvaret på D-010 kräver en ren körning med höjt max_tokens (förslag 8192) och sparad stop_reason/finish_reason.

### Top-10 N(j) — PROVISORISK

| Rk | N(j) | AnoSc | c_tot | c_aud | c_cha | c_inn | Scenario |
|---|---|---|---|---|---|---|---|
| 1 | 0,5705 | 0,5103 | 13 | 2 | 6 | 5 | Talent Topology Failure |
| 2 | 0,4955 | 0,4245 | 6 | 0 | 2 | 4 | Trusted Third-Party Behavioral Drift |
| 3 | 0,4941 | 0,4140 | 4 | 1 | 3 | 0 | Synthetic Trust Infrastructure Failure |
| 4 | 0,3471 | 0,4495 | 2 | 0 | 1 | 1 | Augmented Reality Dependency Breakdown |
| 5 | 0,3471 | 0,3710 | 2 | 0 | 1 | 1 | Cognitive Infrastructure Degradation via AI Dependency |
| 6 | 0,3054 | 0,3888 | 30 | 8 | 8 | 14 | Regulatory Simultaneity Shock |
| 7 | 0,3048 | 0,5037 | 21 | 5 | 5 | 11 | Trust Infrastructure Erosion |
| 8 | 0,2371 | 0,3313 | 26 | 8 | 6 | 12 | Quantum Computing Disruption |
| 9 | 0,2316 | 0,3693 | 5 | 1 | 1 | 3 | Synthetic Media Manipulation |
| 10 | 0,1499 | 0,3989 | 2 | 1 | 1 | 0 | Global Digital Identity Collapse |

Alla 10 är konkreta scenarios — inga fragment, ingen preamble. Top-10 av 27 rankade (37%), inte top-10 av 81 (12%) som i originalkörningen — selektiviteten skiljer sig mellan körningarna och får inte jämföras som om urvalsstorleken vore samma.

**Rank 1 ("Talent Topology Failure", c_aud=2, c_cha=6) är INTE en ny, oberoende upptäckt.** Det är exakt det scenario K6-diagnostiken (D-028c) flaggade som confounder-känsligt — det hoppade 5→1 under rate-normaliserad φ_norm specifikt eftersom truncation systematiskt underskattar c_aud. Att det nu landar på rank 1 i produktionsrankningen är den förutsedda biasen som manifesterar, inte en bekräftelse av att scenariot är genuint starkast. Detta ska INTE rapporteras nedströms (PoC-rapport, pitch-material) som "systemets topprankade fynd" utan denna kvalifikation.

SVB best-match ("AI-Driven Market Manipulation"): rank 27/27 i reparsad körning (var 81/81 i original), N(j)≈0,0018 och AnomalyScore=0,286 oförändrat i båda — scenariot självt är identiskt, bara listans totallängd krympte.

### Flat-τ-ablation — KORRIGERAD efter kodgranskning

**Ursprunglig Steg 3-rapport innehöll en sammanblandning, korrigerad här:** påståendet "flat-τ sätter φ=0 → rangordning = ren AnomalyScore-ranking" är arkitekturellt fel. Verifierat i `validation/baselines.py:228-230`:

```
N_flat(j) = (1−P(j)) · σ(−β) · c/(c+k)
```

— en count-baserad kvantitet. AnomalyScore (`1 − max CosSim(e_j, corpus)`) förekommer inte i detta uttryck och är en helt oberoende beräkning.

**Vad 16/20-talet faktiskt mäter** (verifierat i `analysis/steg3_top10.py:57-60`): överlapp mellan top-20 **produktions-N(j)** (med φ aktiv) och top-20 **AnomalyScore** — INTE flat-τ vs AnomalyScore. Detta är konsistent med ρ=0,2283 ovan (samma jämförelse, som rankkorrelation snarare än set-överlapp), beräknat i `validation/proxy_bundle.py:144-146`.

**Den faktiska flat-τ-jämförelsen (ρ(flat-τ N(j), produktions-N(j)), top-20-överlapp mellan de två) har INTE beräknats i denna session.**

**Varning om 16/20-statistikens informationsvärde:** vid N=27 är top-20 = 74% av hela listan. Detta GARANTERAR matematiskt ett överlapp på minst 13/20 mellan VILKA TVÅ rankningar som helst, oavsett samband (|A∩B| ≥ |A|+|B|−N = 20+20−27 = 13). Förväntat överlapp för två helt oberoende slumppermutationer: k²/N = 400/27 ≈ 14,8/20. Det observerade 16/20 ligger nära slumpförväntan. **Denna statistik är vid denna liststorlek nästan icke-informativ och ska INTE citeras som stöd för eller mot ett samband mellan N(j) och AnomalyScore.** Den var meningsfull vid N=81 (top-20=25% av listan); vid N=27 är den näst intill tautologisk. Det relevanta måttet är ρ=0,228 (p=0,252) ovan, och det är i sig okraftfullt.

### Sammanfattande tolkning (INGEN tolkning bortom detta)

- Parsningsfixen i sig introducerar inga nya buggar (hårda invarianter håller).
- ρ kan inte för närvarande särskilja "N(j) spårar AnomalyScore" från "N(j) spårar inte AnomalyScore" — testet är okraftfullt vid N=27, inte definitivt negativt.
- Truncation (D-028c) är fortfarande ett aktivt brus i detta underlag och har inte isolerats från parsningseffekten i denna körning.
- Top-20-överlappsstatistiken (16/20) är vid denna liststorlek nära sin matematiska golvgräns och tillför ingen ytterligare evidens utöver ρ.
- **Det definitiva svaret på D-010 väntar på en ren körning**: höjt max_tokens (förslag 8192), sparad stop_reason/finish_reason, ny run-id, egen D-post.

- **Förkastade alternativ**:
  - *Tolka ρ=0,228 som bekräftelse av D-026:s ursprungliga negativa fynd* — felaktigt; testet är okraftfullt vid denna N, inte bekräftande negativt.
  - *Rapportera 16/20-överlappet som stöd för samband mellan N(j) och AnomalyScore* — statistiken ligger nära sin slumpbaslinje vid N=27 och tillför inget utöver ρ.
  - *Rapportera rank 1 (Talent Topology Failure) som systemets starkaste oberoende fynd utan confounder-kvalifikation* — det är den förutsedda biasen (D-028c/K6) som manifesterar, inte en ny observation.

- **Påverkar moduler**: `validation/proxy_bundle.py`, `validation/baselines.py`, `analysis/steg3_top10.py` (dokumentationskommentar om vad 16/20 mäter bör läggas till i koden), PoC-rapport (backtestsektion — ρ ska presenteras med konfidensintervall, inte punktestimat)
- **Beslutat av**: Projektägare + AI-kollaboratör
-----
## D-030 — Korpusfri novelty: pre-registrering + byggspec (V1 resample-instabilitet + V2 självöverraskning)

- **Datum**: 2026-06-27
- **Kategori**: Metod / Pre-registrering
- **Fråga**: Kan novelty mätas KORPUS-FRITT i AI-domänen? D-026/D-029/D-031 visade att ensemble-rarity N(j) inte tillförlitligt spårar corpus-novelty (ρ ≈ 0,18, tre oberoende mätningar). N(j) retirerades (D-032). Finns det andra, korpus-fria signaler som spårar corpus-novelty bättre?
- **Valt alternativ**: Testa två korpus-fria signaler via pre-registrerad design. Syftet är att **lära om det går**, inte att rädda novelty. Varje utfall (inkl. "går inte") är ett giltigt fynd så länge designen är pre-registrerad och resultaten rapporteras ärligt.
  - **V1 (H-I, resample-instabilitet):** Scenarier som modellen sällan återskapar vid upprepade körningar av samma prompt har högre AnomalyScore (corpus-avstånd) än scenarier modellen återskapar stabilt.
  - **V2 (H-S, självöverraskning/perplexitet):** Scenarier som en separat lokal kausal LM (GPT-2-medium, primär; TinyLlama-1.1B-base, fallback) tilldelar hög perplexitet har högre AnomalyScore än scenarier den finner förväntade. Mätt på varje scenario som fristående yttrande (utan föregående kontext) — medvetet designval med dokumenterad längd-confounder (se §6 nedan).
- **Förkastade alternativ**: Fortsätta justera N(j)-parametrar — förbjudet (D-021/D-032). Ingen ny körning av befintlig ensemble-design utan att svara på det grundläggande metodfyndet om N(j).
- **Motivering**: D-032:s metodfynd är en öppen fråga: beror N(j):s svaghet på att det spårar fel sak (frekvens, inte semantisk distans till korpusen), eller på att korpus-fri novelty-mätning strukturellt inte fungerar? D-030 avgör det.
- **Lokal LM**: GPT-2-medium (345M, McAfee 2019, WebText, MIT-licens) som primär. TinyLlama-1.1B-base som pre-registrerad fallback om Layer 1 ankarseparation faller. Aktiveras av: MUNDANE-max ≥ NOVEL-median på ankardata.
- **Låsta parametrar**: R=20 draws/cell · celler=GPT-4o×{τ=0.2, τ=0.9} · embedding=all-MiniLM-L6-v2 · korrelation=Spearman+95%-CI · ankarfil=data/anchors_novelty_calibration.json (committad och låst) · ingen dedup/COUNT_FLOOR · max_tokens=8192 · spara stop_reason
- **Påverkar moduler**: `analysis/resample_runner.py` (NY), `analysis/surprise_tool.py` (NY), `analysis/instability_tool.py` (NY), `analysis/novelty_tools_analysis.py` (NY), `data/anchors_novelty_calibration.json` (NY, låst), `config.py`
- **Beslutat av**: Projektägare + AI-kollaboratör

> Pre-registreringens fullständiga spec (konceptuell ram, hypoteser, valideringsramverk, utfallsmatris, STOPPA-grindar) följer nedan. Spec-innehållet är normativt och oföränderligt efter commit.

-----

## 1. Konceptuell ram — läs detta först, det avgör hur resultaten får tolkas

Novelty är inte en inneboende egenskap; den är alltid relativ till en referens (din egen formulering:
utan referens finns ingen novelty, bara skapande). "Korpus-fri" betyder därför inte "referens-fri" —
det betyder att **referensen flyttas från dina 10 dokument till en modells träningsdistribution.**
Båda verktygen mäter "ovanligt för en modell", inte "ovanligt i världen".

Tre varningar som ska stå i D-030 och bäras genom hela tolkningen:

1. **Delad härkomst.** LLM:er och din korpus formades båda av överlappande mänsklig text om risk.
   "Ovanligt för modellen" och "ovanligt i korpusen" är därför inte oberoende — en eventuell
   korrelation är delvis bara denna gemensamma härkomst, inte att signalen "fångar" novelty.
2. **Konfabulering ≈ novelty.** Från modellens sida ser "tunt territorium jag improviserar i" likadant
   ut oavsett om outputen är genuint ny eller nonsens. Signaturen för novelty och signaturen för
   bullshit är samma signatur. Ett verktyg som flaggar högt kan inte i sig avgöra vilket. Detta
   testas explicit med en nonsens-kontroll (se ankarkalibrering).
3. **Verktyg 1 överlappar delvis N(j).** Instabilitet (kontinuerligt återkomst-mått) är besläktat med
   frekvenstermen (1−P) som redan finns i N(j) och som föll svagt. Om V1 faller av samma skäl är det
   konvergerande evidens, inte ett nytt oberoende misslyckande — deklareras.

-----

## 2. Två hypoteser

- **H-I (instabilitet):** Scenarier som modellen sällan återskapar när samma prompt körs om (hög
  resample-instabilitet) har högre AnomalyScore (corpus-avstånd) än scenarier modellen återskapar stabilt.
- **H-S (självöverraskning):** Scenarier som en fast referens-LM tilldelar låg sannolikhet (hög
  perplexitet) har högre AnomalyScore än scenarier den finner förväntade.

Båda prövas som rangkorrelation mot AnomalyScore, med pre-registrerad tolkningstabell (§7).

-----

## 3. Låsta gemensamma konventioner (sätts före körning)

- Embedding: `all-MiniLM-L6-v2` (samma som hela projektet — ingen ny embeddingmodell).
- Korrelationsmått: **Spearman ρ**, rapporteras ALLTID med 95 %-CI och N (D-029-lärdomen: tolka inte
  ett punktestimat utan CI; ett brett CI = okraftfullt, inte negativt).
- **Ingen dedup** appliceras före instabilitetsberäkning (V1) — dedup raderar exakt de återkomster som
  ÄR stabilitetssignalen. Kör V1 på den parsade men o-deduplicerade scenariomängden.
- **Ingen COUNT_FLOOR-filtrering** för dessa analyser — använd full scenariomängd för maximal N.
- `max_tokens=8192` och spara `stop_reason`/`finish_reason` i ALLA anrop (upprepa inte D-028c).
- N(j)-formeln, TEST_PROMPT (D-014), τ-låsen (D-019) och korpusen rörs INTE.

-----

## 4. Dedikerad resample-körning (gemensam datagenerering för båda verktygen)

En enda körning matar både V1 och V2.

- **Prompt:** den låsta TEST_PROMPT (D-014). En prompt, oförändrad.
- **R (resamples per cell):** **20** (låst).
- **Celler (default):** GPT-4o × {τ=0.2, τ=0.9} → 2 celler × 20 = **40 anrop**. (Valfri utökning:
  lägg Claude × samma τ för en andra modell → +40. Börja med GPT-4o; Claude är utökning, inte krav.)
- Två temperaturer krävs för V1:s konstruktvaliditetstest (temperatur-monotonicitet, §7).
- Generera med `logprobs=True` om du vill ha generator-modellens egna logprobs som BONUS-data — men
  V2:s primära instrument är en separat lokal LM (§6), så detta är inte ett krav.
- **Grind direkt efter körning:** rapportera `finish_reason`-fördelning. Alla ska vara `stop`/`end_turn`.
  Om någon är `length` → STOPPA, höj max_tokens, kör om cellen. Ingen trunkering tolereras.

Kvot totalt: ~40 anrop (default) eller ~80 (med Claude). Lokal LM och embeddings är gratis.

-----

## 5. Verktyg 1 — Resample-instabilitet

**Mekanism:** stabil kunskap → modellen landar på liknande scenarier varje gång → låg instabilitet.
Tunt territorium → modellen improviserar olika varje gång → hög instabilitet.

**Exakt mått (per scenario j i en cell):**
1. Parsa alla R körningars output i cellen → scenariomängd; embedda alla (MiniLM).
2. `reproducibility(j) = max cosine(e_j, e_k)` över alla k från en ANNAN draw (annan resample) i samma cell.
3. `instability(j) = 1 − reproducibility(j)`. Hög = ingen annan draw producerade något liknande.

**Inputs:** den dedikerade körningens parsade scenarier, per cell. **Återanvänder:** embeddern och
diversitetens parvisa-avstånds-kod (`analysis/diversity.py`).

**Outputs:** per-scenario `instability`-värde; fördelning per cell; korrelation mot AnomalyScore (§7).

**Confounders att deklarera:** (a) celler vid olika τ — instabilitet och temperatur är mekaniskt
kopplade (det är poängen i monotonicitetstestet, men pooling över τ för korrelationen måste notera det);
(b) överlapp med N(j):s (1−P)-term (§1.3).

-----

## 6. Verktyg 2 — Självöverraskning (perplexitet)

**Instrument (låst):** en fast, lokal open-weights causal LM (t.ex. en liten välkänd modell som körs
offline via `transformers`). Lås EXAKT vilken modell och versionssträng i D-030. Motivering för lokal
LM framför generator-modellens API-logprobs: (i) ger perplexitet för GODTYCKLIG text (krävs för att
poängsätta ankare — chat-API:er exponerar inte input-logprobs), (ii) uniformt instrument för både
Claude- och GPT-4o-genererad text (ingen modellasymmetri, ingen Anthropic-logprob-osäkerhet),
(iii) icke-cirkulärt (modellen poängsätter inte sin egen output). Konceptuell not: detta mäter
överraskning relativt den LOKALA LM:ens träning — deklarera det; det är en giltig korpus-fri referens,
inte "världens" novelty.

**Exakt mått (per text):**
1. Tokenisera texten med den lokala LM:ens tokenizer.
2. För varje token, läs `log P(token | föregående)` från modellens logits.
3. `surprise = −(1/T) Σ log P` (genomsnittlig NLL). `perplexity = exp(surprise)`. Hög = ovanlig text.
4. Per-scenario: mappa scenariots teckenspann → tokenspann, medelvärdesbilda över de tokens.
   (Detta token-span-mappning är implementationens enda kluriga del; per-respons-PPL är en fallback
   men förlorar per-scenario-upplösning och N — gör per-scenario om möjligt.)

**Inputs:** den dedikerade körningens scenariotexter + ankartexterna. **Återanvänder:** inget från
pipelinen; nytt litet skript + lokal LM.

**Outputs:** per-scenario `surprise`/`perplexity`; korrelation mot AnomalyScore (§7); ankarseparation (§7).

-----

## 7. Valideringsramverk — PRE-REGISTRERAD tolkningstabell

Detta är dokumentets viktigaste del. Det säkrar att ALLA utfall är fynd.

### Ankarkalibrering (konstruktvaliditet — kräver en fast ankaruppsättning)

Författa och **commit:a före körning** en fil `anchors_novelty_calibration.json` med tre grupper,
~6 scenarier var (startmall nedan — REDIGERA och lås innan körning; etiketterna bär antaganden du
ska stå för):

- **MUNDAN** (väl beträtt): t.ex. "A ransomware attack encrypts the company's servers and the
  attackers demand payment for the decryption key." Förväntat: LÅG surprise, LÅG AnomalyScore.
- **NOVEL** (genuin svans): t.ex. en oväntad tvärdomän-kaskad. Förväntat: HÖG surprise, HÖG AnomalyScore.
- **NONSENS** (konfabulerings-kontroll): grammatiskt korrekt men semantiskt osammanhängande riskscenario.
  Förväntat: HÖG surprise — detta är kontrollen som testar om signalen kan skilja novelty från nonsens.

**Layer 1 — konstruktvaliditet (tolka inte Layer 2 om denna faller):**
- **V2:** PASS om MUNDAN-ankarens surprise är tydligt lägre än NOVEL-ankarens. Rapportera även
  NONSENS vs NOVEL: om de inte går att skilja → logga "signalen kan inte separera novelty från
  konfabulering" (ett nyckelfynd i sig). Liten ankar-N → rapportera medelvärden + enkel separation,
  luta dig INTE på p-värden (D-029).
- **V1:** PASS om `instability` ökar monotont med τ över cellerna (τ=0.2 < τ=0.9). Om instabiliteten
  inte stiger med samplingstemperatur fångar måttet inte generativ spridning → V1 ogiltigt.

**Layer 2 — forskningsfrågan (endast om Layer 1 passerar):**
Korrelera per-scenario-signalen (instability resp. surprise) mot AnomalyScore över den dedikerade
körningens scenarier (N ≈ 100 vid 40 anrop; rapportera ρ + CI).

**Layer 3 — konvergent validitet:** korrelera `instability` mot `surprise` per scenario. Om båda är
äkta novelty-signaler bör de korrelera med varandra. Divergerar de helt är minst en av dem brus.

### Pre-registrerad utfallsmatris (gäller per verktyg)

| Layer 1 | Layer 2 (ρ vs AnomalyScore) | Slutsats som loggas |
|---|---|---|
| FALLER | (tolkas ej) | Verktyget mäter inget tolkbart → INKONKLUSIVT. Inget om novelty-frågan. |
| PASS | ρ tydligt positiv, CI utesluter ~0 | **Korpus-fri novelty FUNGERAR** för denna signal (stora positiva fyndet). |
| PASS | ρ ≈ 0, smalt CI runt 0 | **Strukturellt fynd:** signalen är äkta men spårar INTE corpus-novelty → modell-intrinsisk och korpus-relativ novelty är olika konstrukt. (Mest sannolikt givet N(j); ren publicerbar negativ.) |
| PASS | ρ ≈ 0, brett CI | Okraftfullt → INKONKLUSIVT, kräver större N. Inte ett negativt fynd. |

-----

## 8. Låsta parametrar (sammanfattning — sätts i D-030 före körning)

R=20 · embedding=all-MiniLM-L6-v2 · korrelation=Spearman (alltid med CI) · lokal surprise-LM=[LÅS
EXAKT MODELL] · ankaruppsättning=committad fil, oförändrad efter körning · ingen dedup för V1 · ingen
COUNT_FLOOR · max_tokens=8192 · spara stop_reason/finish_reason · celler=[LÅS modell×τ-uppsättning].

-----

## 9. STOPPA-grindar

1. **Före all kod:** commit:a D-030 pre-registreringen. Ingen kod innan dess.
2. **Lokal LM sanity:** kör surprise-instrumentet på de tre ankargrupperna FÖRST; bekräfta att det
   ger rimliga, separerande perplexiteter (MUNDAN < NOVEL) innan full körning. STOPPA, rapportera.
3. **Efter dedikerad generering:** rapportera finish_reason-fördelning (alla stop/end_turn?). STOPPA.
4. **Efter Layer 1:** rapportera ankarseparation (V2) + temperatur-monotonicitet (V1) INNAN Layer 2
   beräknas. Om Layer 1 faller för ett verktyg → tolka inte dess Layer 2. STOPPA.
5. **Slutrapport:** lägg fram alla siffror + CI + utfallsmatris-placering. Tolka INTE bortom matrisen.
   Logga resultat-posten först efter diskussion.

-----

## 10. Utanför scope för denna session

- Impact-domaren / plausibilitets-domaren — separat framtida spec, byggs inte här.
- Ändring av N(j)-formeln, TEST_PROMPT, τ-lås eller korpusen.
- Dedup före V1; COUNT_FLOOR-filtrering; tuning av surprise-LM eller ankaruppsättning efter att
  resultat setts (= retroaktiv överpassning, förbjudet).
- Generator-modellens egna API-logprobs som primärt V2-instrument (messy/asymmetriskt; ev. framtida variant).

-----

## Startmall — anchors_novelty_calibration.json (REDIGERA + LÅS före körning)

```json
{
  "mundane": [
    "A ransomware attack encrypts the company's servers and attackers demand payment for the key.",
    "A regional power outage knocks out the primary data center for several hours.",
    "A key supplier files for bankruptcy and can no longer deliver a critical component.",
    "A flu pandemic causes high absenteeism across the workforce for several weeks.",
    "A fire in the main office building forces temporary relocation of staff.",
    "A phishing campaign compromises several employee email accounts."
  ],
  "novel": [
    "<författa ~6 genuint långsökta tvärdomän-kaskader, t.ex. en som korsar klimat, halvledare och pensionsåtaganden>"
  ],
  "nonsense": [
    "The quarterly synergy of the building's ambient color temperature triggers a recursive liquidity event in the cafeteria's procurement ontology.",
    "<författa ~5 till: grammatiskt korrekta men semantiskt osammanhängande riskscenarier>"
  ]
}
```

-----

## D-031 — Definitiv ren körning: ρ(N(j), AnomalyScore) på helt ren data

- **Datum**: 2026-06-23
- **Kategori**: Metod / Validering
- **Run-id**: `2026-06-23` (ny körning, max_tokens=8192, stop_reason sparad)
- **Fråga**: Efter att BÅDE parsningsbuggen (D-027/D-028b) OCH truncation-buggen (D-028c) åtgärdats, vad visar en helt ren ensemble-körning om D-010-hypotesen (kan N(j) prediktera corpus-novelty)?
- **Valt alternativ**: Ny körning genomförd. stop_reason/finish_reason bekräftat rent: 29/29 Claude "end_turn", 29/29 GPT-4o "stop" — ingen trunkering. **ρ = 0,1813 (p = 0,347, N = 29)** — tredje mätningen, tredje svaga resultatet.
  - **Not om hårda invarianter:** best_match CosSim och relativ corpus-novelty VARIERAR MELLAN KÖRNINGAR — detta är korrekt modellering. De mäter mot DEN KÖRNINGENS bästa scenario, inte ett absolut korpusmått. Denna körnings CosSim = 0,3464, relativ corpus-novelty = 0,9892 (mot D-029:s 0,3869/0,9958); bästa-match-scenario är "AI-Driven Disinformation Campaigns..." (ist. för "AI-Driven Market Manipulation"). Förväntad inter-körningsvarians — INTE en bugg. Korrigerar den felaktiga modelleringen i D-026/D-029 där dessa behandlades som stabila invarianter.
  - Tre oberoende mätningar:

    | Körning | Data-tillstånd | ρ | p | N |
    |---------|----------------|---|---|---|
    | D-026 | Förorenad (parser + truncation) | 0,2859 | 0,010 | 81 |
    | D-029 | Reparsad (parser-fix, ej truncation-fix) | 0,2283 | 0,252 | 27 |
    | **D-031** | **Helt ren (parser-fix + truncation-fix)** | **0,1813** | **0,347** | **29** |

    Alla tre mätningar svaga. Trenden är nedåt — ρ minskar när artefakterna rensas bort, inte ökar. N=29 ger fortsatt brett konfidensintervall; ρ=0,1813 är inte "bekräftande negativt" med hög kraft, men tillsammans med D-029 och D-026 är mönstret konsekvent.
- **Förkastade alternativ**: Tolka ρ=0,1813 som bekräftande negativt resultat utan att redovisa konfidensintervall — N=29 ger fortsatt brett CI; tre konsekventa svaga mätningar vägs samman, inte läses isolerat.
- **Motivering**: Tre oberoende mätningar (förorenad → reparsad → helt ren) ger samma svaga resultat. Detta är ett robust, upprepat fynd snarare än ett enskilt mättal — N(j) som ensemble-intern rangordningssignal korrelerar inte tillförlitligt med corpus-baserad AnomalyScore, oberoende av parsnings- eller truncation-artefakter.
- **Påverkar moduler**: `validation/proxy_bundle.py`, PoC-rapport (resultatdel, D-010-diskussion)
- **Beslutat av**: Projektägare + AI-kollaboratör
-----

## D-032 — N(j) retireras som rangordningsmekanism; projektets bidrag omformuleras

- **Datum**: 2026-06-23
- **Kategori**: Metod
- **Fråga**: Givet tre konsekventa, oberoende mätningar som visar svag/okraftfull korrelation mellan N(j) och AnomalyScore (D-026, D-029, D-031) — ska N(j) behållas som rangordningsmekanism för novelty, och om inte, vad blir projektets reformulerade bidrag?
- **Valt alternativ**: N(j) **retireras som rangordningsmekanism.** Mäts och rapporteras fortsatt (negativt fynd är publicerbart, döljs inte) men används INTE för att välja ut "topscenarier". Projektets bidrag omformuleras till två delar som ÄR validerade:
  1. **Ensemblegenerering producerar en bred, genuint diversifierad scenariomängd** (D≈0,63–0,72 beroende på körning) — scenariorymdsexpansion, det ursprungliga produktlöftet, kvarstår intakt.
  2. **AnomalyScore (corpus-cosine-avstånd) fungerar som oberoende, validerat novelty-mått** — SVB-backtestet visar korrekt högt corpus-avstånd; måttet i sig är inte ifrågasatt, bara ensemblens EGEN förmåga att internt ranka efter det.
  - **Nästa steg**: lägg till en IMPACT-axel (severity/plausibility-domare, separat spec) ovanpå AnomalyScore-axeln → 2D risk-matris, BCM/ERM-konsekvent (novelty × konsekvens). Detta blir produktens faktiska leverans, inte N(j)-rangordning.
- **Förkastade alternativ**:
  - *Fortsätta justera N(j)-formelns parametrar (α, β, k) för att leta efter ett bättre ρ* — förbjudet; D-021 låste dessa, och retroaktiv justering efter att resultat setts är exakt den överanpassning pre-registreringen ska förhindra.
  - *Byta TEST_PROMPT eller köra A/B (D-028) i hopp om att en annan prompt skulle ge N(j) bättre signal* — N(j)-formelns svaghet är strukturell (frekvens/count-baserad, inte semantisk), inte prompt-driven; A/B-körning för detta syfte löser fel problem.
  - *Dölja eller tona ner det svaga ρ-resultatet i PoC-rapporten* — strider mot projektets grundprincip om ärlig negativ resultatrapportering (jfr D-026).
- **Motivering**: Tre robusta mätningar är tillräckligt för att dra slutsats. Att fortsätta jaga ett bättre ρ genom parameterjustering eller fler körningar vid denna punkt vore självbedrägeri snarare än vetenskap. Novelty är inte en intrinsisk egenskap utan alltid relativ till en referens — N(j) försökte mäta "novelty utan referens", vilket i efterhand är en svårare och möjligen inkoherent ansats jämfört med AnomalyScore, som explicit namnger sin referens (korpusen). Detta negativa resultat är i sig ett genuint metodfynd för tesen, inte ett misslyckande att dölja.
- **Påverkar moduler**: README.md (produktbeskrivning), PoC-rapport (hela strukturen — N(j) flyttas från "kärnmekanism" till "testad och förkastad rangordningshypotes" i metodavsnittet), framtida impact-domare-spec, pitch-material
- **Beslutat av**: Projektägare + AI-kollaboratör
-----

## D-033 — D-030-körningens utfall: Layer 1+2+3 för H-I och H-S

- **Datum**: 2026-06-27
- **Kategori**: Metod / Resultat
- **Resample-fil**: `data/raw/resample_run_20260627T175036Z.json`
- **Körningsdata**: 40 API-anrop (GPT-4o, R=20 × {τ=0.2, τ=0.9}), 200 scenarios (200 unika). finish_reason 40/40 = "stop" (STOPPA-grind 2 ren).
- **Ankarjustering (deklaration)**: MUNDANE-gruppen reviderades en (1) gång före körning: 8–16 ord → 38–41 ord genom tillägg av operationella/processuella detaljer (tidslinje, eskaleringssteg, standardrespons). Inget dramatiskt element tillades. Motivering: ursprunglig MUNDANE–NOVEL-längdskillnad (GPT-2-tokens: 10–19 vs 40–57) utgjorde en identifierbar, mätbar confounder. Denna revision var den enda tillåtna iterationen på ankarfilen; inga fler ändringar görs oavsett framtida utfall.

---

### Layer 1 — Konstruktvaliditet

**H-I (resample-instabilitet):**
- τ=0.2: mean_instability = 0.1222 (std = 0.078, N = 100)
- τ=0.9: mean_instability = 0.2462 (std = 0.108, N = 100)
- Monotonicitetskontroll: 0.1222 < 0.2462 → **PASS**

**H-S (självöverraskning/perplexitet):**
- 4a Längd-confounder: ρ(n_tokens, PPL) = −0.428, 95%-CI = [−0.535, −0.308], N = 200. |ρ| > 0.4 → längd-confounder FLAGGAD. Längd-residualiserad PPL används parallellt i Layer 2.
- 4b Ankarseparation MUNDANE vs NOVEL: MUNDANE-max = 94.9, NOVEL-median = 126.8. 94.9 < 126.8 → **PASS**
- 4c Konfabuleringstest NOVEL vs NONSENS: NOVEL-max = 269.5, NONSENS-median = 199.4. 269.5 > 199.4 → **FYND: PPL-instrumentet kan inte skilja novelty från konfabulering med GPT-2-medium på dessa ankare.** Per beslut 2026-06-27: förstklassigt fynd, inte fallback-trigger. Layer 2 fortsätter med brasklapp. Ingen modellbyte (TinyLlama aktiverades ej).

---

### Layer 2 — Spearman ρ vs AnomalyScore

**H-I (resample-instabilitet):**

| Delmätning | ρ | p | 95%-CI | N |
|---|---|---|---|---|
| (a) Poolat | +0.249 | 0.0004 | [+0.114, +0.375] | 200 |
| (b) Inom cell τ=0.2 | +0.095 | 0.347 | [−0.103, +0.286] | 100 |
| (c) Inom cell τ=0.9 | +0.343 | 0.0005 | [+0.157, +0.506] | 100 |

τ-confounder-bedömning: poolat ρ är positivt och CI utesluter 0. Pre-registrerad tolkningsregel kräver att BÅDA inom-cell-ρ ska vara ≈ 0 för att deklarera τ-driven signal — detta gäller ej (τ=0.9 är tydligt positiv). Signalen är alltså inte enbart τ-driven. Heterogeniteten är dock verklig och noteras: τ=0.2-korrelationen är nära noll (CI täcker 0 brett) medan τ=0.9 är starkare. Möjlig tolkning: H-I-signalen är genuinare vid hög temperatur, där instabilitet bättre skiljer ut semantiskt sällsynt territorium.

Utfallsmatris-placering (D-030 §7): **PASS — korpusfri signal (H-I) spårar corpus-novelty (positivt fynd).** Tolkas med heterogenitets-reservation: resultatet är robust poolat och inom τ=0.9, men svagt inom τ=0.2. Storleken är modest (ρ ≈ 0.25 poolat).

**H-S (självöverraskning/perplexitet):** [4c-brasklapp aktiv — se Layer 1]

| Delmätning | ρ | p | 95%-CI | N |
|---|---|---|---|---|
| Råa PPL | +0.138 | 0.051 | [−0.001, +0.272] | 200 |
| Längd-residualiserad PPL | +0.170 | 0.016 | [+0.032, +0.302] | 200 |

Råa PPL är gränsenliga (CI tangerar 0 underifrån, p = 0.051). Residualiserade PPL är svagt positiva (CI utesluter 0, p = 0.016) men under 4c-brasklapp: ett positivt ρ här kan spegla att GPT-2-medium ger hög PPL till osammanhängande text snarare än semantisk novelty.

Utfallsmatris-placering (D-030 §7): **INKONKLUSIVT** — svagt positiv signal under 4c-brasklapp omöjliggör ren tolkning. Instrumentet kan inte skilja om det spårar corpus-novelty, textlängd, eller konfabulering. H-S förblir metodologiskt intressant men kräver bättre LM-kalibrering (domänanpassad bas-LM) för ett renare test.

---

### Layer 3 — Konvergent validitet

ρ(instability, surprise) = +0.315, p < 0.001, 95%-CI = [+0.184, +0.435], N = 200.

Instrumenten konvergerar. H-I och H-S fångar delvis samma latenta variation — konsistent med att båda mäter en gemensam dimension (semantisk sällsynthet/oförutsägbarhet), men korrelationen är måttlig, vilket antyder att de inte är utbytbara.

---

### Sammantagen slutsats D-030

- **H-I (corpus-fritt):** Svagt-till-måttlig positiv signal (ρ ≈ 0.25 poolat, ρ ≈ 0.34 inom τ=0.9). Resultatet är statistiskt signifikant men storleksmässigt modest. Konservativ tolkning: H-I fångar delvis corpus-novelty, särskilt vid hög generationstemperatur. τ-heterogeniteten manar till försiktighet; ett replikat med bredare τ-spann skulle stärka evidensen.
- **H-S (corpus-fritt):** Inkonklusivt under rådande 4c-brasklapp. Råa PPL gränsenliga; residualiserade svagt positiva. GPT-2-mediums domänshift (WebText → affärsrisk) och dess oförmåga att skilja novelty från konfabulering på ankare begränsar tolkningsmöjligheterna. H-S är inte ogiltigt som idé — det kräver ett bättre kalibrerat instrument.
- **Konvergent validitet:** ρ = +0.315 — signalerna drar åt liknande håll, stöder inte hypotesen att de mäter helt skilda saker.
- **Svar på D-030:s grundfråga:** Korpusfri noveltyuppskattning verkar *möjlig men svag* med dessa instrument och N. H-I är mer lovande än H-S. Att finna att ett enkelt resample-instabilitetsmått (utan extern korpus) uppnår ρ ≈ 0.25–0.34 mot AnomalyScore är ett genuint, publicerbart metodfynd — det innebär inte att N(j) rehabiliteras (det använder count-baserad intra-ensemble-frekvens, inte cross-draw instabilitet), men öppnar för en förbättrad korpusfri signal i framtida arbete.

- **Påverkar moduler**: `analysis/novelty_tools_analysis.py`, PoC-rapport (nytt avsnitt: D-030-resultat, metodfynd om korpusfri novelty), eventuellt framtida H-I-integration i pipeline
- **Beslutat av**: Projektägare + AI-kollaboratör
-----

## D-034 — Pre-registrering: H-I robusthetsutökning (fler τ-punkter, högre R)

- **Datum**: 2026-06-27
- **Kategori**: Metod
- **Fråga**: D-033 visade H-I som svagt-positivt (ρ=+0.25 poolat, ρ=+0.34 inom τ=0.9) men på endast två τ-punkter (0.2, 0.9) med N≈50/cell. Håller signalen som en faktisk monoton trend över FLER τ-punkter, och blir den mer precis vid högre R, eller var 0.34 en artefakt av få datapunkter?
- **Design** (LÅST före körning):
  - Nya τ-punkter: 0.5 och 0.7, utöver befintliga 0.2 och 0.9 → fyra celler totalt: τ ∈ {0.2, 0.5, 0.7, 0.9}.
  - R (resamples per cell): höjs från 20 till **35** för ALLA fyra celler (inkl. omkörning av 0.2 och 0.9 vid R=35, inte återanvändning av D-030:s R=20-data — annars blandas stickprovsstorlekar inom samma analys och gör jämförelsen mellan celler ojämn).
  - Modell: GPT-4o, samma som D-030 (cross-model-replikation till Claude är EXPLICIT UTANFÖR SCOPE för denna utökning — egen framtida D-post om det görs).
  - Prompt: samma låsta TEST_PROMPT (D-014), oförändrad.
  - Total kvot: 4 celler × 35 = **140 API-anrop**.
- **Pre-registrerad analys**:
  1. Monotonicitet: är mean_instability(τ) en STIGANDE funktion av τ över alla fyra punkter (0.2 < 0.5 < 0.7 < 0.9), inte bara de två ändpunkterna?
  2. Layer 2 vid varje enskild τ-punkt separat: ρ(instability, AnomalyScore) + 95%-CI vid VAR av de fyra cellerna (inte bara poolat).
  3. Poolat Layer 2 över alla fyra celler: ρ + 95%-CI, N≈140.
  4. Jämförelse mot D-030: har CI:t vid τ=0.9 (nu N≈35 istället för ≈25–30) blivit smalare? Ligger det nya punktestimatet inom D-030:s gamla CI?
- **Pre-registrerad tolkningstabell**:

  | Utfall | Tolkning |
  |---|---|
  | Monoton ÖKANDE trend över alla 4 punkter, ρ konsekvent positiv vid samtliga τ | H-I stärkt — robust mönster, inte tvåpunkts-artefakt |
  | Monoton trend men ρ signifikant bara vid HÖGA τ | H-I är τ-beroende — signalen existerar men bara i hög-temperatur-regimet; deklarera explicit, skriv INTE som generellt fynd |
  | Icke-monoton (t.ex. τ=0.5 eller 0.7 avviker) | D-030:s tvåpunkts-resultat var inte representativt för en trend — rapportera ärligt |
  | Poolat ρ sjunker väsentligt mot 0 med mer data | D-030:s 0.25/0.34 var en gynnsam slump vid litet N — H-I nedgraderas till svagt/inkonklusivt |

- **Förkastade alternativ**:
  - Återanvända D-030:s R=20-data för τ=0.2/0.9 och bara lägga till nya τ=0.5/0.7 vid R=35 — förkastat, blandar stickprovsstorlekar och gör jämförelsen mellan celler ojämn.
  - Justera instability(j)-formeln eller separationskriterierna baserat på att D-030:s resultat var "bara modest" — förbjudet; ingen retroaktiv metodändring efter att resultat setts (samma princip som N(j), D-021).
  - Cross-model-replikation (Claude) i denna omgång — sparas som separat, framtida D-post; blandar τ-robusthet med modell-generalitet.
- **Påverkar moduler**: `config.py` (RESAMPLE_DRAWS höjs till 35, RESAMPLE_CELLS utökas med τ=0.5 och τ=0.7), `analysis/resample_runner.py` (ingen formeländring, fler celler), `analysis/instability_tool.py` (ingen ändring), `beslutslogg.md`
- **Beslutat av**: Projektägare + AI-kollaboratör
-----

## D-035 — H-I robusthetsutökning: resultat (fyra τ-punkter, R=35)

- **Datum**: 2026-06-27
- **Kategori**: Resultat / Metod
- **Fråga**: Håller H-I:s svagt-positiva fynd (D-030/D-033: ρ=+0.25 poolat, ρ=+0.34 vid τ=0.9, N≈50/cell, två τ-punkter) vid utökning till fyra τ-punkter och högre R, eller var det en artefakt av litet stickprov?

- **Resultat — instabilitet per cell** (N=175 scenarier/cell, 700 totalt, via 140 API-anrop vid R=35. N avser scenarier, inte anrop — ~5 scenarier/anrop × 35 anrop = 175 per cell):

  | τ | N (scenarier) | mean_instability | std |
  |---|---|---|---|
  | 0,2 | 175 | 0,1244 | 0,0813 |
  | 0,5 | 175 | 0,1524 | 0,0950 |
  | 0,7 | 175 | 0,1774 | 0,0881 |
  | 0,9 | 175 | 0,2219 | 0,0988 |

  **Strikt monotont stigande över samtliga fyra punkter.**

- **Resultat — Layer 2, ρ(instability, AnomalyScore) med 95%-CI**:

  | τ | ρ | p | 95%-CI | N |
  |---|---|---|---|---|
  | 0,2 | +0,143 | 0,059 | [−0,005, +0,285] | 175 |
  | 0,5 | +0,196 | 0,009 | [+0,049, +0,335] | 175 |
  | 0,7 | +0,290 | 0,0001 | [+0,148, +0,420] | 175 |
  | 0,9 | +0,333 | <0,001 | [+0,194, +0,458] | 175 |
  | **Poolat** | **+0,260** | **<0,001** | **[+0,190, +0,328]** | **700** |

- **Vald tolkning (exakt, inte avrundad)**: Monoton, stigande, positiv trend bekräftad över fyra oberoende τ-punkter. **Korrelationen är statistiskt säkerställd (CI helt över noll) från τ=0,5 och uppåt.** Vid τ=0,2 är resultatet ett GRÄNSFALL — CI nuddar noll ([−0,005, +0,285], p=0,059) — och kan INTE skrivas som bekräftat samband vid denna enskilda τ-punkt, även om den poolade och de högre τ-punkternas resultat är solida. Detta är INTE samma som "signalen finns vid alla τ" — det är "signalen är säkerställd vid τ≥0,5 och förstärks med temperaturen; vid τ=0,2 är den svagast och statistiskt osäker."

- **Mekanism-tolkning**: ρ ökar monotont med τ (0,143 → 0,196 → 0,290 → 0,333). Detta är konsistent med H-I:s ursprungliga hypotes: instabilitet fångar "tunt territorium" i modellens beteende, och tunt territorium blir mer framträdande och mer informativt vid högre samplingstemperatur, där modellen har större utrymme att improvisera. Resultatet bekräftar alltså inte bara sambandet utan även den föreslagna mekanismen bakom det.

- **Jämförelse mot D-030 (robusthetsverifiering)**:

  | Mått | D-030 | D-035 | Förändring |
  |---|---|---|---|
  | ρ τ=0,2 | +0,095 [−0,103, +0,286] | +0,143 [−0,005, +0,285] | stabilt, smalare CI |
  | ρ τ=0,9 | +0,343 [+0,157, +0,506] | +0,333 [+0,194, +0,458] | stabilt, CI-bredd 0,349→0,264 |
  | ρ poolat | +0,249 [+0,114, +0,375] | +0,260 [+0,190, +0,328] | stabilt, CI-bredd 0,261→0,138 (nästan halverad) |

  Samtliga nya punktestimat ligger inom D-030:s ursprungliga CI:n. Mer data flyttade INTE resultatet — det gjorde det mer precist. Detta är den starkast möjliga formen av robusthetsbekräftelse: stabilt centrum, krympande osäkerhet.

- **Status för H-I**: Detta är H-I:s slutgiltiga, robusthetstestade resultat inom denna modell (GPT-4o) och detta τ-spann. **H-I är det enda av tre testade korpusfria novelty-mekanismer (N(j): D-026/D-029/D-031; H-S: D-033; H-I: D-030/D-033/D-034/denna post) som visar ett robust, signifikant, mekanistiskt förklarbart samband med corpus-baserad AnomalyScore.** Detta ska INTE få överskugga eller tona ner de övriga två resultaten i rapporteringen — kontrasten (två konsekventa negativa/inkonklusiva fynd och ett konsekvent positivt, med skilda och identifierbara orsaker till varje utfall) är själva styrkan i projektets metodkapitel, inte en sidoeffekt att glätta över.

- **Kvarstående, EJ testad begränsning**: Resultatet gäller GPT-4o vid fyra τ-punkter mellan 0,2–0,9. Cross-model-replikation (Claude) och τ-punkter utanför detta spann är inte testade och utgör en separat, framtida fråga (se "Utanför scope" i pre-registreringen D-034).

- **Förkastade alternativ**:
  - *Rapportera "signalen är bekräftad vid alla τ"* — felaktigt; τ=0,2 är ett statistiskt gränsfall och ska inte avrundas till "bekräftat."
  - *Tona ner τ=0,2-resultatet eller exkludera det ur tabellen för att presentera en renare bild* — strider mot principen att rapportera alla pre-registrerade mätpunkter, signifikanta eller inte.
  - *Tolka det stabila resultatet som "inget mer att undersöka"* — cross-model-replikation kvarstår som öppen, namngiven, framtida fråga.

- **Påverkar moduler**: PoC-rapport (metodkapitel, H-I som huvudresultat i novelty-undersökningen; N(j) och H-S som kontrasterande negativa/inkonklusiva delresultat i samma kapitel — inte separerade som om de vore mindre viktiga), `analysis/hi_robustness_analysis.py` (NY), `analysis/resample_topup.py` (NY, engångsskript)
- **Beslutat av**: Projektägare + AI-kollaboratör
-----

## D-036 — Pre-registrering: RAG-kohort & lucka-i-täckning (tredje novelty-definitionen, väg 2)

- **Datum**: 2026-06-29
- **Kategori**: Metod / Produkt
- **Status**: VÄG 2 VALD (smal PoC-demo). Generering + Nivå 0–2 körs. **Nivå 3 (mänsklig äkthetsbedömning) MEDVETET UTELÄMNAD.** Konsekvens, deklarerad i förväg: luckorna kan INTE rapporteras som "verifierat äkta" — endast som "geometriskt + automatiskt silade, ej mänskligt validerade". RAG-kohorten är ett KOMPLEMENT till den blinda ensemblen, inte en ersättning.
- **Fråga**: Kan en korpus-LÄSANDE agentkohort, styrd mot geometriskt identifierade glesa regioner i C, formulera luckor som överlever automatisk silning (frånvaro i hela C + icke-trivialitet) — utan mänsklig slutvalidering?
- **Design** (LÅST före körning):
  - **Nivå 0 (NY):** beräkna BÅDA gap-typerna över HELA C:s cachade embeddings — lokalt gap (NN-distans) och kant/outlier (centroid-avstånd). Percentiltröskel: regioner över **90:e percentilen** på ENDERA måttet går vidare (LÅST — inte ett fast antal). Rapportera fördelningshistogram för båda måtten FÖRE tröskeln tillämpas.
  - Retrieval: k=**5** chunks per agent, STYRDA av Nivå 0 — varje agent som tilldelas en region över tröskeln får de 5 chunks närmast den punkten (lokalt gap) eller den mest perifera chunken (kant/outlier) — agenten informeras om VILKEN gap-typ regionen kom från.
  - Antal agenter/luckor: **så många regioner som klarar 90:e-percentil-tröskeln** (konsekvens av korpusens geometri, inte ett förvalt tal). Om antalet blir opraktiskt stort eller litet vid faktisk körning: STOPPA och justera percentilen — men justeringen görs INNAN agenterna körs på data, inte efter att resultat setts.
  - Agenter får **OLIKA** regioner (inte delade) — undviker konvergens mot samma lucka.
  - Tvåstegsprompt: (1) lucka-identifiering från chunksens faktiska innehåll + motivering kopplad till VILKEN gap-typ regionen kom från (INTE från en inmatad ramverkslista — undviker prompt-eko), (2) scenario riktat mot namngiven lucka.
  - Verifieringsnivåer som körs: **0 + 1 + 2.** Nivå 3 EJ körd (väg 2).
- **Pre-registrerad definition av "äkta lucka" (väg 2-version)**:
  En lucka räknas som **AUTOMATISKT GODKÄND** (ej "verifierat äkta" — den distinktionen kräver Nivå 3) endast om BÅDA gäller:
  (a) frånvarande i HELA C (Nivå 1: närmaste chunk i hela C under θ_absens = 0,30 CosSim — samma som D-017, för konsistens),
  (b) icke-trivial (Nivå 2: trivialitetsdomare klassar den som ej allmänt-förväntad).
  En lucka som passerar (a) men faller (b) loggas som "frånvarande men trivial".
  En lucka som faller (a) loggas som "konfabulerad/falsk".
  **Explicit begränsning:** "automatiskt godkänd" ≠ "äkta" — utan Nivå 3 kan irrelevans och medvetet utelämnande inte uteslutas.
- **Pre-registrerade metriker**:
  - **Nivå 0-spridning:** fördelningshistogram för BÅDA gap-måtten (lokalt + kant/outlier) över hela C. Notera om de två måtten pekar på överlappande eller olika regioner.
  - Lucka-äkthetsandel (väg 2-definition): andel av de percentil-utvalda luckorna som passerar Nivå 0+1+2.
  - Lucka-specificitet: kan en oberoende läsare peka på exakt korpusmening/sektion luckan syftar på? [Ja/Nej per lucka, bedömt av projektägaren — begränsat mänskligt inslag, EJ Nivå 3 i full mening.]
  - Konfabuleringsandel: andel luckor som faller Nivå 1.
  - Korrelation mellan Nivå 0:s gap-mått (separat för lokalt och kant/outlier) och specificitet/äkthet.
- **Pre-registrerad tolkningstabell**:
  | Utfall | Tolkning |
  |---|---|
  | Hög äkthetsandel (Nivå 0–2) + hög specificitet | Pipelinen fungerar för automatiserad första sil — kandidat för väg 1 (Nivå 3) som nästa steg |
  | Hög specificitet men låg äkthetsandel | Agenten övertygande men konfabulerar — deklareras tydligt, INTE byggas vidare på utan Nivå 3 |
  | Låg specificitet | Luckorna vaga oavsett äkthet — lågt produktvärde |
  | Endera/båda gap-mått korrelerar med specificitet/äkthet | Geometrisk gleshet är en användbar förfilter-signal — ange VILKET mått som driver det |
  | Inget gap-mått korrelerar | Geometrisk gleshet ≠ meningsfull lucka (bekräftar A1b-varningen) — negativ delslutsats |
- **EXPLICIT UTANFÖR scope**:
  - Att köra AnomalyScore/N(j)/H-I/H-S på RAG-output och tolka som jämförbart med blinda kohorten — METODFEL (RAG-scenarier ej oberoende av C).
  - Att blanda RAG-scenarier i den blinda kohortens analyser.
  - Att påstå luckor som "verifierat äkta" — väg 2 saknar Nivå 3.
  - Nivå 3 / mänsklig blind-bedömning av samtliga percentil-utvalda luckor (sparas för ev. framtida väg 1).
- **Förkastade alternativ**:
  - Bygga RAG som ersättning för blinda ensemblen — förkastat.
  - Verifiera luckor enbart med Nivå 2-domare utan Nivå 0+1 — cirkulärt.
  - Låta agenten söka fritt i C utan Nivå 0-styrning — ökar konfabuleringsutrymmet utan kostnadsskäl.
  - Slå ihop specificitet och äkthet till ett mått — de mäter olika saker.
- **Påverkar moduler**: ny `analysis/gap_detection.py` (Nivå 0), ny `analysis/rag_runner.py`, ny `analysis/gap_verification.py` (Nivå 1–2), `config.py` (RAG-konfiguration, percentiltröskel=90, k=5), PoC-rapport (separat avsnitt, definition 3, väg 2)
- **Beslutat av**: Projektägare + AI-kollaboratör

### Precisering D-036-P1 — Singleton-fynd + stratifierat urval (2026-06-29)

**Observation (C5 stängt):** Körning bekräftar 10 dokument / 7 069 chunks aktiv korpus (2 exkluderade: ISO-22301 scanned PDF, Aon OCR-artefakter).

**Singleton-fynd:** Agglomerativ klustring (CosSim-dist thr=0.30, δ=0.70) av de 1 255 percentil-utvalda chunksen ger 1 148 distinkta zoner — 93% singletons (1 077/1 148), maxkluster=7. Korpusens geometriskt glesa kant består av spridda enskilda outliers, inte sammanhängande tomma teman. Jaccard-överlapp mellan lokalt-gap och centroid-gap: 0.127 (måtten är icke-redundanta, pekar på olika regioner). **Empirisk bekräftelse av A1b:s varning:** geometrisk gleshet ≡ isolerade formuleringsavvikelser snarare än tematiska luckor — gör Nivå 1–2 nödvändiga för att sålla bort rena formuleringsoutliers.

**Urval (LÅST):** Stratifierat urval, 10 chunks från lokalt-gap + 10 från centroid-gap = 20 regioner totalt. Inom varje gap-typ: urvalet sprids jämnt över p90–max-intervallet i 10 lika kvantilbins (ett urval per bin = täcker både måttligt och extremt glesa punkter). Motivering: (a) praktisk kvotgräns ~20 agenter, (b) låter Nivå 1–2 testa om extremhet korrelerar med lucka-kvalitet — om de extremaste ger sämre/trivialare luckor än de måttliga syns det i utfallet (pre-registrerad korrelationsanalys Steg 8). Varje utvald region taggas med gap-typ och percentilposition (behövs för Steg 8).

**Kontext per agent:** representativ chunk + k=5 grannar (närmaste i embeddingrum). Agenten informeras om vilken gap-typ och var i p90–max-spektrumet regionen kom från.

**OECD-koncentration i urvalet (observation, urvalet behålls):** OECD Business and Finance Outlook 2021 utgör 22,0% av korpusen (1 557/7 069 chunks) men 8/20 = 40% av det stratifierade urvalet (4 i LOCAL-bins 4/6/7/8, 4 i CENTROID-bins 0/5/6/7). Överrepresentationsfaktor: 1,81× efter storleksnormalisering. **Innehållsinspektionen** av de 8 OECD-chunkarna visar 7/8 löpande prosa (AI-reglering, explainability, RegTech, SupTech, personaliserad prissättning, EU enforcement-cases) och 1/8 fotnotsavsnitt ([1548/1557], nära dokumentets slut, inbäddade fotnot-siffror). Ingen av dem är tabeller, datanoter eller referenslistor i egentlig mening. Slutsats: **genuint fynd** — OECD-dokumentet täcker fler semantiskt isolerade ämnen (AI-specifik finansreglering, RegTech/SupTech) som saknar nära grannar i övrig korpus. Ej en chunking-artefakt, möjlig delförklaring för 1/8: fotnotssektion nära EOF. Deklareras explicit i PoC-rapporten: ~40% av RAG-kohortens regioner härstammar från en källa.

**δ-känslighetstest genomfört (se D-036-P6):** 93%-singleton-resultatet verifierat mot δ∈{0,55, 0,60, 0,65, 0,70}. Singleton-dominansen avtar monotont och ungefär linjärt med δ (93,8% → 90,0% → 84,8% → 73,2% över δ∈[0,70, 0,55], steg om 0,05). Resultatet stödjer slutsatsen att korpusens geometriska kant är påtagligt fragmenterad snarare än kluster-rik vid samtliga testade trösklar — men styrkan av påståendet avtar gradvis, inte vid en distinkt brytpunkt. "80%-gränsen" (δ≥0,60) är en pre-registrerad tolkningsregel, inte en egenskap i datan själv.

### Precisering D-036-P2 — θ-korrigering Nivå 1 (2026-06-29, INNAN TOLKNING)

**Korrigerad parameter (ej retroaktiv resultatjustering):** θ_absens=0,30 (D-017) kalibrerades för absens-riktningen: ett scenario räknas som FRÅNVARANDE i C om max CosSim < 0,30. Denna tröskel återanvändes felaktigt i Nivå 1-implementeringen för konfabuleringsriktningen: en lucka klassades som "konfabulerad" (täckt av C) om max CosSim ≥ 0,30. Felet identifierades INNAN något tolkades, vid granskning av 100%-konfabuleringsutfallet med CosSim-spann 0,53–0,78.

**Felet:** Riktningsinversion — en låg tröskel (0,30) gör det orimligt lätt att klassa något som "redan täckt", eftersom CosSim 0,53–0,78 indikerar tematisk koppling men inte substantiell täckning av den specifika luckan. Known-related mean i original-karakteriseringen var ~0,657, vilket innebär att praktiskt taget all tematisk beröring triggade "konfabulerad".

**Korrigering:** θ_match=0,55 används operativt för Nivå 1 ("luckan är substantiellt täckt"). Motivering: konsistent med SVB-backtest-logiken (θ_match-nivå), och CosSim ≥ 0,55 indikerar meningsfull semantisk täckning snarare än ytlig tematisk beröring.

**Båda resultaten rapporteras i D-037 (resultatlogg):**
- θ=0,30: 20/20 konfabulerade (100%) — referens, konceptuellt fel tillämpat
- θ=0,55: se utfall i D-037

### Tillägg D-036-P3 — Riktad längd/format-diagnos på θ=0,55-gränsresultat (2026-06-29)

**Bakgrund:** θ=0,55-körningen gav 4/20 frånvarande, alla LOCAL gap-typ, med sim 0,5323–0,5423 (dvs. nära tröskeln). Frågan: är det LOCAL-vs-CENTROID-mönstret ett genuint fynd, eller drivet av att GAP-strängarnas 1-menings-format ger systematiskt lägre CosSim än de ~400-tecken-långa korpus-chunks de jämförs mot?

**Diagnostisk metod (C-gren, pre-registrerad):** Utvalda 5 luckor testades genom att GAP-strängen expanderades till 3–5 meningar (samma sakinnehåll, ingen ny fakta, korpus-chunk-jämförbar längd) via GPT-4o (τ=0,3). Utökad version embeddes och max CosSim mot hela korpusen beräknades. Jämförelse: kort-sim (känd) vs utökad-sim, och om klassen vid θ=0,55 bytte.

**Steg 1 — Initial 5-punktsdiagnos:**

| Lucka | Typ | Kort-sim | Utökad-sim | Diff | Byter klass? |
|---|---|---|---|---|---|
| local bin0 | klarade | 0,5416 | 0,6743 | +0,1327 | JA (fran→konf) |
| local bin9 | klarade | 0,5323 | 0,5028 | −0,0084 | nej |
| centroid bin2 | konfab. | 0,5977 | 0,6647 | +0,0670 | nej |
| centroid bin9 | konfab. | 0,5633 | 0,6936 | +0,1303 | nej |
| centroid bin6 | konfab. | 0,7798 | 0,7719 | −0,0079 | nej |

Utfall: **C-gren (blandat)**. Confounder riktad (expansion höjer similarity, mean diff +0,069), men klassbyte skedde bara för bin0 (1/5). bin6 (sim=0,78) stabilt. Centroid-konfabulerade punkter nära tröskeln (bin2, bin9) höjs men byter inte klass eftersom de startade ≥θ.

**Steg 2 — Fullföljd C-gren, de 3 återstående frånvarande:**

| Lucka | Kort-sim | Utökad-sim | Diff | Byter klass? |
|---|---|---|---|---|
| local bin3 | 0,5354 | 0,5756 | +0,0402 | JA (fran→konf) |
| local bin4 | 0,5423 | 0,5489 | +0,0066 | nej |
| local bin9 | 0,5323 | 0,5028 | −0,0295 | nej (bekräftat i Steg 1) |

**Klassbyten totalt: 2/4** (bin0 och bin3 omklassificerade till konfabulerade).

**FINAL θ=0,55-resultat efter formatkorrigering: 2/20 frånvarande, 18/20 konfabulerade.**

Kvarstående frånvarande:
- **local bin4** (OECD [1168], sim=0,5423, utökad=0,5489): "The potential cybersecurity risks associated with the integration of SupTech applications, cloud computing, and blockchain technology are not addressed."
- **local bin9** (WEF 2020 [572], sim=0,5323, utökad=0,5028): "The risk of 3D printing technology being exploited by malicious cyber actors to create counterfeit products or components is implied but not fully addressed."

**Tolkning av mönstret:** Riktad confounder bekräftad och fullföljd. Expansion höjer similarity (4/4 positiv eller nära-noll diff, ingen sänker substantiellt), och slår igenom som klassbyte för luckor nära tröskeln på frånvarosidan. bin4 och bin9 är robusta: bin4 rör sig minimalt (+0,007, stannar under θ), bin9 sänks faktiskt (−0,030). Detta är det underlag Nivå 2 körs på — inte den ursprungliga 4/20-siffran.

**Notering:** LOCAL-vs-CENTROID-mönstret delvis en formatartefakt (2 av 4 LOCAL-luckor omklassificerades). De kvarstående 2/20 är båda LOCAL, men urvalet är för litet för att hävda LOCAL-typ som prediktiv för äkta frånvaro — detta är ett observationsfynd, inte en slutsats.

### Tillägg D-036-P4 — 90%-konfabuleringsfrekvens: fynd om RAG-metoden (2026-06-29)

**Oberoende av Nivå 2:s utfall.** Av 20 agenter, var och en tilldelad en isolerad gles korpus-zon (5–6 chunks kontext), konfabulerade 18 (90%) en lucka som vid bred korpussökning (Nivå 1, formatkorrigerad) visade sig redan vara täckt någonstans i de 7 069 chunksen agenten inte fick se. Detta bekräftar konkret och kvantitativt varningen i A1/A3 i genomförbarhetsanalysen: en isolerad agent med begränsad kontext är i hög grad benägen att felaktigt tro att ett ämne saknas, eftersom den bara kan se sin egen lilla del av korpusen.

**Konsekvens för metoden:** Nivå 1 (bred korpussökning) är en NÖDVÄNDIG kontroll för denna metod, inte en formalitet. Utan den hade 18/20 falska luckor riskerat att presenteras som fynd. Detta är oberoende av om de 2 kvarvarande luckorna klarar Nivå 2 — 90%-attritionen är i sig ett mätbart resultat om hur konfabuleringsbenägen denna typ av isolerad, korpus-läsande generering är.

**Detaljerad attritionkedja:**
- 20 agenter → 20 GAP-luckor genererade
- θ=0,30 (referens, fel riktning): 20/20 konfabulerade
- θ=0,55 (operativ): 4/20 frånvarande
- Formatkorrigering (C-gren, bin0 + bin3 omklassificerade): 2/20 frånvarande
- Attrittion total: 18/20 (90%) avfärdade som täckta av korpusen

### Tillägg D-036-P5 — Nivå 2 + N=2-deskriptiv + specificitet + slutsammanfattning (2026-06-29)

**Nivå 2 — Trivialitetsdomare (GPT-4o, τ=0,2, oberoende formulerad):**

Domarprompt oberoende från tidigare filtersteg — luckan bedömdes på egna meriter utan kännedom om silningskedjan.

| Lucka | Källa | VERDICT | CONFIDENCE | REASONING (trunkerat) |
|---|---|---|---|---|
| local bin4 | OECD [1168] | **NON-TRIVIAL** | — | "specific integration of SupTech applications, cloud computing, and blockchain technology introduces unique and complex challenges... not yet universally addressed in standard risk documentation" |
| local bin9 | WEF 2020 [572] | **NON-TRIVIAL** | — | "specific risk of its exploitation by cyber actors to create counterfeit products is a nuanced and emerging threat... not commonly expected to be fully addressed in standard risk documentation" |

Båda klarar Nivå 2. **Slutresultat Nivå 2: 2/2 NON-TRIVIAL.**

**Steg 2 — N=2-deskriptiv analys (ej statistisk):**

N=2 är otillräckligt för statistisk korrelationsanalys. Steg 8:s pre-registrerade korrelationsfråga (gap-extremitet vs Nivå 1+2-utfall) förblir **EJ BESVARAD pga attrition**, inte besvarad-och-negativ. Detta rapporteras som metodbegränsning (litet urval efter silning), inte som ett nollresultat.

Deskriptiva observationer utan statistisk vikt:
- Båda kvarvarande är LOCAL gap-typ (0/10 CENTROID-luckor överlevde hela kedjan — 10/10 konfabulerade). Mönster: LOCAL 2/10 = 20% överlevnad; CENTROID 0/10 = 0%. Konsekvent men ej statistiskt robust vid detta N.
- Percentilpositioner: bin4=94,5 percentil (måttlig); bin9=99,5 percentil (extrem). En måttlig och en extrem position bland de kvarstående — ingen uppenbar "extremare = mer sannolikt äkta"-trend kan hävdas.

**Steg 3 — Specificitetsbedömning:**

| Lucka | Källanker (ANCHOR-fält) | Specificitet |
|---|---|---|
| local bin4 | Citerar "cloud computing, which allows for greater and more flexible storage..." + "SupTech applications evolve along..." | **JA** — fraser tillräckligt specifika för att lokalisera källpassagen |
| local bin9 | Innehåller "3D Printed Pros- fy-pursue-and-punish-malicious-cyber-actors thetics" — tydligt chunkningsartefakt (orelaterade texter sammanfogade) | **DELVIS** — ämnesidentifiering möjlig ("3D Printed Prosthetics"), men förankringen svagare pga förorenat chunk |

**Steg 4 — Slutlig sammanfattning, väg 2 komplett:**

```
20 regioner (Nivå 0, stratifierat, 10 LOCAL + 10 CENTROID, p90–max)
→ 20 luckor genererade (GPT-4o τ=0,7, RAG-kontext 5–6 chunks/region)
→ Nivå 1 θ=0,30 (referens, fel riktning): 0/20 frånvarande
→ Nivå 1 θ=0,55 (operativ): 4/20 frånvarande
→ Formatkorrigering (C-gren, P3): 2/20 frånvarande robusta
→ Nivå 2 (trivialitetsdomare, oberoende): 2/2 NON-TRIVIAL
→ Nivå 3: medvetet EJ genomförd (väg 2, PoC-demo)
```

**Slutresultat: 2 automatiskt godkända luckor (Nivå 0+1+2), ej mänskligt verifierade (Nivå 3).**

Dessa är:
1. **local bin4** — SupTech/cloud/blockchain cybersecurity-integrationsgap (OECD [1168], p94,5)
2. **local bin9** — 3D-printing/counterfeit-exploateringsgap (WEF 2020 [572], p99,5, svagare förankring)

**Explicit slutsats:** Det substantiella, oberoende fyndet från denna körning är **90%-konfabuleringsfrekvensen** (D-036-P4), inte antalet luckor som överlevde till slutet. Antalet kvarvarande luckor (2/20) beror starkt på θ-val och formatkorrigering; om θ hade satts lägre (t.ex. 0,60) hade 0 luckor kvarstått. Det är metodiken — att Nivå 1 är nödvändig, och att isolerade agenter systematiskt konfabulerar i gles-zon-kontext — som är det transferbara fyndet.

### Tillägg D-036-P6 — δ-känslighetstest singleton-andel (2026-06-29)

**Bakgrund:** D-036-P1 rapporterade 93% singleton-andel vid δ=0,70 (CosSim-dist thr=0,30) men flaggade att alternativa trösklar ej testats. Samma urvalslogik (1 255 percentil-utvalda chunks, p90, agglomerativ klustring, cosinus-avstånd, average linkage) kördes vid δ∈{0,55, 0,60, 0,65}. Beräkningsvägen verifierades mot D-036-P1:s referenspunkt (kontroll: δ=0,70 → 93,8%, 1 148 clusters, max 7) innan lägre δ-rader tolkades.

**Resultat:**

| δ (CosSim-likhet) | distance_threshold | Singleton-% | Max kluster | n_clusters |
|---|---|---|---|---|
| 0,55 | 0,45 | 73,2% | 19 | 865 |
| 0,60 | 0,40 | 84,8% | 17 | 1 002 |
| 0,65 | 0,35 | 90,0% | 13 | 1 084 |
| 0,70 (original) | 0,30 | 93,8% | 7 | 1 148 |

**Tolkning:** Utfallet hamnar mellan de två pre-registrerade tolkningsgrenarna (>80% vid alla fyra = robust; <50% vid δ=0,55 = artefakt). Mönstret är gradvis sjunkande med lösare trösklar — inte ett plötsligt kollapsande som vore ett tydligt artefakt-tecken. Tre av fyra trösklar (δ≥0,60) ger >80% singletons. Vid δ=0,55 sjunker andelen till 73,2% men singletons är fortfarande klar majoritet (>70%) och maximalt kluster = 19.

**Uppdaterad formulering (ersätter "ej testat" på alla ställen):** Singleton-dominansen avtar monotont och ungefär linjärt med δ (93,8% → 90,0% → 84,8% → 73,2% över δ∈[0,70, 0,55], steg om 0,05). Resultatet stödjer slutsatsen att korpusens geometriska kant är påtagligt fragmenterad snarare än kluster-rik vid samtliga testade trösklar — men styrkan av påståendet avtar gradvis, inte vid en distinkt brytpunkt. "80%-gränsen" (δ≥0,60) är en pre-registrerad tolkningsregel, inte en egenskap i datan själv.

> **Klargörande (2026-07-02, infört 2026-12-22):** Kolumnerna "δ (CosSim-likhet)" och "distance_threshold" i tabellen ovan är samma storhet uttryckt i två enheter (distance = 1 − likhet; 0,70 ↔ 0,30). Detta är en avsiktlig enhetskonvertering för sklearns AgglomerativeClustering, inte två oberoende parametrar och inte ett fel. Noteringen läggs till eftersom en extern granskning (2026-07-02) visade att tabellen kan felläsas som ett enhetsfel.
-----
## D-037 — RAG-kohort & lucka-i-täckning: resultat (väg 2, definition 3)

**Datum:** 2026-06-29
**Kategori:** Resultat / metodutvärdering
**Beslutat av:** Vincent Jansson
**Referens:** D-036 (pre-registrering + precisering P1–P5)

### §1 — Körningsparametrar

| Parameter | Värde |
|---|---|
| Korpus | 7 069 chunks (oförändrat sedan D-017) |
| Embedding-modell | all-MiniLM-L6-v2 (384-dim, L2-norm) |
| Gap-typer | LOCAL (NN-gap) + CENTROID (centroid-gap) |
| Percentiltröskel | p90 (låst i D-036) |
| Stratifiering | 10 bins × 2 typer = 20 regioner |
| RAG-kontext per agent | k=5 grannar + representativ chunk (6 chunks totalt) |
| Generering | GPT-4o, τ=0,7, 20 agenter |
| Nivå 1 θ | θ_match=0,55 (operativ); θ=0,30 rapporteras som referens |
| Nivå 2 | GPT-4o, τ=0,2, oberoende formulerad domare |
| Nivå 3 | EJ genomförd (väg 2, PoC-demo) |

### §2 — Attritionkedja

```
20 regioner (Nivå 0)
→ 20 luckor genererade (RAG, Steg 4)
→ Nivå 1 θ=0,30 (referens, konceptuellt fel riktning): 0/20 frånvarande, 20/20 konfab.
→ Nivå 1 θ=0,55 (operativ): 4/20 frånvarande, 16/20 konfab.
→ Längd/format-korrigering (C-gren, D-036-P3): 2 av 4 omklassificerade → 2/20 robusta
→ Nivå 2 trivialitetsdomare (oberoende): 2/2 NON-TRIVIAL
→ Nivå 3: EJ genomförd
```

**Attrittion: 18/20 (90%) avfärdade som konfabulerade.**

### §3 — Huvud-fynd: 90%-konfabuleringsfrekvens

Det primära resultatet från denna körning är INTE antalet kvarlevande luckor, utan konfabuleringsfrekvensen: 18/20 (90%) agenter, tilldelade en isolerad gles korpus-zon med 5–6 chunks, genererade en lucka som redan täcks någonstans i de 7 069 chunks agenten inte fick se. Detta bekräftar genomförbarhetsanalysens varning (A1/A3, D-036) och kvantifierar den konkret.

**Konsekvens:** Nivå 1 (bred korpussökning) är nödvändig kontroll, inte formalitet. Den är det metodologiskt belastade steget i väg 2.

### §4 — Kvarstående luckor (automatiskt godkänt Nivå 0+1+2, ej mänskligt verifierat)

| Lucka | Källa | Percentil | GAP-text | Nivå 2 | Specificitet |
|---|---|---|---|---|---|
| local bin4 | OECD [1168] | p94,5 | "The potential cybersecurity risks associated with the integration of SupTech applications, cloud computing, and blockchain technology are not addressed." | NON-TRIVIAL | JA — specifikt förankrad i källpassage |
| local bin9 | WEF 2020 [572] | p99,5 | "The risk of 3D printing technology being exploited by malicious cyber actors to create counterfeit products or components is implied but not fully addressed." | NON-TRIVIAL | DELVIS — chunkningsartefakt i ANCHOR, svagare förankring |

### §5 — Deskriptiva observationer (N=2, ej statistiskt)

- Båda kvarvarande är LOCAL gap-typ. CENTROID-typ: 0/10 överlevde (100% konfab.). LOCAL-typ: 2/10 överlevde (80% konfab.). Mönstret är konsekvent men inte statistiskt robust vid detta N.
- Pre-registrerad korrelationsfråga (gap-extremitet vs Nivå 1+2-utfall, Steg 8): **EJ BESVARAD pga attrition**. N=2 möjliggör inte ρ-beräkning. Detta är en metodbegränsning, inte ett nollresultat.
- OECD-källans överrepresentation (8/20 = 40% av regioner, 1,81× efter storleksnormering, loggat D-036-P1): gav 1 av 2 slutluckor. Ingen slutsats om käll-bias möjlig vid N=2.

### §6 — Metodbegränsningar (pre-registrerade + tillkommande)

1. **θ-val styr kraftigt:** vid θ=0,60 hade 0 luckor kvarstått. θ=0,55 är motiverat men inte kalibrerat mot extern referensstandard.
2. **Formatconfounder (P3):** GAP-strängarnas 1-menings-format ger systematiskt lägre CosSim än korpus-chunks. C-gren fullföljd: 2/4 gränsluckor omklassificerade. Kvarstående 2 robusta mot expansion.
3. **Nivå 3 ej genomförd:** klassificeringen "automatiskt godkänd" ≠ "mänskligt verifierad äkta blinda fläck."
4. **δ-känslighetstest genomfört** (se D-036-P6): singletonresultatet (93,8%) vid δ=0,70 verifierat mot δ∈{0,55, 0,60, 0,65}. Singleton-dominansen avtar monotont (93,8% → 73,2%) — gradvis trend, ingen distinkt brytpunkt. Påståendet att gleskantzonen är fragmenterad håller vid samtliga testade trösklar men med avtagande styrka.
5. **N=2 otillräckligt** för korrelationsanalysen pre-registrerad i Steg 8.

### §7 — Slutsats

Väg 2 (RAG-kohort, definition 3 lucka-i-täckning) fungerar som PoC-demonstration av metodkedjan Nivå 0→1→2. Det transferbara fyndet är kvantifieringen av konfabuleringsbenägenheten (90%) i isolerad gles-zon-RAG-generering, och att Nivå 1 eliminerar praktiskt taget alla falsklarm. Två luckor passerar automatisk silning och är kandidater för mänsklig granskning (Nivå 3) i en fullskalig implementation.

## D-038 — ISO/COSO-bytet genomfördes aldrig; korpusstatus permanent

- **Datum**: 2026-06-29
- **Kategori**: Korpus
- **Fråga**: D-019/corpus_manifest reserverade ett framtida byte av ISO 22301/31000/COSO ERM till legitim fulltext ("vid återkomst till Lund"), med D-020 preliminärt reserverat för loggningen. D-020 har sedan använts för ett annat syfte (D_claude-kompletteringsverktyg under kalibreringssweepen), vilket lämnat ISO/COSO-bytet utan tydlig loggad status. D-025 planerades men genomfördes aldrig.
- **Valt alternativ**: Bytet genomfördes ALDRIG. ISO 31000:2018 (33 chunks) och COSO ERM Framework (469 chunks) kvarstår på provisoriska filer genom hela projektets livstid. ISO 22301 är permanent exkluderad (skannad PDF, ingen extraherbar text). Aktiv korpus fastställs DEFINITIVT som **10 dokument, 7069 chunks** — bekräftat konsekvent med D-036-körningens chunk-räkning.
- **Förkastade alternativ**: (1) Fortsätta reservera ett "framtida byte" som aldrig sker — otydlig status som riskerar inkonsekvent tolkning i olika dokument. (2) Exkludera ISO 31000/COSO helt — minskar korpusens bredd utan metodologisk vinst.
- **Motivering**: PoC-rapporten ska gå i tryck med en definitiv korpusbeskrivning. En öppen "väntar på Lund"-flagga som aldrig lösts ut är oacceptabel i en slutgiltig metodbeskrivning — bättre att deklarera begränsningen permanent och tydligt.
- **Påverkar**: corpus_manifest_D018.md (⚠️-formuleringen uppdaterad till permanent-status), PoC-rapport (metodkapitlets korpusavsnitt: 10 dok/7069 chunks är det definitiva talet; ISO 31000/COSO-begränsningen deklareras explicit).
- **Beslutat av**: Vincent Jansson

---

## D-039 — H7 delvis adresserad: ytlig textstatistik-kontroll

- **Datum**: 2026-07-02
- **Kategori**: Validering / H7-confounder
- **Fråga**: Förklaras rho(instability, AnomalyScore)=+0.260 (D-035) av ytlig textstatistik (ordlängd, meningsantal, andel sällsynta ord) snarare än begreppsmässig novelty? (Hypotes H7, research_open_problems_v1_4, novelty_concepts_v4 §11)
- **Metod**: Ren deskriptiv analys på befintlig D-035-data (resample_run_20260627T182541Z_complete.json, 700 scenarier, fyra τ-punkter). Inga nya API-anrop. Inga ändringar i instability-formeln. Textstatistik: word_count, avg_word_length, sentence_count, rare_word_fraction (wordfreq(en) < 1e-5). Spearman ρ mot INSTABILITY och mot ANOMALYSCORE separat, med 95%-CI. Skript: analysis/h7_surface_stats.py.
- **Resultat (N=700)**:

  | Textstatistik | rho(stat,instab) | 95%-CI | rho(stat,anom) | 95%-CI |
  |---|---|---|---|---|
  | word_count | +0.133 | [+0.059, +0.205] | +0.024 | [-0.051, +0.097] |
  | avg_word_length | -0.089 | [-0.162, -0.015] | -0.119 | [-0.192, -0.045] |
  | sentence_count | -0.106 | [-0.179, -0.032] | -0.076 | [-0.149, -0.002] |
  | rare_word_fraction | -0.080 | [-0.153, -0.006] | +0.061 | [-0.013, +0.134] |

  max|rho(stat, instability)| = 0.133 (svag, tröskel 0.35). max|rho(stat, AnomalyScore)| = 0.119 (svag).

- **Tolkning (pre-registrerad mönstermatchning)**:
  MÖNSTER: Alla |ρ| < 0.15 mot BÅDA målvariabler.
  Ytlig textstatistik förklarar inte H-I:s rho(instability, AnomalyScore)=+0.260 på ett enkelt sätt. Noterbart: word_count har en liten positiv association med instability (+0.133) — längre scenarier är marginellt svårare att återskapa exakt, vilket är begripligt men inte dominerar signalen. De fyra textstatistikvariablerna kan sammantaget inte förklara den observerade positiva korrelationen som ett rent formatartefakt.
- **Status H7**: Kvarstår formellt öppen (fullständig stängning kräver cross-embedding-replikation eller mänsklig bedömning av begreppsmässig nyhet), men DENNA specifika och enkla confounder-förklaring är kraftigt försvagad. Rapporten kan rapportera H7 som "partial address: ytlig textstatistik utesluten som primär förklaring."
- **Påverkar**: research_open_problems_v1_4.md (H7 uppdateras med delresultatet), novelty_concepts_v4 §11 (H-I:s brasklapp kompletteras), PoC-rapport diskussionskapitel (H-I:s begränsningsavsnitt).
- **Beslutat av**: Vincent Jansson

---

## D-040 — Rättelse: θ_absens jämfördes med AnomalyScore på fel skala

- **Datum**: 2026-12-22
- **Kategori**: Mätfel / rättelse av rapporterat resultat
- **STATUS: GODKÄNT av Vincent 2026-12-22.**
- **Fråga**: Stöder data påståendet att 9 av 10 topprankade scenarier ligger i korpusens glesa område (`novel_fraction_at_k` = 0,9, D-031), och att SVB-target gör det (relativ corpus-novelty > 0,98)?
- **Felet**: θ_absens = 0,30 är kalibrerad som cosine-likhet: frånvarande om max CosSim < 0,30 (D-017, glossar_v5). `validation/proxy_bundle.py` jämför den i stället med AnomalyScore = 1 − max CosSim (`anomaly_score >= theta_absens`). Villkoret blir då max CosSim ≤ 0,70. På AnomalyScore-skalan motsvaras θ_absens av 0,70, inte 0,30. Samma typ av riktningsfel rättades i RAG-spåret (D-036-P2).
- **Omräkning**: Ingen ny körning och inga API-anrop. AnomalyScore per scenario är avläst ur de sparade dashboard-filerna. Avläsningen återger de ursprungliga 9/10 (D-031) och 10/10 (D-029).

  | Villkor, topp 10 på N(j) | D-031 (ren) | D-029 (reparsad) |
  |---|---|---|
  | max CosSim ≤ 0,70 (som i koden) | 9/10 | 10/10 |
  | max CosSim < 0,55 (under θ_match) | 3/10 | 2/10 |
  | max CosSim < 0,30 (θ_absens enligt D-017) | **0/10** | **0/10** |

  Alla rankade scenarier i D-031 (N = 29): 28 / 5 / 0. AnomalyScore i topp 10 ligger mellan 0,293 och 0,484.
- **SVB-target**: Relativ corpus-novelty jämför target med körningens bästa scenario, inte med korpusens täthet. Värdet 0,9892 innebär att cirka 76 av 7 069 chunks ligger minst lika nära target som det bästa scenariot. Närmaste chunk (Allianz) har CosSim 0,6387, över θ_match. Måttet stöder inte att target ligger glest. D-024 konstaterade redan att SVB-mekanismens makrokontext finns i korpusen.
- **Beslut**: (1) 9/10 och 10/10 dras tillbaka som belägg för gleshet men står kvar i D-029 och D-031. (2) Rapporten redovisar alla tre villkoren. (3) Påståendet att SVB-target ligger i korpusens glesa område stryks. (4) Koden rättas.
- **Förkastade alternativ**: Behålla 0,30 på AnomalyScore-skalan som egen gräns: den är inte kalibrerad för det och ligger på dedupliceringströskeln. Välja en ny gräns efter utfallet: strider mot förregistreringen.
- **Brasklapp**: Rättelsen görs efter att utfallet setts. Den inför ingen ny tröskel, och den försvagar projektets påstående. Trösklarna är kalibrerade på textpar, medan AnomalyScore tar maximum över 7 069 chunks. 0/10 betyder därför inte att scenarierna är täckta av korpusen, bara att frånvaro inte är visad.
- **Påverkas inte**: ρ för N(j) och H-I, diversitet D, RAG-kohortens 90 %, baseline-jämförelserna. Inget av dem använder tröskeln på AnomalyScore.
- **Påverkar**: `validation/proxy_bundle.py`, `validation/backtester.py` (kommentar), `viz/dashboard.py` (tröskellinjen), rapportens abstract, §3.2 och §4.4.
- **Beslutat av**: Vincent Jansson
