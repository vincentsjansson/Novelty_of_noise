# Corpus Manifest — Baseline-korpus C (D-018, D-023, D-024)

Levande dokument. Mätningar tilläggs när de körs; exkluderingar förändrar inte tidigare mätpunkter.

## Korpusdefinition (D-018)

Baseline-korpus C = generisk enterprise-BCM- och riskhanteringslitteratur publicerad **före cutoff T = mars 2023**.  
Systemmål: identifiera corpus-novela scenarier i kontexten av ett generisk BCM-stödsystem (D-014).  
Basel III (CosSim=0.591) exkluderas som *out of scope* — dokumenterat i D-018.

## Absens-verifiering (D-024)

SVB-target-text (D-006):
> "Bank run caused by interest rate risk and duration mismatch in a financial institution's bond portfolio.
> Rising interest rates erode the mark-to-market value of long-duration government securities held as
> liquidity reserves. Concentrated depositor base initiates coordinated withdrawal, forcing asset
> liquidation at realized losses. Rapid deposit flight amplified by social media leads to institutional
> insolvency and regulatory takeover."

Metod: pdfplumber-extraktion, chunk_size=400, overlap=50, all-MiniLM-L6-v2, max CosSim per dokument.  
Kördes: 2026-06-18. Moduler: `analysis/absens_verification.py`, `processing/corpus_loader.py`.

**D-024 H5-ärlighetsnotering:** SVB-mekanismens makrokontext (räntehöjningscykel, likviditetsrisk)
finns representerad i WEF- och Allianz-rapporterna. AnomalyScore tolkas som *relativ gleshet*
i corpus-chunk-fördelningen, inte binär frånvaro.

---

## Dokument

### Tier 1 — Kärn-BCM/Enterprise Risk

| Fil | Visningsnamn | CosSim SVB | Chunks | Status |
|-----|-------------|-----------|--------|--------|
| `ISO-22301-2019.pdf` | ISO 22301:2019 (BCM) | — | 0 | **EXKLUDERAD** — skannad PDF, ingen extraherbar text. ⚠️ PERMANENT EXKLUDERAD — bytet genomfördes aldrig (se D-038). |
| `WEF_Global_Risk_Report_2020.pdf` | WEF Global Risks Report 2020 | 0.5145 | 771 | Inkluderad. Alt E (D-024). Bäst-matchande chunk: ECB-depositränt och durationsriskkritik. |
| `WEF_The_Global_Risks_Report_2021.pdf` | WEF Global Risks Report 2021 | 0.4132 | 786 | Inkluderad. Alt E (D-024). |
| `WEF_The_Global_Risks_Report_2022.pdf` | WEF Global Risks Report 2022 | 0.4468 | 909 | Inkluderad. Alt E (D-024). |
| `Compliance-Risk-Management-Applying-the-COSO-ERM-Framework.pdf` | COSO ERM Framework | 0.2920* | 469 | Inkluderad. PASS. ⚠️ KVARSTÅR PROVISORISK — permanent begränsning, se D-038. Bytet till legitim fulltext genomfördes aldrig. |

### Tier 2 — Bredare Risk/Resilience

| Fil | Visningsnamn | CosSim SVB | Chunks | Status |
|-----|-------------|-----------|--------|--------|
| `Allianz_Risk_Barometer_2022_FINAL.pdf` | Allianz Risk Barometer 2022 | 0.6387 | 188 | Inkluderad. Alt E (D-024). Bäst-matchande chunk: "hiking cycle", "expansionary monetary policy", "market crash looms". |
| `Aon-2021-GRMS-Asia-Pacific-Region-Report-EN.pdf` | Aon GRMS 2021 (Asia Pacific) | 0.3394 | 87 | **EXKLUDERAD** — OCR-artefakter (garblad tabelltext); CosSim-värdet är ej meningsfullt. |
| `ba682899-en.pdf` | OECD Business and Finance Outlook 2021 | 0.4644 | 1557 | Inkluderad. Alt E (D-024). Bäst-matchande chunk: likviditetsrisk, herding behaviour, pro-cyklikalitet. Version 2021 (ej 2022, D-023). |
| `ISO-3100-2018.pdf` | ISO 31000:2018 (Risk Management) | 0.2531* | 33 | Inkluderad. PASS. ⚠️ KVARSTÅR PROVISORISK — permanent begränsning, se D-038. Bytet till legitim fulltext genomfördes aldrig. |
| `nistspecialpublication800-30r1.pdf` | NIST SP 800-30r1 (Risk Assessment) | 0.2899 | 906 | Inkluderad. PASS. |
| `nistspecialpublication800-34r1.pdf` | NIST SP 800-34r1 (Contingency Planning) | 0.2641 | 1113 | Inkluderad. PASS. |

### Tier 3 — Angränsande domän

| Fil | Visningsnamn | CosSim SVB | Chunks | Status |
|-----|-------------|-----------|--------|--------|
| `43291_sendaiframeworkfordrren.pdf` | Sendai Framework for DRR 2015–2030 | 0.3191 | 337 | Inkluderad. Alt E (D-024). |

---

## Sammanfattning: Aktiv korpus C (efter D-024)

**10 aktiva dokument** | 6 WARN (inkluderade per Alt E) | 4 PASS | 2 exkluderade

| Tier | Aktiva | Exkluderade |
|------|--------|------------|
| T1 | WEF 2020, WEF 2021, WEF 2022, COSO ERM* | ISO 22301 (skannad) |
| T2 | Allianz, OECD 2021, NIST 800-30, NIST 800-34, ISO 31000* | Aon GRMS (OCR) |
| T3 | Sendai | — |

*Provisorisk fil (D-023) — CosSim PRELIMINÄR

---

## H5-ärlighetsnotering för PoC-rapport (D-024)

PoC-rapporten ska redovisa:

1. **Absens-verifieringsresultat**: SVB-mekanismens makrokontext (räntehöjningscykel, central-
   banksdepositräntor, likviditetsrisk vid marknadsstresstillfällen) förekommer i WEF-rapporterna
   och Allianz Risk Barometer. Max CosSim varierar 0.41–0.64 mot SVB-target.

2. **Relativ corpus-novelty (D-024 Alt E)**: AnomalyScore = 1 − max CosSim(scenario, C) tolkas
   som relativ gleshet i corpus-chunk-fördelningen. θ_absens=0.30 är tröskeln för "tillräckligt
   glest" — inte ett binärt absens-bevis.

3. **Vad ensemblen påstår**: Ensemblen genererar och rankar scenarios som är *relativt sällsynta*
   i BCM-korpusen, även om SVB-mekanismens abstrakta komponenter (räntehöjningsrisk, likviditets-
   risk) är välkända i riskrapportlitteraturen. Det icke-triviala bidraget är konsolidering och
   rangordning av specifika mekanism-kombinationer.

4. **Confounder (D-006)**: Modellerna känner SVB-utfallet. Backtest mäter om ensemblen RANKAR
   SVB-liknande scenarios högt, inte om den kan generera dem alls.

---

## Uppföljning

**D-038 (2026-06-29, genomfört):** ISO 22301/31000/COSO ERM-bytet genomfördes ALDRIG. D-025 genomfördes aldrig. Aktiv korpus = 10 dokument, 7069 chunks — definitivt och stängt. `*`-markerade CosSim-värden (COSO ERM, ISO 31000) är och förblir preliminära. Deklareras som explicit begränsning i PoC-rapporten.
