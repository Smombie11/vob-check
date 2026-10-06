# CHECK_RULES.md – Bauprüf-Tool

## Farbschema
- 🟢 GRÜN: Position stimmt mit LV und Aufmaß überein
- 🟡 GELB: Unklar / KI unsicher / manuell prüfen
- 🔴 ROT: Eindeutige Abweichung nach hinterlegten Daten

## Regelkategorien
- Mathematisch (deterministisch)
- Mengen (deterministisch)
- Preise (deterministisch)
- Vertrag (RAG + LLM + Mensch)
- Formal (deterministisch + LLM)
- Dokumente (LLM + Mensch)
- Nachträge (LLM + Mensch)

## Beispielregeln (Auszug)
1. EP × Menge = GP
2. Summe GP = Rechnungssumme
3. Abgerechnete Menge > LV-Menge → ROT
4. Abgerechnete Menge ≠ Aufmaßmenge → ROT
5. EP ≠ LV-EP → ROT
6. Position nicht im LV → ROT
7. Doppelte Position → ROT
8. Nachtrag ohne Vereinbarung → GELB
9. VOB/B §2 nicht erfüllt → GELB
10. Pflichtfelder fehlen → ROT
... (mindestens 20 Regeln in Phase 7)

## Wichtige Regel
Severity wird AUSSCHLIESSLICH von der Rule Engine gesetzt.
Das LLM darf Severity NICHT ändern.
Vertragsregeln (VOB/B etc.) setzen IMMER GELB, nie ROT.

## Phase 0
In Phase 0 werden KEINE Regeln implementiert.
Diese Datei ist die Spezifikation für Phase 7. 
