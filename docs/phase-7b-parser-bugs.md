# Phase 7b - Parser-Bugs mit echten Kundendaten (2026-10-04)

## Ausgangslage

Der Kunde hat am 04.10.2026 drei echte PDFs geliefert:
1. `3 Abschlagsrechnung RE-1476_geschwärzt.pdf` (175 KB, 1 Seite)
2. `Aufmaßblatt Rechnungen 3_geschwärzt.pdf` (184 KB, 13 Seiten)
3. `VHVBRG~1_geschwärzt.pdf` (403 KB, 3 Seiten, Vertragserfüllungsbürgschaft)

## Ergebnisse

### Bürgschaft ✅ FUNKTIONIERT

- OCR: 3 Seiten, method=ocr.
- Classify (nach Erweiterung): type="buergschaft", confidence=0.74.
- Reason: "bürgschaft: 13; bürgschein: 1; selbstschuldnerisch: 1; einrede der vorausklage: 1; bürgschaftsforderung: 1".
- check_buergschaft: keine Violation (weil Bürgschaft existiert).
- Regel 2 ist grün.

### Rechnung ⚠️ 0 POSITIONEN

- OCR: 1 Seite, method=ocr.
- Classify: type="rechnung", confidence=0.84.
- Extract-Rechnung: []

**Problem:** Die Rechnung hat OZ `1.` (mit Punkt am Ende).

Unser Format-2-Regex: `^(\d{1,2})\s+([A-ZÄÖÜ].+)$`
- Verlangt: Zahl (1-2-stellig), dann LEERZEICHEN, dann Großbuchstabe.
- Erwartet: `1 Baustelleneinrichtung`
- Realität: `1. 3 Abschlagsrechnung nach Beiblatt`
- Match schlägt fehl, weil zwischen `1` und `.` kein Leerzeichen steht.

Zusätzlich: Die Rechnung ist eine HTML-Tabelle. Der OCR-Text ist flach:
`Pos. Beschreibung Menge Einzelpreis`
`1. 3 Abschlagsrechnung nach Beiblatt 1,00Stk 97.465,29 EUR`

Unser Format-2-Parser erwartet alles in EINER Zeile. Hier ist es auch so. Aber der OZ-Match schlägt fehl.

### Aufmaß ⚠️ 1 FALSCHE POSITION

- OCR: 13 Seiten, method=text (digital).
- Classify: type="aufmass", confidence=0.46.
- Extract-Aufmass: 1 Position, aber INHALTLICH FALSCH.

Erkannt:
- OZ: `04.06.2025` (das ist ein DATUM, keine OZ)
- Beschreibung: `Geländer Treppe KG-EG ergänzt` (das ist ein Untertitel)
- Menge: `4.6` (zufällig richtig)
- Einheit: `4,60 m` (falsch, das ist eine Menge+Einheit)

**Problem:** Unser Format-1-Regex `^\d{2}\.\d{2}\.\d{3,4}\b` hat
`04.06.2025` als OZ erkannt (weil `04.06.2025` genau dem Muster entspricht).

Die echten OZ im Aufmaß sind: `1.2`, `1.3`, `1.4`, `1.5`, `3.4.1`, `3.4.2`, etc.

**Diese werden NICHT erkannt.**

## Ursache

Unser Parser deckt zwei Formate ab:
- Format 1: `^\d{2}\.\d{2}\.\d{3,4}\b` (z.B. `01.01.0010`)
- Format 2: `^(\d{1,2})\s+([A-ZÄÖÜ].+)$` (z.B. `01 Beschreibung`)

**Nicht abgedeckt:**
- `1.` (mit Punkt am Ende) - echte Rechnung
- `1.2`, `1.3`, `3.4.1`, `3.4.2` (Punkt-getrennt, aber nicht 5-stellig) - echtes Aufmaß
- Datumsangaben wie `04.06.2025` (irrtümlich als OZ interpretiert)

## Was funktioniert gut

- Upload: ✅
- OCR: ✅ (digital + gescannt)
- Classify: ✅ (LV, Rechnung, Aufmaß, Nachtrag, Vertrag, Bürgschaft)
- Bürgschaft-Erkennung: ✅ (Regel 2)
- Frontend-Navigation: ✅

## Was wir anpassen müssen

1. **OZ-Regex erweitern** um:
   - `1.` (Zahl + Punkt, gefolgt von Leerzeichen)
   - `1.2`, `1.3`, `3.4.1` (Punkt-getrennte Zahlen, 2-5 Ebenen)
   - Datumsangaben ausschließen (z.B. `04.06.2025` nicht als OZ)
2. **Parser robuster machen** für HTML-Tabellen-Format.

## Nächste Schritte

1. Kunden-Update schicken.
2. OZ-Regex erweitern (vorsichtig, wegen Regression).
3. Regressionstest: synthetische LV/Rechnung/Aufmaß müssen weiter funktionieren.
4. Test: echte Rechnung + echtes Aufmaß.
5. Falls erfolgreich: Backup Phase 7b.

---

## Update 2026-10-04 - Status nach mehreren Fixes

### Was gefixt wurde

1. Datumsangaben werden nicht mehr als OZ erkannt:
   _DATE_PATTERN = r"^\d{2}\.\d{2}\.(?:19|20)\d{2}\b"
   Nur echte Jahre (19xx, 20xx).
   `01.01.0010` wird nicht mehr als Datum fehlinterpretiert.

2. Format 3 (Aufmaß: `1.2`, `3.4.1`) wird erkannt.
   _OZ_FORMAT3_PATTERN = r"^(\d{1,2}\.\d{1,2}(?:\.\d{1,2}){0,2})\b"
   Verlangt mindestens einen Punkt + Zahl.
   Matcht NICHT "1" (Mengenzeile).

3. Format 4 (Rechnung: `1. Beschreibung`) wird erkannt.
   _OZ_FORMAT4_PATTERN = r"^(\d{1,2}\.)\s+[A-ZÄÖÜ0-9]"
   Verlangt Punkt + Leerzeichen + Buchstabe/Zahl.

4. _split_oz_description nutzt alle Formate.
   _extract_oz nutzt Format 1, 4, 3 in dieser Reihenfolge.

### Regression

Grün: LV=4, Rechnung synthetisch=5, Aufmaß synthetisch=8.

### Echte Daten

**Rechnung echt:** 1 Position erkannt.
- OZ: `1.` ✅
- Aber: Beschreibung = gesamte Tabellenzeile.
- Menge/Einheit/Preise: fehlen.
- Ursache: HTML-Tabelle, alles in einer Zeile.

**Aufmaß echt:** 90 Positionen erkannt.
- OZ: `1.2`, `1.3`, `3.4.1` ✅
- Aber: Beschreibung leer, Menge leer, Einheit falsch.
- Ursache: OZ allein auf Zeile, Folgezeilen nicht strukturiert.

### Was noch fehlt

**Rechnung-Tabellen-Parser:**
- Alle Felder in EINER Zeile (HTML-Tabellen-Export).
- Reihenfolge: OZ, Beschreibung, Menge, Einheit, EP, GP, Summen.
- Braucht einen eigenen Parser, der die Zeile in Felder aufteilt.

**Aufmaß-Struktur-Parser:**
- OZ allein auf Zeile.
- Beschreibung in nächster Zeile.
- Menge + Einheit in weiteren Zeilen.
- Braucht einen eigenen Parser, der die Folgezeilen aufteilt.

### Aufwand

- Rechnung-Tabellen-Parser: 1–2 Stunden.
- Aufmaß-Struktur-Parser: 2–3 Stunden.
- Mit Tests + Regression: 4–6 Stunden.

### Entscheidung

Parser funktioniert für synthetische Formate (unsere Test-PDFs).
Für echte Kundenformate braucht es einen größeren Umbau.
Status: dokumentiert, wartet auf Entscheidung.
