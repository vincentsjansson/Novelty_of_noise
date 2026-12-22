# Embracing the Novelty of Noise — Konceptpitch

**Vad är det här?** Ett verktyg som letar kandidater till det din organisations
dokumentbibliotek *inte* täcker, formulerade som riskscenarier långt från er befintliga corpus
i embedding-rummet. Om en kandidat verkligen saknas måste en människa bedöma.

---

## Problemet

En organisation med ett BCM/ERM-ramverk har typiskt ett stort dokumentbibliotek:
standarder, riskrapporter, policyer, contingency-planer. Frågan "vad saknas?" är svår att
besvara med mänsklig läsning av 7 000+ textstycken — och ett LLM som frågas direkt
konfabulerar: det *tror* sig se luckor som faktiskt täcks på annat håll i korpusen.

---

## Vad verktyget gör

```
1. Läs in din corpus (PDF-filer)
2. Kör ett LLM-ensemble med temperaturspridning → generera hundratals scenarios
3. Mät varje scenarios avstånd till närmaste corpus-chunk (AnomalyScore)
4. Ranka efter gleshet — toppen är det som ligger längst från din corpus
5. Producera ett HTML-dashboard med fullständig transparens
```

Outputen är inte "här är de viktigaste riskerna" — det är "här är de scenarios din befintliga
dokumentation är sämst på att representera, givet vad LLM:erna genererade."

---

## Vad som faktiskt är byggt

Hela pipeline:n är implementerad och körbar:

```bash
python main.py --dry-run           # visa konfiguration och corpus-status
python main.py                     # kör ensemble + producera dashboard.html
python main.py --pipeline-from data/raw/ensemble_run_X.json  # återkör utan API-kostnader
```

Output: `data/results/dashboard_<run_id>.html` — self-contained, öppnas i webbläsare.

Valideringsresultat mot BCM-corpus (10 dokument, 7 069 chunks):

| Signal | Resultat |
|---|---|
| AnomalyScore | Fungerar som oberoende novelty-måttstock — försvarbar operationalisering |
| H-I (resample-instabilitet) | Robust men svagt positivt samband med AnomalyScore — korpusfritt komplement |
| RAG coverage-gaps | 18 av 20 "luckor" klassades som redan täckta av ett likhetsmått. Andelen är osäker: måttet är inte kontrollerat mot mänsklig bedömning |

---

## Vad som behövs för "plug in your own corpus"

**Tekniskt (liten insats):**
- `config.py` → `CORPUS_DIR` pekas på ny mapp — det är allt för att byta korpus
- Prompten behöver en domänparameter: `"Du är expert inom [DOMÄN]..."` — en rad i config

**Metodologiskt (större insats):**
- Prompten är kalibrerad för BCM/ERM. En ny domän kan kräva en ny prompt för god
  scenariokvalitet. Verktyget interpolerar — det optimerar inte per domän.
- AnomalyScore-trösklar (θ=0.30/0.55) kalibrerades mot BCM-data. De bör verifieras
  mot ett ankarmaterial i ny domän innan trösklar tolkas som "täckt/ej täckt".

---

## Vad outputen faktiskt påstår (transparens)

Dashboardet visar per scenario:
- **AnomalyScore** = `1 − max CosSim(scenario, corpus)` — relativ gleshet, inte absolut frånvaro
- **Närmaste corpus-match** — exakt vilken text i korpusen som är närmast, med kosinuslikhet
- **Temperaturtillhörighet** — vilket "temperaturlager" scenariot kom från

Det dashboardet *inte* påstår:
- Att dessa scenarios är viktiga risker
- Att de saknas i din corpus. Måttet visar avstånd; ingen av de 10 topprankade låg under
  den kalibrerade frånvarogränsen (D-040)
- Att rangordningen är absolut (den beror på vald corpus och prompt)

---

## Begränsningar att nämna explicit

1. **Provisoriska källdokument** — COSO ERM och ISO 31000 kvarstår på inofficiella versioner
   (legitim fulltext aldrig tillgänglig). Deklareras i metodkapitlet.
2. **Modellerna känner SVB** — backtestet mäter om ensemblen *rankar* SVB-liknande scenarios
   högt, inte om den kan generera dem blindt. Confoundern är dokumenterad (D-006).
3. **N(j) som rankningssignal förkastades** — den ensemble-interna frekvenssignalen
   korrelerade inte med corpus-novelty (ρ ≈ 0.18). AnomalyScore är oberoende av N(j).
4. **Frånvaro är inte visad** — ett högt AnomalyScore betyder längre avstånd, inte att ämnet
   saknas i korpusen (D-040).

---

## Nästa steg om detta ska bli ett riktigt verktyg

1. **Kör på ny domän** — välj ett helt annat dokumentbibliotek, bekräfta att pipeline:n
   fungerar utan BCM-specifik finjustering
2. **Domänparameter i prompten** — en konfig-rad, inte en kodfil att redigera
3. **Threshold-kalibrering per domän** — ett ankarmaterial (kända täckta / kända saknade
   scenarier) för att validera θ-valen i ny kontext
4. **Rapport-export** — PDF-variant av dashboardet för formell delning
