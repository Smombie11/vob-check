"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { NavLinks } from "@/lib/NavLinks";
import { useEffect, useState } from "react";

type LVPositionItem = {
  id: string;
  document_id: string;
  oz: string;
  description: string;
  unit: string;
  quantity: number | null;
  unit_price: number | null;
  total_price: number | null;
  page_number: number;
  source_text: string;
  extracted_at: string;
};

type EditableField = "oz" | "description" | "unit" | "quantity" | "unit_price" | "total_price";

export default function DocumentPositionsPage() {
  const params = useParams<{ id: string }>();
  const documentId = params?.id;
  const [positions, setPositions] = useState<LVPositionItem[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [errorMessage, setErrorMessage] = useState<string>("");
  const [extractLoading, setExtractLoading] = useState<boolean>(false);
  const [extractError, setExtractError] = useState<string>("");

  // Editier-States pro Zelle
  const [editing, setEditing] = useState<{ id: string; field: EditableField } | null>(null);
  const [editValue, setEditValue] = useState<string>("");
  const [savingById, setSavingById] = useState<Record<string, boolean>>({});
  const [savedById, setSavedById] = useState<Record<string, boolean>>({});
  const [saveErrorById, setSaveErrorById] = useState<Record<string, string>>({});

  const loadPositions = async () => {
    if (!documentId) {
      setErrorMessage("Dokument-ID fehlt.");
      setIsLoading(false);
      return;
    }

    try {
      setIsLoading(true);
      setErrorMessage("");

      const response = await fetch(`http://127.0.0.1:8000/api/v1/documents/${documentId}/positions`, {
        method: "GET",
      });

      if (!response.ok) {
        throw new Error("Positionen konnten nicht geladen werden.");
      }

      const data = (await response.json()) as LVPositionItem[];
      setPositions(data);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Beim Laden der Positionen ist ein Fehler aufgetreten.";
      setErrorMessage(message);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    if (!documentId) {
      setErrorMessage("Dokument-ID fehlt.");
      setIsLoading(false);
      return;
    }

    void loadPositions();
  }, [documentId]);

  const handleExtract = async () => {
    if (!documentId) return;
    setExtractLoading(true);
    setExtractError("");

    try {
      const response = await fetch(`http://127.0.0.1:8000/api/v1/documents/${documentId}/extract`, {
        method: "POST",
      });

      if (!response.ok) {
        const errorText = await response.text().catch(() => "");
        let detail = "Extraktion fehlgeschlagen.";
        try {
          const parsed = JSON.parse(errorText);
          if (parsed?.detail) detail = parsed.detail;
        } catch {}
        throw new Error(detail);
      }

      await loadPositions();
    } catch (error) {
      const message = error instanceof Error ? error.message : "Extraktion fehlgeschlagen.";
      setExtractError(message);
    } finally {
      setExtractLoading(false);
    }
  };

  const startEdit = (position: LVPositionItem, field: EditableField) => {
    const raw = position[field];
    let value = "";
    if (raw !== null && raw !== undefined) {
      if (field === "quantity" || field === "unit_price" || field === "total_price") {
        value = String(raw).replace(".", ",");
      } else {
        value = String(raw);
      }
    }
    setEditing({ id: position.id, field });
    setEditValue(value);
  };

  const cancelEdit = () => {
    setEditing(null);
    setEditValue("");
  };

  const parseNumber = (input: string): number | null => {
    const trimmed = input.trim();
    if (!trimmed || trimmed === "-" || trimmed === "–") return null;
    // Deutsches Format: 1.234,56 → 1234.56
    const cleaned = trimmed.replace(/\./g, "").replace(",", ".");
    const parsed = parseFloat(cleaned);
    return isNaN(parsed) ? null : parsed;
  };

  const saveEdit = async () => {
    if (!editing) return;
    const { id, field } = editing;

    setSavingById((prev) => ({ ...prev, [id]: true }));
    setSaveErrorById((prev) => ({ ...prev, [id]: "" }));

    try {
      let value: string | number | null;
      if (field === "quantity" || field === "unit_price" || field === "total_price") {
        value = parseNumber(editValue);
      } else {
        value = editValue;
      }

      const response = await fetch(`http://127.0.0.1:8000/api/v1/positions/${id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ [field]: value }),
      });

      if (!response.ok) {
        throw new Error("Speichern fehlgeschlagen.");
      }

      const updated = (await response.json()) as LVPositionItem;
      setPositions((prev) => prev.map((p) => (p.id === id ? updated : p)));
      setSavedById((prev) => ({ ...prev, [id]: true }));
      setTimeout(() => {
        setSavedById((prev) => ({ ...prev, [id]: false }));
      }, 2000);
      cancelEdit();
    } catch (error) {
      const message = error instanceof Error ? error.message : "Speichern fehlgeschlagen.";
      setSaveErrorById((prev) => ({ ...prev, [id]: message }));
    } finally {
      setSavingById((prev) => ({ ...prev, [id]: false }));
    }
  };

  const onKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") {
      e.preventDefault();
      void saveEdit();
    } else if (e.key === "Escape") {
      e.preventDefault();
      cancelEdit();
    }
  };

  const formatNumber = (value: number | null, fractionDigits: number = 2) => {
    if (value === null || value === undefined) return "–";
    return value.toLocaleString("de-DE", {
      minimumFractionDigits: fractionDigits,
      maximumFractionDigits: fractionDigits,
    });
  };

  const renderCell = (position: LVPositionItem, field: EditableField, display: string) => {
    const isEditing = editing?.id === position.id && editing.field === field;
    const isSaving = savingById[position.id];

    if (isEditing) {
      return (
        <input
          type="text"
          value={editValue}
          onChange={(e) => setEditValue(e.target.value)}
          onKeyDown={onKeyDown}
          onBlur={() => void saveEdit()}
          autoFocus
          disabled={isSaving}
          className="w-full rounded border border-blue-400 bg-white px-2 py-1 text-sm focus:outline-none focus:ring-2 focus:ring-blue-300"
        />
      );
    }

    return (
      <div
        onClick={() => !isSaving && startEdit(position, field)}
        className="cursor-pointer rounded px-1 py-0.5 hover:bg-blue-50"
        title="Klicken zum Bearbeiten"
      >
        {display}
      </div>
    );
  };

  return (
    <main className="mx-auto flex min-h-screen max-w-7xl flex-col gap-8 px-8 py-12">
      <header className="flex items-center justify-between gap-6 border-b border-blue-100 pb-6">
        <div>
          <p className="text-sm font-medium uppercase tracking-wide text-slate-500">LV</p>
          <h1 className="text-2xl font-bold text-slate-900">LV-Positionen</h1>
          <p className="mt-1 text-sm text-slate-500">
            Klick auf eine Zelle, um sie zu bearbeiten. Enter speichert, Escape bricht ab.
          </p>
        </div>
        <NavLinks documentId={documentId ?? ""} />
      </header>

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex items-center justify-between gap-4">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Positionen extrahieren</h2>
            <p className="text-sm text-slate-600">Extrahiert LV-Positionen aus den OCR-Seiten. Überschreibt vorhandene Positionen.</p>
          </div>
          <button
            type="button"
            onClick={() => void handleExtract()}
            disabled={extractLoading}
            className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50 hover:border-slate-400 disabled:cursor-not-allowed disabled:opacity-70"
          >
            {extractLoading ? "Wird extrahiert..." : "Extrahieren"}
          </button>
        </div>

        {extractError ? (
          <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {extractError}
          </div>
        ) : null}
      </section>

      {errorMessage ? (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">{errorMessage}</div>
      ) : null}

      {isLoading ? (
        <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">Positionen werden geladen...</div>
      ) : null}

      {!isLoading && positions.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">
          Keine Positionen vorhanden. Erst "Extrahieren" klicken.
        </div>
      ) : null}

      {!isLoading && positions.length > 0 ? (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm text-slate-700">
            <thead className="bg-blue-50/60 text-slate-700">
              <tr>
                <th className="px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">OZ</th>
                <th className="px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">Beschreibung</th>
                <th className="px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">Menge</th>
                <th className="px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">Einheit</th>
                <th className="px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">EP netto</th>
                <th className="px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">GP netto</th>
                <th className="px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">Seite</th>
                <th className="px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {positions.map((position) => (
                <tr key={position.id} className="hover:bg-slate-50">
                  <td className="px-5 py-4 font-medium text-slate-900">
                    {renderCell(position, "oz", position.oz)}
                  </td>
                  <td className="px-4 py-3 max-w-md">
                    {renderCell(position, "description", position.description)}
                  </td>
                  <td className="px-5 py-4">
                    {renderCell(position, "quantity", formatNumber(position.quantity))}
                  </td>
                  <td className="px-5 py-4">
                    {renderCell(position, "unit", position.unit || "–")}
                  </td>
                  <td className="px-5 py-4">
                    {renderCell(position, "unit_price", formatNumber(position.unit_price))}
                  </td>
                  <td className="px-5 py-4">
                    {renderCell(position, "total_price", formatNumber(position.total_price))}
                  </td>
                  <td className="px-5 py-4">{position.page_number}</td>
                  <td className="px-5 py-4">
                    {savingById[position.id] ? (
                      <span className="text-xs text-blue-600">Speichert...</span>
                    ) : saveErrorById[position.id] ? (
                      <span className="text-xs text-red-600">{saveErrorById[position.id]}</span>
                    ) : savedById[position.id] ? (
                      <span className="text-xs text-emerald-600">✓ Gespeichert</span>
                    ) : (
                      <span className="text-xs text-slate-400">–</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </main>
  );
}
