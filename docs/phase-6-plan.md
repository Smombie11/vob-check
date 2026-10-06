# Phase 6 - Vergleichs-Engine (Plan)

## Ziel

Automatischer Vergleich: LV ↔ Rechnung ↔ Aufmaß ↔ Nachtrag.
Ampel-Anzeige pro Position: 🟢 passt / 🟡 grenzwertig / 🔴 Abweichung.
Begründung + VOB/B-, VOB/C-, BGB-Bezug pro Auffälligkeit.

## Der Kundenwunsch (wörtlich)

"automatisch prüfen mit grün und rot Einträgen"
"erklären, warum die Position auffällig ist und auf welche
Vertragsgrundlage bzw. VOB/B-, VOB/C- oder BGB-Regelung
sich die Prüfung bezieht"

## Vergleichs-Paare

1. LV ↔ Rechnung
   - Menge: Rechnungs-Menge vs. LV-Menge
   - Einheitspreis: Rechnungs-EP vs. LV-EP
   - Gesamtpreis: Rechnungs-GP vs. LV-GP (rechnerisch)
   - Fehlende OZ: Rechnung hat OZ, die im LV fehlt
   - Fehlende OZ: LV hat OZ, die in Rechnung fehlt

2. LV ↔ Aufmaß
   - Menge: Aufmaß-Menge vs. LV-Menge
   - Fehlende OZ: Aufmaß hat OZ, die im LV fehlt
   - Fehlende OZ: LV hat OZ, die im Aufmaß fehlt

3. LV ↔ Nachtrag
   - Zusatzleistungen: Nachtrags-OZ prüfen
   - Freigabe-Status: Nachtrag freigegeben?

## Ampel-Logik (Vorschlag)

GRÜN: Wert innerhalb Toleranz.
GELB: Wert knapp außerhalb Toleranz (grenzwertig).
ROT: Wert deutlich außerhalb Toleranz oder fehlend.

## Toleranzen (Vorschlag)

Menge:
- ±2 % → grün
- ±2 % bis ±5 % → gelb
- > ±5 % → rot

Einheitspreis:
- ±0 % → grün (muss exakt sein)
- ±0 % bis ±2 % → gelb
- > ±2 % → rot

Fehlende Position:
- Position fehlt komplett → rot

## Ampel-Gründe (Beispiele)

GRÜN:
- "Menge 120,00 m3 entspricht LV (120,00 m3)."

GELB:
- "Menge 125,00 m3 weicht um 4,2 % von LV (120,00 m3) ab.
   VOB/B § 2 Abs. 3: Mengenabweichungen bis 10 % sind
   vergütungspflichtig, aber prüfpflichtig."

ROT:
- "Menge 135,00 m3 weicht um 12,5 % von LV (120,00 m3) ab.
   VOB/B § 2 Abs. 3: Überschreitung der 10 %-Grenze.
   Neue Vergütung erforderlich."

## VOB/B-Paragraphen (Kandidaten)

- § 2 Abs. 3: Mengenänderungen bei Einheitspreisen
- § 2 Abs. 5: Nachtragsvergütung
- § 2 Abs. 6: Stundenlohnarbeiten
- § 4: Ausführung
- § 8: Kündigung
- § 12: Abnahme
- § 16: Zahlung, Prüffristen

## BGB-Paragraphen (Kandidaten)

- § 631: Werkvertrag
- § 632: Vergütung
- § 640: Abnahme
- § 641: Fälligkeit

## Datenmodell (Vorschlag)

Tabelle `comparison_results`:
- id (UUID)
- project_id (str)
- lv_document_id (str)
- lv_position_id (str)
- rechnung_position_id (str, optional)
- aufmass_position_id (str, optional)
- status (str: gruen, gelb, rot)
- deviation_type (str: menge, preis, fehlt, unklar)
- deviation_value (float, optional)
- reason (str)
- vob_reference (str, optional)
- created_at (datetime)

## Service (Vorschlag)

`ComparisonService`:
- compare(lv_document_id, rechnung_document_id=None, aufmass_document_id=None)
- list_comparisons(lv_document_id)
- _match_positions (über OZ)
- _compare_menge (LV vs. Rechnung / Aufmaß)
- _compare_preis (LV vs. Rechnung)
- _build_reason (Klartext + VOB-Bezug)

## Endpoints (Vorschlag)

- POST /api/v1/documents/{lv_id}/compare
- GET /api/v1/documents/{lv_id}/comparisons

## Frontend (Vorschlag)

Neue Route: /documents/[id]/comparisons
Tabelle mit:
- OZ
- Beschreibung
- LV-Menge
- Rechnungs-/Aufmaß-Menge
- Abweichung (%)
- Ampel (Symbol + Farbe)
- Begründung
- VOB-Bezug

## Nächste Schritte

1. Plan vom Kunden absegnen lassen.
2. Model ComparisonResult bauen.
3. Service ComparisonService bauen.
4. Endpoints.
5. Frontend.
6. Tests mit echten Daten.


---

## Offene fachliche Fragen (an den Kunden)

Diese Fragen müssen geklärt werden, bevor der ComparisonService
vollständig gebaut werden kann. Sie betreffen die fachliche Logik
der Prüfung, nicht die technische Umsetzung.

### Frage 1: Positionen, die nur im LV sind

Wenn eine LV-Position in der Rechnung oder im Aufmaß NICHT vorkommt:
- Soll sie als "rot" markiert werden (fehlende Position)?
- Oder als "gelb" (möglicherweise noch nicht abgerechnet)?
- Oder gar nicht angezeigt (Position ist noch offen)?

Beispiel: LV hat Position 05 (Bewehrungsstahl), Rechnung hat nur 01-04.
Ist Position 05 ein Fehler?

### Frage 2: Positionen, die nur in Rechnung/Aufmaß sind

Wenn eine Rechnungs-Position im LV NICHT vorkommt:
- Rot (Position ist nicht im LV vereinbart)?
- Gelb (Nachtrag? Position wurde vergessen einzutragen)?
- Ignorieren?

### Frage 3: Toleranz-Grenzen

Sind die vorgeschlagenen Toleranzen fachlich korrekt?
- Menge: ±2 % grün, ±2-5 % gelb, >5 % rot
- Preis: 0 % grün, 0-2 % gelb, >2 % rot

Oder andere Werte? Insbesondere:
- Gibt es VOB/B-Regeln mit festen Grenzen (z. B. 10 %)?
- Gibt es projektspezifische Toleranzen?

### Frage 4: Welche Dokumenttypen müssen vorhanden sein?

Reicht ein Vergleich LV ↔ Rechnung?
Oder muss Aufmaß immer dabei sein?
Oder Nachtrag immer dabei sein?

Beispiel: Wenn nur LV und Rechnung vorliegen, kann man
die Mengen-Abweichung nicht prüfen (weil man das Aufmaß
nicht kennt). Soll dann:
- Nur Preis-Vergleich gemacht werden?
- Warnung angezeigt werden?
- Vergleich abgebrochen werden?

### Frage 5: VOB/B-Paragraphen

Welche VOB/B-Paragraphen sind für die Prüfung relevant?
Sollen bestimmte Paragraphen IMMER referenziert werden?
Sollen sie abhängig vom Fehlertyp sein?

Beispiel: Bei Mengen-Abweichung immer § 2 Abs. 3?
Oder gibt es Fälle, wo auch § 2 Abs. 5 (Nachtrag) relevant ist?

### Frage 6: Umgang mit fehlenden Einheitspreisen

Manche Aufmaß-Positionen haben keine Preise (nur Mengen).
Manche LV-Positionen haben einen EP, manche nicht.
Wie wird der Vergleich durchgeführt, wenn EP fehlt?

Beispiel: LV-Position 05 hat EP=1,95. Rechnung hat dieselbe Position
mit EP=1,95. Aber Aufmaß hat keinen EP. Sollen:
- Nur Mengen verglichen werden (Aufmaß)?
- Warnung angezeigt werden?
- Fehler ausgegeben werden?

### Frage 7: Sortierung und Filterung

Wie soll die Prüf-Ansicht sortiert sein?
- Nach OZ?
- Nach Ampel (rot zuerst)?
- Nach Abweichungs-Prozent?

Und soll der Nutzer filtern können (nur rote anzeigen)?

---

## Vorschlag zur Priorisierung

Für die erste Version (Phase 6):
- Frage 1: Vorläufig "rot" (fehlende Position).
- Frage 2: Vorläufig "rot" (unerwartete Position).
- Frage 3: Vorläufig unsere Werte (±2 % / ±2-5 % / >5 %).
- Frage 4: Vorläufig "Rechnung + Aufmaß können unabhängig fehlen".
- Frage 5: Vorläufig § 2 Abs. 3 bei Menge, § 2 Abs. 5 bei Nachtrag.
- Frage 6: Vorläufig "nur Mengen vergleichen, wenn EP fehlt".
- Frage 7: Vorläufig "nach OZ sortiert, Filter für Ampel".

Diese Werte werden angepasst, sobald der Kunde antwortet.
