# DATA_MODEL.md – Bauprüf-Tool

## Entitäten
- Project
- Contract
- Document
- LV, LVPosition
- Invoice, InvoicePosition
- Measurement, MeasurementPosition
- ChangeOrder, ChangeOrderPosition
- Check, CheckResult
- SourceReference

## Beziehungen
- Project 1─* Contract
- Project 1─* Document
- Project 1─* LV
- LV 1─* LVPosition
- Project 1─* Invoice
- Invoice 1─* InvoicePosition
- Project 1─* Measurement
- Measurement 1─* MeasurementPosition
- Project 1─* ChangeOrder
- ChangeOrder 1─* ChangeOrderPosition
- Project 1─* Check
- Check 1─* CheckResult
- CheckResult 1─* SourceReference
- Document 1─* SourceReference

## Wichtige Felder
- LVPosition: oz, description, unit, quantity, unit_price, total_price, page
- InvoicePosition: oz, description, unit, quantity, unit_price, total_price, lv_position_id, page
- MeasurementPosition: oz, description, unit, quantity, formula, lv_position_id, page
- CheckResult: severity (green/yellow/red), message, explanation
- SourceReference: document_id, page, position_oz, excerpt

## Phase 0
In Phase 0 werden die Modelle NICHT implementiert.
Sie werden nur in dieser Datei dokumentiert. 
