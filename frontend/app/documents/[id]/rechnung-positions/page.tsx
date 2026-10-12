"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { NavLinks } from "@/lib/NavLinks";
import { useEffect, useState } from "react";

type RechnungPositionItem = {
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

export default function DocumentRechnungPositionsPage() {
  const params = useParams<{ id: string }>();
  const documentId = params?.id;
  const [rechnungPositions, setRechnungPositions] = useState<RechnungPositionItem[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [errorMessage, setErrorMessage] = useState<string>("");
  const [extractLoading, setExtractLoading] = useState<boolean>(false);
  const [extractError, setExtractError] = useState<string>("");
  const [extractKiLoading, setExtractKiLoading] = useState<boolean>(false);
  const [extractKiError, setExtractKiError] = useState<string>("");
  const [extractKiSuccess, setExtractKiSuccess] = useState<boolean>(false);

  const loadRechnungPositions = async () => {
    if (!documentId) {
      setErrorMessage("Dokument-ID fehlt.");
      setIsLoading(false);
      return;
    }

    try {
      setIsLoading(true);
      setErrorMessage("");

      const response = await fetch(`http://127.0.0.1:8000/api/v1/documents/${documentId}/rechnung-positions`, {
        method: "GET",
      });

      if (!response.ok) {
        throw new Error("Rechnungspositionen konnten nicht geladen werden.");
      }

      const data = (await response.json()) as RechnungPositionItem[];
      setRechnungPositions(data);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Beim Laden der Rechnungspositionen ist ein Fehler aufgetreten.";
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

    void loadRechnungPositions();
  }, [documentId]);

  const handleExtractRechnung = async () => {
    if (!documentId) return;
    setExtractLoading(true);
    setExtractError("");

    try {
      const response = await fetch(`http://127.0.0.1:8000/api/v1/documents/${documentId}/extract-rechnung`, {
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

      await loadRechnungPositions();
    } catch (error) {
      const message = error instanceof Error ? error.message : "Extraktion fehlgeschlagen.";
      setExtractError(message);
    } finally {
      setExtractLoading(false);
    }
  };

  const handleExtractRechnungKi = async () => {
    if (!documentId) return;
    setExtractKiLoading(true);
    setExtractKiError("");
    setExtractKiSuccess(false);

    try {
      const response = await fetch(`http://127.0.0.1:8000/api/v1/documents/${documentId}/extract-rechnung-ki`, {
        method: "POST",
      });

      if (!response.ok) {
        const errorText = await response.text().catch(() => "");
        let detail = "KI-Extraktion fehlgeschlagen.";
        try {
          const parsed = JSON.parse(errorText);
          if (parsed?.detail) detail = parsed.detail;
        } catch {}
        throw new Error(detail);
      }

      await loadRechnungPositions();
      setExtractKiSuccess(true);
      setTimeout(() => setExtractKiSuccess(false), 4000);
    } catch (error) {
      const message = error instanceof Error ? error.message : "KI-Extraktion fehlgeschlagen.";
      setExtractKiError(message);
    } finally {
      setExtractKiLoading(false);
    }
  };

  const formatNumber = (value: number | null, fractionDigits: number = 2) => {
    if (value === null || value === undefined) return "–";
    return value.toLocaleString("de-DE", {
      minimumFractionDigits: fractionDigits,
      maximumFractionDigits: fractionDigits,
    });
  };

  return (
    <main className="mx-auto flex min-h-screen max-w-7xl flex-col gap-8 px-8 py-12">
      <header className="flex items-center justify-between gap-6 border-b border-blue-100 pb-6">
        <div>
          <p className="text-sm font-medium uppercase tracking-wide text-slate-500">Rechnung</p>
          <h1 className="text-2xl font-bold text-slate-900">Rechnungspositionen</h1>
        </div>
        <NavLinks documentId={documentId ?? ""} />
      </header>

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex items-center justify-between gap-4">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Positionen extrahieren</h2>
            <p className="text-sm text-slate-600">
              <strong>Extrahieren:</strong> regelbasiert (schnell). <strong>✨ KI-Extraktion:</strong> nutzt Groq – präziser bei unstrukturierten Rechnungen, dauert ~5–15 s.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={() => void handleExtractRechnung()}
              disabled={extractLoading || extractKiLoading}
              className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50 hover:border-slate-400 disabled:cursor-not-allowed disabled:opacity-70"
            >
              {extractLoading ? "Wird extrahiert..." : "Extrahieren"}
            </button>

            <button
              type="button"
              onClick={() => void handleExtractRechnungKi()}
              disabled={extractLoading || extractKiLoading}
              className="inline-flex items-center justify-center gap-2 rounded-lg border border-transparent bg-blue-600 px-4 py-2 text-sm font-medium text-white shadow-sm transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-70"
              title="Verwendet die KI (Groq) zur Erkennung der Rechnungspositionen"
            >
              {extractKiLoading ? (
                <>
                  <span className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
                  KI analysiert…
                </>
              ) : (
                <>✨ KI-Extraktion</>
              )}
            </button>
          </div>
        </div>

        {extractError ? (
          <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {extractError}
          </div>
        ) : null}

        {extractKiError ? (
          <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">{extractKiError}</div>
        ) : null}

        {extractKiSuccess ? (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-700">
            ✅ KI-Extraktion erfolgreich abgeschlossen.
          </div>
        ) : null}

        {extractKiLoading ? (
          <div className="rounded-xl border border-blue-200 bg-blue-50 p-4 text-sm text-blue-700">
            🧠 Die KI analysiert die OCR-Seiten… Das kann bis zu 15 Sekunden dauern.
          </div>
        ) : null}
      </section>

      {errorMessage ? (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">{errorMessage}</div>
      ) : null}

      {isLoading ? (
        <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">Rechnungspositionen werden geladen...</div>
      ) : null}

      {!isLoading && rechnungPositions.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">
          Keine Rechnungspositionen vorhanden. Erst "Extrahieren" klicken.
        </div>
      ) : null}

      {!isLoading && rechnungPositions.length > 0 ? (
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
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {rechnungPositions.map((position) => (
                <tr key={position.id} className="hover:bg-slate-50">
                  <td className="px-5 py-4 font-medium text-slate-900">{position.oz}</td>
                  <td className="px-5 py-4">{position.description}</td>
                  <td className="px-5 py-4">{formatNumber(position.quantity)}</td>
                  <td className="px-5 py-4">{position.unit || "–"}</td>
                  <td className="px-5 py-4">{formatNumber(position.unit_price)}</td>
                  <td className="px-5 py-4">{formatNumber(position.total_price)}</td>
                  <td className="px-5 py-4">{position.page_number}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </main>
  );
}
