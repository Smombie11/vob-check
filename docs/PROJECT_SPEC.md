# PROJECT_SPEC.md – Bauprüf-Tool

## Ziel
KI-gestütztes Prüfwerkzeug für einen externen Bauleiter.
Prüft Rechnungen, Aufmaße und Nachträge gegen LV, Bauvertrag,
VOB/B, VOB/C und BGB.

## MVP (Phase 0)
- PDF-Upload
- OCR für gescannte Dokumente
- Dokumenttyp-Erkennung
- Datenextraktion
- LV / Rechnung / Aufmaß Strukturierung
- Vergleich LV ↔ Aufmaß ↔ Rechnung
- Grün/Gelb/Rot-Darstellung
- Begründung + Quellenangabe

## Nicht im MVP
- Multi-User
- Cloud-Synchronisation
- Automatische Nachtragsbewertung
- Revisionssichere Signatur
- Mandantenfähigkeit
- Mobile App

## Sprachregelung (verbindlich)
- Nie: "rechtlich falsch", "ungültig", "muss gezahlt werden"
- Immer: "Auffälligkeit erkannt", "Prüfung erforderlich",
  "Nach den hinterlegten Vertragsdaten besteht eine Abweichung"
- Jede Prüfaussage MUSS eine SourceReference haben

## Prinzip
Die KI entscheidet nicht. Die Rule Engine entscheidet.
Das LLM formuliert. Der Mensch bewertet. 
