# Phase 5 - Bekannte Bugs (dokumentiert am 2026-10-03)

## Bug 1: _looks_broken joint zu viel

Beispiel:
  "01 Baustelleneinrichtung 1,00 psch. 1,00 psch."
  +
  "02 Bodenaushub 12,00 mx 10,50 m 126,00 m3"
→ wird gejoint, obwohl zwei eigenständige Positionen.

Ursache: Regel 2 in _looks_broken prüft nur l[-1] == "." / "," und n[0].isdigit().
"psch." endet auf "." → fälschlicher Join.

Konsequenz: Position 01 bekommt Werte aus Position 02. Position 02 fehlt.

## Bug 2: _extract_format2 erkennt Zahl ohne Komma nicht

Beispiel:
  "05 Bewehrungsstahl 4.500 kg laut Lieferscheinen 4.500,00 kg"
zahlen = re.findall(r"\d{1,3}(?:\.\d{3})*,\d{2}", rest)
→ findet nur ["4.500,00"], nicht "4.500" (die Menge).
len(zahlen) < 2 → return None → Position fehlt.

## Bug 3: _extract_format2 bei 2 Zahlen

Beispiel:
  "07 Innenputz 300,00 m2 laut Raumaufmass 300,00 m2"
zahlen = ["300,00", "300,00"]
→ quantity = None, unit_price = 300.0, total_price = 300.0 (alle falsch)

Erwartung wäre: quantity = 300.0, unit_price = None, total_price = None.

## Bug 4: 1 Zahl → Position übersprungen

Folge von Bug 2.

## Betroffene Extraktoren

Alle 4 (LV, Rechnung, Aufmaß, Nachtrag), weil sie dieselbe
BasePositionExtractorService verwenden.

## Fix-Strategie (morgen, mit Kunden-Daten)

1. _looks_broken: Regel 2 verschärfen (nicht joinen bei "psch." o.ä.).
2. _extract_format2: Regex erweitern: \d{1,3}(?:\.\d{3})*(?:,\d{2})?
3. _extract_format2: Logik für 1, 2, 3 Zahlen überdenken.
   - 1 Zahl: Menge? Preis? unklar.
   - 2 Zahlen: Menge + GP? oder 2× Menge?
   - 3 Zahlen: Menge + EP + GP.
4. Alle 4 Extraktoren nach Fix testen (Regression).

---

## Update nach Bug-Fix 2026-10-03 18:20

### Bug 1 + 2: GEFIXT ✅

Bug 1 (_looks_broken): gefixt. Position 02 taucht wieder auf.
Bug 2 (_extract_format2 Regex): gefixt. Position 05 taucht wieder auf.
Regression: LV (4) und Rechnung (5) liefern weiterhin korrekte Werte.

### Bug 3 + 4: OFFEN (Aufmaß-Design)

Aufmaß-Positionen haben KEINE Preise. Nur Mengen.
Der Parser behandelt sie aber wie Rechnungs-Positionen.

Beispiele:

  01 Baustelleneinrichtung 1,00 psch. 1,00 psch.
  → quantity=null, unit_price=1.0, total_price=1.0
  → ERWARTET: quantity=1.0, unit_price=null, total_price=null

  02 Bodenaushub 12,00 mx 10,50 m 126,00 m3
  → quantity=12.0, unit_price=10.5, total_price=126.0
  → ERWARTET: quantity=126.0, unit_price=null, total_price=null

  05 Bewehrungsstahl 4.500 kg laut Lieferscheinen 4.500,00 kg
  → quantity=null, unit_price=4500.0, total_price=4500.0
  → ERWARTET: quantity=4500.0, unit_price=null, total_price=null

### Warum komplex

Aufmaß-Zeilen haben unterschiedliche Strukturen:
- "1,00 psch. 1,00 psch." → Menge, Einheit, Menge-Wiederholung
- "12,00 mx 10,50 m 126,00 m3" → Länge, Breite, Menge
- "4.500 kg laut Lieferscheinen 4.500,00 kg" → Menge, Einheit, Text, Menge

Der Parser braucht eine HEURISTIK:
- Einheit erkennen.
- Zahl VOR der Einheit ist die Menge.
- Zahlen NACH der Einheit sind keine Preise (Aufmaß!).

### Nächster Schritt

Am besten mit ECHTEN Aufmaß-Dokumenten vom Kunden.
Dann wissen wir, welche Formate wirklich vorkommen.

---

## Update 2026-10-04 - Alle Bugs gefixt

### Bug 1: _looks_broken Regel 2 verschärft (2026-10-03)
Regex \d[.,]$ verlangt Ziffer vor Punkt/Komma.
"psch." wird nicht mehr gejoint. Position 02 taucht wieder auf.

### Bug 2: _extract_format2 Regex erweitert (2026-10-03)
Regex: \d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,3},\d{2}
Verlangt Tausenderpunkt ODER Komma mit 2 Stellen.
"4.500" wird erkannt, "3" aus "m3" nicht.
Position 05 taucht wieder auf. Rechnung-Regression behoben.

### Bug 3+4: Aufmaß-Design (2026-10-04)
Neue abstrakte Methode _post_process_format2 in BasePositionExtractorService.
- LV, Rechnung, Nachtrag: Standard-Logik (Menge, EP, GP).
- Aufmaß: Menge = Zahl vor erster Einheit, keine Preise.

Einheiten-Erkennung mit Kontext: \d\s*UNIT
"h" in "Bodenaushub" wird nicht mehr als Stunde interpretiert.

### Ergebnis
- LV: 4 Positionen, korrekt.
- Rechnung: 5 Positionen, korrekt.
- Aufmaß: 8 Positionen, korrekt (Mengen + keine Preise).
- Nachtrag: nicht getestet (keine Test-PDF), nutzt Standard-Logik.
