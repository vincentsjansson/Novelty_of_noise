
/
Claude finished the response
nu har jag uppdaterat mina dokument innan jag ska börja med projektet se om du kan hitta något jag borde lösa innan jag börjar koda. jag försöker göra mitt projekt robust innan jag börjar jobba med det.

17:58

Identifierade kritiska metodologiska spänningar och kalibreringsproblem
Identifierade kritiska metodologiska spänningar och kalibreringsproblem
Dokumentationsdisciplinen här är ovanligt stark — beslutslogg, glossar, den ärliga nedgraderingen av "Shannon-entropi", embedding-karakteriseringen som gate. Det är inte där problemen sitter. De sitter i att flera saker du redan bockat av som lösta inte hänger ihop med varandra när man läser dem som ett system. Här är det som fortfarande är bärande och oavklarat, i den ordning jag skulle ta det.

1. KRITISK — N(j) mäter inte din låsta definition av novelty.
Din operationella definition (D-001) är corpus-baserad: Novelty(s_j|C) = (1 − max CosSim(e_j, e_d)) · Coherence. Men systemet rankar efter N(j) = (1 − P(j)) · σ(α·φ(j) − β), som aldrig rör korpusen C och aldrig rör coherence. Glossaret och konceptdokumentet påstår att "N(j) är en operationalisering av AnomalyScore" — men AnomalyScore = 1 − max CosSim(C). Att likställa dem antar att generationsfrekvens ≈ avstånd-från-korpus, vilket är exakt den konflation M5 varnar för. Följden: D-001, den definition du låst som den definitionen, beräknas ingenstans som en sammanhängande rankningsstorhet. Du har en definition, en helt annan implementerad metrik, och en påstådd brygga mellan dem. Detta måste avgöras före scorer.py: antingen ska rankningen faktiskt innehålla AnomalyScore (korpusavstånd), eller så degraderar du N(j) explicit från "novelty-definitionen" till "en billig ensemble-intern proxy vi testar mot corpus-definitionen". Båda är ärliga. Att låta dem glida ihop är inte.

2. KRITISK — brusfiltret flaggar enstaka hög-temp-träffar som maximalt novela, tvärtemot din uttalade design.
Räkna på det med dina egna värden (α=5, β=0.5, ε=0.01, n_hög=12). En enda chaos-pilot som genererar ett scenario, noll i låg-kohorten: φ = 0.083/(0.083+0.01) = 0.89 → σ(5·0.89 − 0.5) ≈ 0.98 → N ≈ 0.97. Jämför med ett scenario som tre chaos-piloter och en auditor genererade: φ = 0.49 → σ ≈ 0.87. Formeln belönar alltså den brusiga engångsträffen över det bättre belagda scenariot, eftersom varje låg-kohort-kontaminering drar φ mot noll. Konceptdokumentet säger ordagrant att en enstaka träff inte ska ge hög novelty — det motsägs av parametrarna. ε på 0.01 är bara ett division-med-noll-skydd och ger ingen shrinkage. Behandla ε som en explicit pseudoräkning/shrinkage eller lägg in ett count-golv, och kalibrera det (M3). Dessutom: med n=12 i vardera ytterkohort är φ för det mesta brus dominerat av {0, ±0.89}, vilket betyder att din egen PoC-fråga ("kör två gånger, få samma top-20") sannolikt får svaret nej by construction. Höj antalet agenter per kohort rejält — kostnaden är trivial, eftersom dina 500 kr äts av kalibreringens ~1000 anrop, inte av huvudkörningens 50.

3. HÖG — alla dina cosine-trösklar lever i samma hoptryckta MiniLM-geometri och begränsar varandra.
Du har fyra trösklar (δ för dedup, θ_absens, θ_match, θ_novelty) i ett anisotropiskt rum där "allt är 0.3–0.7 likt". δ = 0.85 stänger förmodligen av dedupliceringen helt om MiniLM lägger parafraser på 0.6–0.7 — då deflateras alla frekvenser, (1 − P) ≈ 1 för i princip allt, och sällsynthetsfaktorn slutar diskriminera. Embedding-karakteriseringen (som du klokt kör först) måste mata alla fyra trösklarna, inte bara θ_absens/θ_match, och du måste verifiera att en konsistent uppsättning ens existerar. Specifikt om Basel III: du har lagt regelverket som bokstavligen modellerar duration- plus run-risk i korpusen C, och valt en bank-run som event. Att target hamnar < 0.5 mot Basel III-sammanfattningen är i reell farozon — och ditt eget protokoll säger då att du måste byta event eller korpus. Konfrontera det innan du laddar ner korpusen, inte efter. (Mindre: θ_novelty i glossaret och θ_absens i protokollet ser ut att vara samma tröskel under två namn — slå ihop dem.)

4. HÖG — baseline-jämförelsen är delvis riggad, och den informativa jämförelsen är uppskjuten.
Den naiva baselinen rankar efter frekvens; systemet rankar efter sällsynthet; ni testar på ett sällsynt target. Att sällsynthets-rankning slår frekvens-rankning på ett sällsynt objekt är nästan tautologiskt och säger ingenting om temperaturmaskineriet. Ablationerna (ta bort temperaturvariationen, ta bort skevhetstermen) är testet av hypotesen — och de är skjutna till fullskalig fas. Dra in minst en i PoC:n: kör alla agenter vid ett enda mellan-τ och se om kohort-strukturen faktiskt tillför något. Och: Isolation Forest beräknar korpusavstånds-anomali, alltså din låsta definition, mer direkt än N(j) gör. Om IF slår N(j) på att hitta SVB-scenariot är det ett meningsfullt negativt resultat om kärnhypotesen — inte en fotnot. Rama in backtestet så att en förlust mot IF är ett tillåtet och informativt utfall.

5. HÖG — prompten leder vittnet mot svaret, och de två prompterna är olika.
main.py har en generisk BCM-prompt; protokollets prompt (avsnitt 4) är finansspecifik: "rapidly threaten the solvency or continuity of a financial institution", "cascading, systemic". Den finansiella prompten pekar agenterna rakt mot bank-soliditet — det blåser upp skenbar recall ovanpå den utfalls-confound du redan erkänt (modellerna känner SVB). Det är två olika läckor. Synka prompterna, bestäm vilken som är prompten, och använd den generiska för ett ärligt discovery-test.

6. MEDEL men billigt — projektinstruktionerna pekar på döda filer.
project_instructions_2.md (v1.1) listar glossar_v1.pdf, experiment_protokoll_v1.pdf, claude_code_prompt_v2.md och .docx-versioner — allt ersatt av v2/v3/.md. Dess tabell över öppna beslut är från före D-006–D-009 och säger fortfarande "entropy-kurvan". Det här är filen du klistrar in först i varje Claude Code-session, så föråldrade pekare blir motstridiga signaler — exakt den failure-mode D-004 och D-006 fattades för att döda. Uppdatera den innan första sessionen. Mindre i samma anda: claude_code_prompt_v3 Step 3 säger fortfarande "beräknar Shannon-entropi H(τ)" inuti dokumentet vars egen header annonserar omdöpningen (D-007-brott). Och Modul 6:s sampled-token-mått, beräknat över poolade token-frekvenser, mäter mest Zipf-fördelad vokabulär — inte temperatur, och kan vara nära platt över τ. Den top_logprobs-baserade per-steg-entropin du arkiverat som "framtida" är tillgänglig nu och är ett bättre PoC-mått; D(τ) som primärt underlag är fortsatt rätt.

Om jag måste peka på en sak: #1. De andra fem fixas med kalibrering och redigering — #1 är konceptuellt och avgör vad scorer.py överhuvudtaget beräknar och vad du har rätt att påstå att du hittat.

Vill du att jag skriver beslutslogg-poster (D-010 och framåt) för de här, så att de hamnar i ditt spår på samma sätt som resten av projektet?

ja tack

18:11

Strukturerade sju beslutsloggposter för projektets öppna designfrågor
Strukturerade sju beslutsloggposter för projektets öppna designfrågor
Här är de sju posterna. (Sex frågor, men #6 innehöll två separerbara beslut — instruktionsfil-/terminologistädning och en uppgradering av token-måttet som faktiskt reviderar D-007 — så de fick var sin post, i linje med din ett-beslut-per-post-disciplin.)

Jag har följt ditt exakta schema. Två saker att notera: de konceptuellt bärande posterna (särskilt D-010 och D-016) är skrivna som FÖRSLAG med A/B-val, eftersom ditt eget protokoll (2.1) säger stoppa och vänta på beslutsfattaren — de ska inte räknas som fattade förrän du valt. Städposterna (D-015) har ingen designvalspunkt och kan tillämpas direkt efter granskning. Och D-016 reviderar D-007, så D-007 bör få en REVIDERAD AV D-016-rad tillbaka när du committar.


Created a file, read a file
Created a file, read a file
Två saker innan du committar dem:

D-010 och D-016 är de enda som faktiskt kräver ett val av dig — resten är procedur eller städning. Tar du Option A på D-010 (separera N(j) från definitionen) faller en del av D-011 på plats automatiskt, eftersom N(j) då blir en signal som testas snarare än en definition som måste vara perfekt. Tar du Option B blir omkalibreringen i D-011 viktigare, inte mindre.

Ordningsföljden de bör fattas i: D-010 först (den avgör vad scorer.py ens beräknar), sedan D-012 (trösklarna, eftersom Basel III-frågan kan tvinga fram ett korpus- eller embedding-byte som påverkar allt nedströms), därefter resten. D-015 kan du tillämpa direkt.

Säg till om du vill att jag tar nästa steg på någon av dem — t.ex. skriver om den faktiska glossar- och novelty_concepts-texten för D-010, eller sätter upp M3-sensitivity-analysis-steget som D-011 hänvisar till.


Beslutslog d010 d016
Document · MD 
jag vill att du uppdaterar alla dokument lägger dem i denna chatten och så jag kan byta ut dokumentet i projektet om det är det som ska göras för att sen börja koda. men kolla mot min project briefing så att vårt scope inte har driftat så att min idé fortfarande håller hyfsat

18:23

Värderade projektets vetenskapliga integritet före dokumentuppdatering
Värderade projektets vetenskapliga integritet före dokumentuppdatering
Jag tog scope-kontrollen först, eftersom det är den som avgör om det ens är värt att städa dokumenten. Kortversionen: idén håller — men den har mognat, inte driftat, och du bör äga den skillnaden medvetet innan du kodar.

Mot briefingen. Kom ihåg att briefingen redan är stämplad icke-normativ (D-004), så "drift från briefingen" är delvis avsiktlig. Den rätta frågan är om kärnidén överlevt, och det har den. Varje avvikelse är antingen en nedgraderad överdrift eller tillagd rigor — inget av det rör själva mekanismen:

"unknown unknowns / Black Swans / fat-tail" → corpus-novelty relativt C (D-001). Smalnat, medvetet (C1/H5). Briefingens operativa avsikt — hitta det 5×5-matriser missar — lever kvar.
"modulating temperature (entropy)" → sampling temperature, inte entropi (D-007). Korrigerad term, identisk mekanism.
domänagnostisk över sex domäner → domänportabel, demonstrerad i BCM (M1). Smalnat för PoC, full bredd kvar i Tillägg.
N = A × C × I → PoC kör N(j); A × C × I skjuts till fullskala (H2). Nedskalat.
thermodynamic cohorts → temperaturkohorter, namnen kvar som kommunikativa labels. Omdöpt, inte borttaget.
Allt det här är register-skifte från "vi kommer att upptäcka" till "vi testar om". Det är exakt rätt rörelse för en thesis och för 4C/akademiska granskare. Kärnan — temperaturvarierad ensemble, brus som generativ motor, sällsynta-men-skeva scenarier, temporal backtesting, BCM först — står oförändrad i alla nuvarande dokument.

Det enda du måste äga medvetet innan du kodar: mina kritiker tillsammans gör din egen tes falsifierbar. D-010 (N(j) blir en testad signal, inte definitionen) plus D-013 (ablation + tillåten IF-förlust) sätter upp en PoC där huvudpåståendet — "temperaturdrivet brus är en upptäcktsmotor" — kan komma ut falskt. Det är inte drift; det är integritet, och din egen Byggplan säger ordagrant att PoC:n finns till för att avslöja vad som är fel med hypotesen. Men: behåll det djärva påståendet uttalat i glossar/README/concepts ("vi hypotiserar att temperaturvarierade ensembler surfar corpus-novela scenarier som konsensus- och avståndsmetoder missar"). En thesis som bara radar upp fyra adresserade validitetshot utan en ryggrad läses som defensiv. Djärvt påstående + ärligt test + ärligt utfall är den starka formen — och idén bär den.

Varför jag inte dumpar alla omskrivna dokument i den här svarsturen. D-010 är gångjärnet. Den ändrar framingen i nästan varje dokument — glossar (N(j)- och AnomalyScore-posterna), novelty_concepts (avsnitt 5 och 8), protokollet (vad backtestern jämför), Byggplan (vad scorer.py beräknar), prompten. Och det är ditt beslut, inte mitt — hela din beslutslogg-apparat finns till för att förhindra att en AI tyst bestämmer arkitekturen. Om jag skrev om åtta dokument i Option A:s bild skulle jag fatta ditt största beslut genom fullbordat faktum. Det gör jag inte. Samma sak med D-016 (ja/nej på top_logprobs).

Så jag behöver exakt tre bekräftelser, sen levererar jag allt korrekt i ett svep:

D-010 → Option A (rekommenderat). A behåller dina två rankningar, undviker en ny okalibrerad funktionsform, och gör N(j) till en testbar hypotes mot D-001. Option B fäller in AnomalyScore i rankningen och kollapsar då mot Isolation Forest — du tappar det som gör systemet distinkt. Vill du ha B säger du bara det.
D-016 → ja (uppgradera token-måttet till top_logprobs per-steg-entropi nu, inte "framtida").
D-011–D-014 → kör som skrivna (procedurbeslut, ingen gaffel — bekräfta bara).
När du svarat skriver jag om: project_instructions (→ v1.2), glossar (→ v3.0), experiment_protokoll (→ v3.0), Byggplan (→ v3.0), claude_code_prompt (→ v4), critical_resolutions och research_open_problems (statusuppdateringar), plus beslutslog med D-010–D-016 inlagda. novelty_concepts är .docx — den bygger jag om som riktig Word-fil, inte markdown. Allt hamnar här som färdiga filer att byta in.

Vill du att jag kör på A + ja + kör, eller har du invändningar mot någon av dem först?

A

ja
är jättebra det enda är att jag behöver förklaring på basel-III och ablation. ge mig det innan du skriver dokumenten och sen så ger jag bekräftelse prompt på att skriva dokumenten okej?
18:36
Absolut. Här är de två förklaringarna.

Basel III — varför det är ett problem

Basel III är det internationella regelverket för hur banker ska hantera likviditetsrisk och kapital. Det innehåller specifikt LCR (Liquidity Coverage Ratio) och NSFR (Net Stable Funding Ratio) — regler som säger att banker måste hålla tillräckliga likvida tillgångar för att klara ett stressscenario med snabba uttag, och att de inte får finansiera långsiktiga tillgångar med kortsiktig funding.

SVB:s exakta mekanism var: långsiktig obligationsportfölj (duration mismatch) + koncentrerad insättarbas + snabba uttag = konkurs. Det är ordagrant det som Basel III LCR/NSFR är designat att modellera och förebygga.

Det praktiska problemet: du ska verifiera att din SVB-target-beskrivning inte finns i korpusen (CosSim < θ_absens). Men om Basel III-sammanfattningen i korpusen pratar om duration mismatch, run-risk och likviditetsstress kan embeddings sätta target och Basel III-texten ganska nära varandra — kanske CosSim 0.55–0.70. Då bryter absens-kravet, och du måste antingen byta korpusdokument, precisera vilken del av Basel III du inkluderar, eller justera påståendet från "frånvarande" till "underrepresenterat". Poängen är: mät det innan du bygger hela pipelinen, inte efteråt.

Ablation — vad det är och varför du behöver en i PoC

En ablation är ett experiment där du tar bort en komponent ur systemet och kör annars identiskt, för att se vad just den komponenten tillför.

Din kärnhypotes är att temperaturvariationen är det som gör att systemet hittar corpus-novela scenarier. Men just nu jämför du mot en naiv baseline som rankar efter frekvens och en Isolation Forest som inte ens kör LLM. Ingen av dem isolerar temperaturkomponenten.

Den relevanta ablationen: kör alla dina agenter vid ett enda τ-värde (innovators-τ, alltså mittenvärdet) — samma antal anrop, samma prompt, ingen kohortstruktur. Jämför diversitet och top-20 mot den fulla kohort-körningen. Om resultaten är nästintill identiska visar det att temperaturspridningen inte tillför något — det är bara mängden LLM-anrop som driver discovery, inte kohort-mekanismen. Om kohort-körningen ger genuint annorlunda och bättre belagda scenarier har du data som stödjer hypotesen. Det är PoC-fråga 1 med ett skarpt svar, inte ett kvalitativt intryck.

Varför det är viktigt: utan den ablationen kan en granskare alltid säga "du hade lika gärna kunnat köra 50 anrop vid τ=0.7 och rankat efter frekvens." Med den har du en siffra som svarar på den invändningen.

Är det klart? Om ja — skriv bekräftelse så kör jag dokumenten direkt.

ja nu kan du skriva dokumenten

18:37
Bra. Jag läser alla källfiler först för att skriva mot exakt nuvarande innehåll, inte mot vad jag tror att de säger.


Read all current project files to write accurate updated versions
Read all current project files to write accurate updated versions
Nu skriver jag alla filer. Börjar med markdown-filerna, sedan novelty_concepts.docx sist.


Created 6 files, ran a command
Created 6 files, ran a command
Nu critical_resolutions och research_open_problems — dessa behöver bara statusuppdateringar, inte omskrivningar.


Edited 5 files, ran 2 commands
Edited 5 files, ran 2 commands
Nu research_open_problems — uppdatera statusar för C4, H4, M3 och lägg till ny rad för D-010/D-011:


Edited 5 files
Edited 5 files
Nu novelty_concepts.docx — den enda Word-filen. Två ändringar: avsnitt 5 (ta bort "operationalisering"-påståendet, lägg till shrinkage) och avsnitt 8 (klarlägg relationen N(j) vs N_risk).


Ran 3 commands
Ran 3 commands
Alla nio filer klara. Levererar dem.


Presented 9 files
Presented 9 files
Alla nio filer. Här är vad du byter ut och vad du behåller oförändrat:

Byt ut (nya versioner):

project_instructions_2.md → v1.2
beslutslog.md → innehåller nu D-001 t.o.m. D-016
glossar_v2.md → ersätt med glossar_v3.md
novelty_concepts.docx → ny Word-fil
experiment_protokoll_v2.md → ersätt med experiment_protokoll_v3.md
NoveltyOfNoise_Byggplan.md → v3.0
claude_code_prompt_v3.md → ersätt med claude_code_prompt_v4.md
critical_resolutions_W1_W4.md → v1.2
research_open_problems.md → v1.2
Behåll oförändrat:

Project_briefing.pdf — fryst artefakt (D-004), inget att byta
En sak att tänka på innan du öppnar Claude Code: de enda öppna besluten kvar är de fyra i beslutsloggens sluttabell — τ-lås, M3-kalibrering, trösklarna och Basel III-absensen. Alla fyra avgörs av empiriska mätningar i Fas 0, inte av fler designdiskussioner. Koden är nu redo att skrivas.


Project instructions 2
Document · MD 

Beslutslog
Document · MD 

Glossar v3
Document · MD 

Novelty concepts
Document · DOCX 

Experiment protokoll v3
Document · MD 

Noveltyofnoise byggplan
Document · MD 

Claude code prompt v4
Document · MD 

Critical resolutions w1 w4
Document · MD 

Research open problems
Document · MD 
toppen fortfarande så jag inte förstår vad basel III är är det min corpus eller en del i min corpus och vad är skillnad mellan corpus och baseline?

20:38
Enkla svar på båda.

Basel III — vad det är

Basel III är ett internationellt regelverk som bestämmer hur banker måste hantera sin likviditet och sitt kapital. Det är skrivet av en kommitté av centralbanker och finansregulatorer och gäller i praktiken alla stora banker globalt. Det relevanta för dig är att det innehåller regler som specifikt säger att banker måste ha tillräckliga likvida tillgångar för att klara snabba uttag, och att de inte får finansiera långsiktiga tillgångar med kortsiktig inlåning.

I ditt projekt är Basel III ett dokument som du funderar på att lägga i din korpus — alltså en av källtexterna som systemet ska generera scenarier "utanför". Problemet är att Basel III råkar beskriva precis den mekanism som orsakade SVB-kollapsen (duration mismatch + run-risk), vilket betyder att ditt target-scenario kanske inte är frånvarande i korpusen om Basel III ligger där. Det är därför du måste mäta det innan du låser korpusen.

Corpus vs baseline — vad är skillnaden

De är samma sak i ditt projekt. Du använder båda orden men menar en sak: den samling källdokument som du definierar som "känd kunskap" före cutoff-datumet T.

Konkret i ditt fall: WEF Global Risks Report 2022, ISO 22301, och eventuellt Basel III-dokument från ≤ 2022. Det är din corpus. Det är din baseline. Samma mängd dokument, två ord för den.

Distinktionen som faktiskt spelar roll i ditt projekt är en annan: skillnaden mellan korpusen C och baselinesystemet i backtestet. Korpusen är dokumentsamlingen du mäter novelty mot. Baselinesystemet är de alternativa metoder du jämför ditt system mot — naiv singelmodell, Isolation Forest, platt-τ-ablation. De är helt separata saker, men tyvärr heter den ena "baseline corpus" och de andra "baselines", vilket skapar förvirring. I dina dokument används "baseline corpus" konsekvent för dokumentsamlingen och bara "baselines" för jämförelsemetoderna, så det är korrekt — men det är värt att hålla isär dem mentalt.

så man håller isär dem för de tillhör olika processer?

20:40
Precis. Enklaste sättet att tänka på det:

Korpusen tillhör mätprocessen — det är linjalen du mäter novelty med. Allt som är långt från korpusen är corpus-novelt. Den används av embedder, scorer och backtester för att beräkna AnomalyScore.

Baselinesystemen tillhör utvärderingsprocessen — de är konkurrerande metoder du jämför ditt system mot för att visa att det tillför något. De kör samma uppgift som ditt system men på ett enklare sätt.

Så flödet är: agenter genererar scenarier → korpusen används för att mäta hur novela de är → baselinesystemen används för att avgöra om ditt system hittade dem bättre än alternativen.

De berör varandra bara på ett ställe: Isolation Forest-baselinen byggs faktiskt på korpusen (den tränas på embeddings av korpusdokumenten för att hitta avvikelser). Men det är fortfarande två separata roller — korpusen är mätstickan, IF är en konkurrerande metod som råkar använda samma mätsticka.

okej topp så nu är mitt projekt färdiguppdaterat redo att börja koda ?

20:41
Nästan — en sak kvar innan du öppnar Claude Code.

Du har fyra öppna beslut i beslutsloggen som inte kan fattas i förväg eftersom de kräver empiriska mätningar. Men du behöver veta att de kommer att stoppa dig mitt i Fas 0 och kräva ditt beslut innan koden får fortsätta:

Trösklarna (δ, θ_absens, θ_match) — låses efter att embedding_characterization.py kört och visat dig fördelningarna
Basel III-beslutet — låses direkt efter ovanstående, baserat på uppmätt CosSim mot target
τ-värdena — låses efter att entropy_curve.py kört och visat dig D(τ)-kurvorna
α, β, ε, k, m — låses efter sensitivity analysis i Fas 2
Det är inte ett problem — det är designat så. Claude Code kommer att stoppa och fråga dig vid varje av dessa punkter, du fattar beslutet, det loggas som D-017, D-018 osv, och sedan fortsätter koden. Din beslutslogg slutar på D-016 just nu och nästa beslut du fattar blir D-017.

Ordningen du kör Fas 0 i är låst:

Bygg embedder (Modul 2) — behövs för allt annat
Kör embedding-karakterisering → fatta tröskel- och Basel III-beslut
Bygg runner (Modul 1) med top_logprobs-stöd
Kör entropy-kurvan → fatta τ-beslut och lås config.py
Annars är projektet redo. Dokumenten är konsistenta, besluten är spårade, terminologin är ren och ordningsföljden är klar. Kör på.

okej men jag borde lägga min beslutslogg.md i min mapp va? innan jag lägger in alla prompts alltså project instructions2  och claude promt v3

20:43
Ja, exakt rätt tänkt. Ordningen är:

Lägg beslutslog.md i projektmappen
Kör git init + första commit (så tidsstämpeln finns)
Klistra in project_instructions_2.md i Claude Code-sessionen
Klistra in claude_code_prompt_v4.md
Anledningen till att beslutsloggen måste ligga på disk innan du klistrar in prompterna är att Claude Code i Step 0.5 kör:

bash
cp beslutslog.md novelty_of_noise/beslutslog.md
Om filen inte finns där misslyckas det kommandot, och om den saknas från git-historiken tappar du tidsstämpeln som är hela IP-argumentet.

En sak till — det är claude_code_prompt_v4 du ska använda, inte v3. V3 är ersatt.

ja såklart okej guida mig genom dessa första steg så jag inte gör något knasigt nu i början

20:44
Okej. Steg för steg, ett i taget.

Steg 1 — Skapa projektmappen

Bestäm var på din dator projektet ska ligga. Öppna en terminal och kör:

bash
mkdir -p ~/projekt/novelty_of_noise
cd ~/projekt/novelty_of_noise
(Byt ut ~/projekt/ mot valfri sökväg om du vill ha det någon annanstans.)

Steg 2 — Lägg in beslutsloggen

Kopiera den nedladdade beslutslog.md till mappen. Antingen via Finder/Utforskaren, eller i terminalen:

bash
cp ~/Downloads/beslutslog.md ~/projekt/novelty_of_noise/beslutslog.md
Verifiera att den finns:

bash
ls -la
Du ska se beslutslog.md i listan.

Steg 3 — Git-initiering och första commit

bash
git init
git add beslutslog.md
git commit -m "Initial scaffold — beslutslog D-001 t.o.m. D-016"
Det här är din tidsstämpel. Kolla att det gick bra:

bash
git log --oneline
Du ska se en rad med din commit.

Steg 4 — Koppla till GitHub (valfritt men rekommenderat)

Skapa ett privat repo på GitHub, kopiera URL:en, kör sedan:

bash
git remote add origin https://github.com/DITTNAMN/novelty_of_noise.git
git push -u origin main
Om du inte vill göra det nu är det okej — tidsstämpeln finns lokalt redan.

Steg 5 — Öppna Claude Code

Nu och inte tidigare. Kör:

bash
claude
Första meddelandet du skickar är hela innehållet i project_instructions_2.md — klistra in det rakt av. Vänta på att Claude Code bekräftar att den läst och förstått. Sedan klistrar du in claude_code_prompt_v4.md.

Berätta när du är klar med steg 3 så går vi vidare om något krånglar.



Fable 5 is temporarily unavailable.
Learn more(opens in new tab)





Claude is AI and can make mistakes. Please double-check responses.


Beslutslog · MD
Embracing the Novelty of Noise — Besluts-logg
Levande dokument. Uppdateras direkt när beslut fattas — aldrig retroaktivt. Varje ändring bevarar tidigare beslut — aldrig tysta överskrivningar.

Schema per beslut
ID: D-XXX (sekventiellt, aldrig återanvänt)
Datum: YYYY-MM-DD
Kategori: Arkitektur / Metod / Terminologi / Kalibrering / Korpus / Infrastruktur
Fråga: Vad behövde beslutas?
Valt alternativ: Vad valdes?
Förkastade alternativ: Vad övervägdes men valdes bort?
Motivering: Varför detta alternativ?
Påverkar moduler: Vilka filer/moduler berörs?
Beslutat av: Projektägare + AI-kollaboratör / Claude Code
D-001 — Operationell definition av novelty
Datum: 2026-06-15
Kategori: Metod
Fråga: Hur definieras 'novelty' operationellt i projektet?
Valt alternativ: Corpus-novelty: Novelty(s_j | C) = (1 − max CosSim(e_j, e_d)) · Coherence(s_j), där C är baseline-korpusen.
Förkastade alternativ: Black Swan-framing (Taleb), 'unknown unknown', 'fat-tail event'
Motivering: Mest defensibel definition. Kan formaliseras, mätas och falsifieras. Övriga begrepp är oförenliga med sampling-baserad metod och fångas omedelbart av expert-reviewer.
Påverkar moduler: scorer.py, backtester.py, README.md, alla formella texter
Beslutat av: Projektägare + AI-kollaboratör
D-002 — Empirisk entropy-kalibrering av τ-värden före config-lås (GPT-4o)
Datum: 2026-06-15
Kategori: Kalibrering
Fråga: config.py specificerar τ = 0.2 / 0.7 / 1.3. Dessa ska motiveras empiriskt, inte intuitivt. Ska kalibreringen (Modul 6 / entropy_curve) köras innan pipelinen byggs, och i så fall hur — givet att Shannon-entropi H(τ) kräver token-logprobs som bara GPT-4o exponerar?
Valt alternativ: Entropy-kalibrering körs FÖRE config.py låses, som första kodaktivitet (Modul 6 flyttas från Fas 3 till Fas 0/1). Omfattning:
Token-mått — full kurva, endast GPT-4o. För τ ∈ {0.1, 0.3, 0.5, 0.7, 0.9, 1.1, 1.3, 1.5, 1.7, 2.0}, N=50 samplingar per τ. Beräknas som per-steg-entropi via top_logprobs (topp-20 kandidater per position) — se D-016 för reviderad namngivning.
D(τ) — full kurva, BÅDA modellerna. Semantisk diversitet D(τ) = mean pairwise cosine distance mäts på outputs för både GPT-4o och Claude Sonnet, eftersom D inte kräver logprobs.
τ-värdena för Auditors/Innovators/Chaos Pilots låses i config.py FÖRST efter att kurvorna är producerade, motiverade av var kurvorna visar låg/medel/hög-regimer samt var marginalavkastningen planar ut.
Förkastade alternativ: (a) Provisoriska värden som låses senare. (b) Full Shannon-entropi på båda modellerna — tekniskt omöjligt. (c) Minimal sondering.
Motivering: W2-A är en CRITICAL-svaghet. Att köra kalibreringen först gör τ-valen till ett empiriskt resultat istället för ett antagande.
KÄND BEGRÄNSNING: De låsta τ-värdena motiveras primärt av GPT-4o:s kurva. D(τ)-kurvan för Claude används som korskontroll. Per-modell-kalibrering skjuts till fullskalig fas.
Påverkar moduler: analysis/entropy_curve.py, config.py, agents/runner.py, Byggplan, PoC-rapport
Beslutat av: Projektägare + AI-kollaboratör
REVIDERAD AV D-007, D-016: Token-måttets namngivning och implementation korrigerad. Se D-007 och D-016.
D-003 — Baseline-implementationer som explicit byggsteg
Datum: 2026-06-15
Kategori: Metod
Fråga: C2 kräver att systemet slår minst en baseline. Hur och var byggs baselines?
Valt alternativ: Baselines byggs som validation/baselines.py med: (1) naiv singelmodell — Claude Sonnet τ=1.3, inga kohorter, rankad efter generationsfrekvens; (2) Isolation Forest över embeddings av korpusdokumenten; (3) platt-τ-ablation — alla agenter vid innovators-τ, ingen kohortstruktur (tillagt D-013). Filen byggs i Fas 5, FÖRE Modul 8.
Förkastade alternativ: Bygga baselines inuti backtester.py; skjuta baselines till fullskalig fas.
Motivering: C2 är CRITICAL. Baselines är grunden för att kunna påstå att systemet är bättre än något.
Påverkar moduler: validation/baselines.py (NY), validation/backtester.py, Byggplan Fas 5
Beslutat av: Projektägare + AI-kollaboratör
REVIDERAD AV D-013: Platt-τ-ablation tillagd som tredje baseline.
D-004 — Status för Project_briefing.pdf relativt terminologidisciplinen
Datum: 2026-06-15
Kategori: Terminologi
Fråga: Project_briefing.pdf använder gammalt expansivt språk i konflikt med glossaret.
Valt alternativ: Project_briefing.pdf märks HISTORISKT VISIONSDOKUMENT — ICKE-NORMATIVT. Glossar och beslutslog är de enda normativa källorna. Briefen behålls i PDF-format som frusen artefakt.
Förkastade alternativ: Skriva om briefen; radera briefen.
Motivering: Motstridiga signaler till Claude Code är en konkret risk. Billigaste åtgärd som tar bort motsägelsen.
Påverkar moduler: Project_briefing.pdf, project_instructions_2.md
Beslutat av: Projektägare + AI-kollaboratör
D-005 — Modellval för PoC-ensemble
Datum: 2026-06-15
Kategori: Arkitektur
Fråga: Vilka basmodeller ingår i PoC-ensemblen? (W1-A)
Valt alternativ: Claude Sonnet (Anthropic) + GPT-4o (OpenAI) — två modeller från olika organisationer.
Förkastade alternativ: Tre modeller (+ Gemini/Mistral) — för PoC; enbart Claude Sonnet — monokultur; enbart open-source — ökad friktion.
Motivering: Välunderhållna SDK:er, inom kostnadsmålet, tillräcklig fel-dekorrelering för PoC. GPT-4o exponerar top_logprobs.
Påverkar moduler: config.py, agents/runner.py, experiment_protokoll
Beslutat av: Projektägare + AI-kollaboratör
D-006 — Event-lås för backtesting: SVB framför COVID
Datum: 2026-06-16
Kategori: Korpus
Fråga: Vilket ENA event låses för PoC-backtestet?
Valt alternativ: Silicon Valley Bank-kollapsen (SVB), cutoff T = mars 2023. Baseline-korpus C utgörs av riskdokument publicerade FÖRE T (under eller före 2022).
Förkastade alternativ: COVID-19 — pandemidriven systemrisk var inte frånvarande i WEF-rapporter före 2019; absens-kravet skulle troligen misslyckas.
Motivering: SVB:s mekanism är specifik och underrepresenterad i generisk BCM-litteratur från 2022. Absens mot korpusen mer sannolik att verifieras empiriskt.
Påverkar moduler: validation/backtester.py, experiment_protokoll, Byggplan, data/corpus/
Beslutat av: Projektägare + AI-kollaboratör
D-007 — Korrigerad namngivning av temperaturberoende output-mått
Datum: 2026-06-16
Kategori: Terminologi / Kalibrering
Fråga: D-002 kallade måttet i Modul 6 för "Shannon-entropi H(τ)". Det som faktiskt beräknas är inte Shannon-entropin av modellens fulla per-steg-distribution.
Valt alternativ: Måttet döps om till "sampled-token-diversitet". D(τ) bär det primära argumentet för τ-valen. Full Shannon-entropi erkänns som otillgänglig. Top-k-approximation noteras som framtida förbättring.
Förkastade alternativ: Behålla "Shannon-entropi" utan kvalificering; lova full Shannon-entropi som framtida leverans; droppa token-måttet helt.
Motivering: W2-svagheten handlar om att inte låta metafor maskera sig som mekanism.
Påverkar moduler: analysis/entropy_curve.py, config.py, glossar, claude_code_prompt, PoC-rapport
Beslutat av: Projektägare + AI-kollaboratör
REVIDERAD AV D-016: Token-måttet uppgraderat till per-steg-entropi via top_logprobs. "Sampled-token-diversitet" (poolat mått) stryks som primärt mått; top-k-approximation är nu PoC-leverans, inte framtida.
D-008 — Embedding-karakterisering som gate före all annan kodning
Datum: 2026-06-16
Kategori: Kalibrering / Metod
Fråga: H4: embedding-modellvalet bestämmer tyst all geometri. Trösklarna 0.5 och 0.75 är valda, inte härledda. När karakteriseras embedding-modellen?
Valt alternativ: Embedding-karakterisering körs som allra första empiriska aktivitet. Kräver bara embeddern, kostar 0 kr. Trösklarna 0.5 och 0.75 nedgraderas till PROVISORISKA och kalibreras mot observerad fördelning.
Förkastade alternult: Behandla H4 enbart som rapporteringsfråga; skjuta allt embedding-arbete till fullskalig fas; försvara 0.5/0.75 som fasta värden.
Motivering: Embedding-modellen är mätstickan. Om mätstickan är skev är varje mätning nedströms skev.
Påverkar moduler: processing/embedder.py, embedding_characterization.py, experiment_protokoll, claude_code_prompt
Beslutat av: Projektägare + AI-kollaboratör
REVIDERAD AV D-012: Karakteriseringen utökas till samtliga fyra cosine-trösklar (δ, θ_absens, θ_match, θ_novelty). Basel III-absens verifieras FÖRE korpuslås.
D-009 — git-initiering och första commit i Step 0 (IP-tidsstämpel)
Datum: 2026-06-16
Kategori: Infrastruktur
Fråga: Step 0 skapar bara .gitignore — ingen git init och ingen första commit. Hur säkras tidsstämpeln?
Valt alternativ: Step 0 utökas med git init, första commit "Initial scaffold", rekommendation att koppla till privat GitHub-repo.
Förkastade alternativ: Skjuta git till efter koden är skriven; publikt repo direkt.
Motivering: Första commit-timestamp är hela IP-argumentet. .gitignore skyddar API-nycklarna.
Påverkar moduler: claude_code_prompt (Step 0), README.md
Beslutat av: Projektägare + AI-kollaboratör
D-010 — Separera novelty-definitionen (D-001) från rankningssignalen N(j)
Datum: 2026-06-16
Kategori: Metod
Fråga: D-001 låste novelty som corpus-novelty: Novelty(s_j | C) = (1 − max CosSim(e_j, e_d)) · Coherence(s_j). Men pipelinen rankar efter N(j) = (1 − P(j)) · σ(α·φ(j) − β), som varken rör korpusen C eller Coherence. Glossar och novelty_concepts påstår att N(j) är "en operationalisering av AnomalyScore" — men AnomalyScore = 1 − max CosSim(C). Likställandet antar att generationsfrekvens ≈ korpusavstånd, vilket är exakt konflationen M5 varnar för. Vad ska scorer.py beräkna och vad får N(j) påstås mäta?
Valt alternativ: Option A — Separera roller. D-001 (corpus-novelty) är utvärderingsmålet och ground truth. N(j) är en ensemble-intern novelty-signal (sällsynthet × temperaturskevhet) vars förmåga att rangordna corpus-novela scenarier högt är en empirisk hypotes som backtestet prövar — inte en definition. scorer.py beräknar både N(j) (rankning) och AnomalyScore = 1 − max CosSim(e_j, C) (utvärdering) som separata kolumner. Påståendet "N(j) är en operationalisering av AnomalyScore" tas bort ur glossar och novelty_concepts och ersätts med att korrelationen mellan N(j) och AnomalyScore är okänd och mäts.
Förkastade alternativ: Option B (fäll in AnomalyScore i rankningen som N'(j) = AnomalyScore · σ(...)) — kollapsar mot Isolation Forest-baselinen och förlorar systemets distinkta bidrag (två rankningar). Status quo (låt N(j) tyst representera D-001-definitionen) — är M5-konflationen; en granskare ser den direkt.
Motivering: Option A bevarar systemets unika bidrag (frekvens-och-skevhet-signalen) och förvandlar det svagaste konceptuella glappet till ett testbart påstående: "rangordnar en billig ensemble-intern signal corpus-novela scenarier lika bra eller bättre än ren korpusavståndsmätning?" Det är ett forskningspåstående, inte en definition som maskerar sig som mätning.
Påverkar moduler: processing/scorer.py (N(j) OCH AnomalyScore som separata kolumner), validation/backtester.py, glossar (ta bort "operationalisering"-påståendet), novelty_concepts (avsnitt 5, 8), PoC-rapport
Beslutat av: Projektägare + AI-kollaboratör
D-011 — Omkalibrering av N(j): ε som shrinkage, count-golv, höjd kohortstorlek
Datum: 2026-06-16
Kategori: Kalibrering
Fråga: Med provisoriska värden (α=5, β=0.5, ε=0.01) och kohortstorlek 6/13/6 per modell belönar N(j) en enstaka hög-temp-träff (N≈0.97) högre än ett bättre belagt scenario (N≈0.80). ε=0.01 är numeriskt skydd, inte shrinkage. Formeln motsäger Faktor 2 i novelty_concepts ("en enstaka träff ska inte ge hög novelty") och gör top-rankningen brusdriven.
Valt alternativ:
ε omtolkas som explicit Laplace-shrinkage i φ-nämnaren — kalibreras mot data, inte fast 0.01.
Count-golv: scenarier med c_total < m (start m = 2–3) rankas inte i top-listan utan flaggas som "single-agent, ofiltrerat". Alternativt shrinkage-faktor: N(j) · c_total/(c_total + k).
α och β kalibreras via sensitivity analysis (M3) — inte låsta på intuition.
Agenter per kohort i ytterkohortterna höjs (Auditors/Chaos Pilots) så φ inte domineras av {0, ±0.89}.
Förkastade alternativ: Behålla α=5/β=0.5/ε=0.01 — producerar precis den brusbelöning Faktor 2 varnar mot. Enbart höja β — otillräckligt.
Motivering: ε-som-shrinkage + count-golv adresserar stabilitet (PoC-fråga 3) och Faktor 2:s designintention. Höjd kohortstorlek gör φ statistiskt meningsfull — annars vilar W1-B-diversitetsmåtten på sand.
Påverkar moduler: config.py (ALPHA/BETA/EPSILON provisoriska, AGENTS_PER_COHORT höjs, COUNT_FLOOR), processing/scorer.py, M3-sensitivity-steg före scorer-lås, novelty_concepts, PoC-rapport
Beslutat av: Projektägare + AI-kollaboratör
D-012 — Embedding-karakteriseringen kalibrerar ALLA fyra cosine-trösklar; Basel III-absens verifieras före korpuslås
Datum: 2026-06-16
Kategori: Kalibrering / Korpus
Fråga: D-008 lät karakteriseringen kalibrera θ_absens och θ_match. Men systemet har fyra trösklar i samma anisotropiska MiniLM-rum: δ (dedup, 0.85), θ_absens (0.5), θ_match (0.75) och θ_novelty (glossar). δ=0.85 kan stänga av dedupliceringen helt om parafraser hamnar på 0.6–0.7, vilket deflaterar frekvenser och gör (1−P)≈1 för allt. Dessutom verkar θ_novelty och θ_absens vara samma storhet under två namn. Basel III LCR/NSFR modellerar duration- och run-risk; SVB-target riskerar CosSim ≥ θ_absens mot Basel III-texten.
Valt alternativ:
Embedding-karakteriseringen utökas till samtliga fyra trösklar med konsistenskrav: θ_match > mellanläge-fördelningen > θ_absens, och δ satt så att parafraser slås ihop men distinkta scenarier inte gör det.
θ_novelty och θ_absens slås ihop till ett namn (θ_absens) eller relationen definieras explicit i glossaret.
Basel III-absens verifieras FÖRE korpuslås: mät SVB-target mot Basel III-sammanfattningen direkt. Om CosSim ≥ θ_absens: precisera utdraget, byt dokumentet, eller justera påståendet från "frånvarande" till "underrepresenterat". Utfallet loggas som egen post.
Förkastade alternativ: Kalibrera bara θ_absens/θ_match (D-008 som det stod) — otillräckligt; δ och θ_novelty lever i samma rum. Anta att Basel III inte överlappar — måste mätas, inte antas.
Motivering: Embedding-modellen är mätstickan för allt. En inkonsekvent tröskeluppsättning gör hela nedströmskedjan tyst skev. Basel III-frågan konfronteras före körning, inte vid verifieringssteget.
Påverkar moduler: analysis/embedding_characterization.py, experiment_protokoll (avsnitt 0, 2), glossar, config.py (DEDUP_THRESHOLD), data/corpus/
Beslutat av: Projektägare + AI-kollaboratör
D-013 — Ablation i PoC; baseline-riktning; IF-förlust som tillåtet utfall
Datum: 2026-06-16
Kategori: Metod
Fråga: Naiv baseline rankar efter frekvens, systemet efter sällsynthet, testet är ett sällsynt target — att sällsynthet vinner är nära tautologiskt. Ablationerna (ta bort temperaturvariation; ta bort φ-termen) är hypotestestet men skjutna till fullskalig fas. Isolation Forest beräknar korpusavstånds-anomali ≈ D-001 mer direkt än N(j); om IF slår N(j) är det ett meningsfullt fynd.
Valt alternativ:
Minst en ablation dras in i PoC: en "platt-temperatur"-körning där alla agenter kör vid ett enda innovators-τ, samma antal anrop, ingen kohortstruktur. Isolerar vad temperaturspridningen tillför (PoC-fråga 1).
Backtestet ramas om: IF-förlust (IF rankar SVB-scenariot högre än N(j)) är ett tillåtet och rapporterbart utfall som informerar D-010. Accept/reject-tabellen utökas med raden "IF > N(j)" som distinkt tolkad utfall.
Förkastade alternativ: Skjuta alla ablationer till fullskalig fas — PoC saknar då det enda test som skiljer hypotesen från en dyr frekvensräknare. Behandla IF-förlust som nollresultat att tona ner.
Motivering: Ablationen är den billiga, definitiva versionen av PoC-fråga 1. IF-förlust som informativt utfall binder projektet vid sin egna standard.
Påverkar moduler: validation/baselines.py (platt-τ-ablation som tredje jämförelse), main.py (--ablation-flagga), experiment_protokoll (avsnitt 6, 7), PoC-rapport
Beslutat av: Projektägare + AI-kollaboratör
D-014 — Synka och lås EN agent-prompt; generisk framing för discovery-testet
Datum: 2026-06-16
Kategori: Metod
Fråga: main.py har en generisk BCM-prompt; experiment_protokoll avsnitt 4 har en finansspecifik prompt ("rapidly threaten the solvency..."). Två problem: motstridiga signaler (D-004:s failure-mode), och den finansiella prompten pekar agenterna rakt mot bank-soliditet vilket blåser upp skenbar SVB-recall ovanpå tränings-confounden.
Valt alternativ: En enda prompt låses i config.py och refereras därifrån — inte dupliceras. För SVB-discovery-testet används den generiska BCM-prompten (ingen "financial institution / solvency"-styrning). Den finansspecifika förkastas som test-prompt men får finnas som separat, explicit domänbetingad körning om man vill mäta något annat, rapporterad som sådan.
Förkastade alternativ: Behålla båda prompterna — motstridig signal. Använda den finansspecifika som test-prompt — läcker target, gör recall-siffran meningslös.
Motivering: Discovery-påståendet kräver att target inte är inbyggt i prompten. En prompt, en källa.
Påverkar moduler: config.py (TEST_PROMPT centraliserad), main.py, experiment_protokoll (avsnitt 4)
Beslutat av: Projektägare + AI-kollaboratör
D-015 — Uppdatera project_instructions_2.md och rensa kvarvarande terminologibrott
Datum: 2026-06-16
Kategori: Infrastruktur / Terminologi
Fråga: project_instructions_2.md pekar på ersatta filer (glossar_v1.pdf, experiment_protokoll_v1.pdf, claude_code_prompt_v2.md) och har en öppna-beslut-tabell från före D-006–D-009. claude_code_prompt_v3 Step 3 säger fortfarande "Shannon-entropi H(τ)" — D-007-brott.
Valt alternativ: project_instructions_2.md → v1.2: dokumenttabellen pekar på faktiska filer (v2/v3/.md-versioner); öppna-beslut-tabellen synkas mot beslutslog.md:s aktuella öppna poster; "entropy-kurvan" → "diversitets-kurvan". claude_code_prompt_v3 Step 3 och alla Modul-6-referenser: "Shannon-entropi" → korrekt terminologi (D-007, D-016).
Förkastade alternativ: Lämna instruktionsfilen som den är — föråldrade pekare i just den fil som styr varje session.
Motivering: Instruktionsfilen är inkörsporten till varje session. Pekare som pekar fel undergräver terminologidisciplinen vid roten.
Påverkar moduler: project_instructions_2.md (→ v1.2), claude_code_prompt_v3.md (→ v4)
Beslutat av: Projektägare + AI-kollaboratör
D-016 — Per-steg-entropi via top_logprobs som PoC-leverans (reviderar D-007:s token-mått)
Datum: 2026-06-16
Kategori: Kalibrering / Terminologi
Fråga: D-007 arkiverade top_logprobs-approximationen som "framtida förbättring". Men det poolade sampled-token-måttet mäter mest Zipf-fördelad vokabulärfrekvens och kan vara nära platt över τ — stödjer då inte τ-låset. top_logprobs (topp-20 per position) är tillgängligt nu via OpenAI-API:t och ger faktiskt temperaturkänslig per-steg-osäkerhet.
Valt alternativ: Per-steg-entropi över den trunkerade topp-k-fördelningen (top_logprobs, topp-20) blir det primära token-måttet i PoC, benämnt som vad det är: en trunkerad topp-k-approximation av per-steg-entropi — INTE full Shannon-entropi (förblir otillgänglig via API:t). Det poolade sampled-token-måttet stryks om det inte tillför något utöver detta. D(τ) förblir det primära underlaget för τ-låset.
Förkastade alternativ: Behålla poolat mått som enda token-mått — riskerar att vara platt över τ. Lova full Shannon-entropi — tekniskt ogenomförbart.
Motivering: W2-A vill mäta per-steg-osäkerhet som funktion av τ. top_logprobs-approximationen mäter närmare rätt sak. Uppgraderingen sker under ärligt namn.
Påverkar moduler: analysis/entropy_curve.py, agents/runner.py (top_logprobs aktiveras), glossar (sampled-token-posten), claude_code_prompt Step 5, D-007 (se not ovan), PoC-rapport
Beslutat av: Projektägare + AI-kollaboratör
Öppna beslut (ej fattade — Claude Code ska INTE anta dessa)
Ref	Fråga	Blockerar	Status
W2-A	τ-värden låses efter per-steg-entropi (top_logprobs) + D(τ)-kurvan (Modul 6)	config.py	D-002/D-007/D-016 fattade; τ-lås väntar på kurvorna
M3	Hur kalibreras α, β, δ, ε (shrinkage), m (count-golv)? Sensitivity analysis-plan?	scorer.py	Öppet — schemalägg explicit före scorer-lås
Trösklar	Slutgiltiga värden för alla fyra cosine-trösklar (δ, θ_absens, θ_match, θ_novelty)	backtester.py, deduplicator.py	D-008/D-012 fattade; värdena kalibreras mot embedding-karakteriseringen
Basel III	Verifiering av SVB-target-absens mot Basel III i korpusen	data/corpus/	D-012 fattat; mätning pågår inte ännu — körs som Fas 0-aktivitet

