"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { NavLinks } from "@/lib/NavLinks";
import { useEffect, useState } from "react";

type ComparisonItem = {
  id: string;
  lv_document_id: string;
  lv_position_id: string;
  rechnung_position_id: string | null;
  aufmass_position_id: string | null;
  status: string;
  deviation_type: string;
  deviation_value: number | null;
  reason: string;
  vob_reference: string | null;
  created_at: string;
};

type LVPositionItem = {
  id: string;
  oz: string;
  description: string;
  unit: string;
  quantity: number | null;
  unit_price: number | null;
  total_price: number | null;
};

type DocumentOption = {
  id: string;
  filename: string;
  status: string;
  uploaded_at: string | null;
};

export default function DocumentComparisonsPage() {
  const params = useParams<{ id: string }>();
  const documentId = params?.id;

  const [comparisons, setComparisons] = useState<ComparisonItem[]>([]);
  const [lvPositions, setLvPositions] = useState<LVPositionItem[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [errorMessage, setErrorMessage] = useState<string>("");
  const [compareLoading, setCompareLoading] = useState<boolean>(false);
  const [compareError, setCompareError] = useState<string>("");
  const [rechnungId, setRechnungId] = useState<string>("");
  const [aufmassId, setAufmassId] = useState<string>("");
  const [documentsByType, setDocumentsByType] = useState<{
    lv: DocumentOption[];
    rechnung: DocumentOption[];
    aufmass: DocumentOption[];
    nachtrag: DocumentOption[];
    unknown: DocumentOption[];
  } | null>(null);

  const loadComparisons = async () => {
    if (!documentId) {
      setErrorMessage("Dokument-ID fehlt.");
      setIsLoading(false);
      return;
    }

    try {
      setIsLoading(true);
      setErrorMessage("");

      const response = await fetch(`http://127.0.0.1:8000/api/v1/documents/${documentId}/comparisons`, {
        method: "GET",
      });

      if (!response.ok) {
        throw new Error("Vergleichsergebnisse konnten nicht geladen werden.");
      }

      const data = (await response.json()) as ComparisonItem[];
      setComparisons(data);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Beim Laden der Vergleichsergebnisse ist ein Fehler aufgetreten.";
      setErrorMessage(message);
    } finally {
      setIsLoading(false);
    }
  };

  const loadLvPositions = async () => {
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
        throw new Error("LV-Positionen konnten nicht geladen werden.");
      }

      const data = (await response.json()) as LVPositionItem[];
      setLvPositions(data);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Beim Laden der LV-Positionen ist ein Fehler aufgetreten.";
      setErrorMessage(message);
    } finally {
      setIsLoading(false);
    }
  };

  const loadDocumentsByType = async () => {
    try {
      const response = await fetch("http://127.0.0.1:8000/api/v1/documents/grouped-by-type", {
        method: "GET",
      });
      if (!response.ok) throw new Error("Dokumente konnten nicht geladen werden.");
      const data = await response.json();
      setDocumentsByType(data);
    } catch (error) {
      console.error("Fehler beim Laden der Dokumente:", error);
    }
  };

  useEffect(() => {
    const handleLoad = async () => {
      if (!documentId) {
        setErrorMessage("Dokument-ID fehlt.");
        setIsLoading(false);
        return;
      }

      await Promise.all([
        loadComparisons(),
        loadLvPositions(),
        loadDocumentsByType(),
      ]);
    };

    void handleLoad();
  }, [documentId]);

  const handleCompare = async () => {
    if (!documentId) return;
    setCompareLoading(true);
    setCompareError("");

    try {
      const params = new URLSearchParams();
      if (rechnungId) params.set("rechnung_document_id", rechnungId);
      if (aufmassId) params.set("aufmass_document_id", aufmassId);

      const response = await fetch(
        `http://127.0.0.1:8000/api/v1/documents/${documentId}/compare?${params}`,
        {
          method: "POST",
        },
      );

      if (!response.ok) {
        const errorText = await response.text().catch(() => "");
        let detail = "Vergleich fehlgeschlagen.";
        try {
          const parsed = JSON.parse(errorText);
          if (parsed?.detail) detail = parsed.detail;
        } catch {
          // ignore parse errors
        }
        throw new Error(detail);
      }

      await loadComparisons();
    } catch (error) {
      const message = error instanceof Error ? error.message : "Vergleich fehlgeschlagen.";
      setCompareError(message);
    } finally {
      setCompareLoading(false);
    }
  };

  const handleDownloadReport = async () => {
    if (!documentId) return;
    setCompareError("");

    try {
      const url = `http://127.0.0.1:8000/api/v1/documents/${documentId}/report`;
      const response = await fetch(url);
      if (!response.ok) {
        let detail = "PDF-Bericht konnte nicht erstellt werden.";
        try {
          const data = await response.json();
          if (typeof data?.detail === "string") detail = data.detail;
        } catch {
          // Die Detailmeldung ist nicht immer JSON.
        }
        throw new Error(detail);
      }

      const blob = await response.blob();
      const downloadUrl = URL.createObjectURL(blob);
      const link = window.document.createElement("a");
      link.href = downloadUrl;
      link.download = `pruefbericht_${documentId.slice(0, 8)}.pdf`;
      window.document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(downloadUrl);
    } catch (error) {
      const message = error instanceof Error ? error.message : "PDF-Bericht konnte nicht erstellt werden.";
      setCompareError(message);
    }
  };

  const getStatusInfo = (status: string) => {
    if (status === "gruen") {
      return { label: "🟢", text: "OK", badgeClass: "bg-emerald-100 text-emerald-700" };
    }
    if (status === "gelb") {
      return { label: "🟡", text: "Prüfen", badgeClass: "bg-amber-100 text-amber-700" };
    }
    if (status === "rot") {
      return { label: "🔴", text: "Fehler", badgeClass: "bg-red-100 text-red-700" };
    }
    return { label: "?", text: status, badgeClass: "bg-slate-100 text-slate-700" };
  };

  const formatNumber = (value: number | null, fractionDigits: number = 2) => {
    if (value === null || value === undefined) return "–";
    return value.toLocaleString("de-DE", {
      minimumFractionDigits: fractionDigits,
      maximumFractionDigits: fractionDigits,
    });
  };

  const ozById = new Map(lvPositions.map((p) => [p.id, p]));

  return (
    <main className="mx-auto flex min-h-screen max-w-7xl flex-col gap-8 px-8 py-12">
      <header className="flex items-center justify-between gap-6 border-b border-blue-100 pb-6">
        <div>
          <p className="text-sm font-medium uppercase tracking-wide text-slate-500">Prüfung</p>
          <h1 className="text-2xl font-bold text-slate-900">Vergleichsergebnisse</h1>
        </div>
        <NavLinks documentId={documentId ?? ""} />
      </header>

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4">
          <h2 className="text-lg font-semibold text-slate-900">Vergleich durchführen</h2>
          <p className="text-sm text-slate-600">
            Wähle eine Rechnung und/oder ein Aufmaß aus. Nur Dokumente mit Status "processed" enthalten bereits extrahierte Positionen.
          </p>
        </div>

        <div className="mb-4 grid grid-cols-1 gap-3 md:grid-cols-2">
          <div>
            <label className="mb-1 block text-sm font-medium text-slate-700">
              Rechnung (optional)
            </label>
            <select
              value={rechnungId}
              onChange={(e) => setRechnungId(e.target.value)}
              className="w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-700"
            >
              <option value="">– Keine Rechnung auswählen –</option>
              {(documentsByType?.rechnung ?? []).map((doc) => (
                <option key={doc.id} value={doc.id}>
                  {doc.filename}
                  {doc.status !== "processed" ? " (nicht extrahiert)" : ""}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium text-slate-700">
              Aufmaß (optional)
            </label>
            <select
              value={aufmassId}
              onChange={(e) => setAufmassId(e.target.value)}
              className="w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-700"
            >
              <option value="">– Kein Aufmaß auswählen –</option>
              {(documentsByType?.aufmass ?? []).map((doc) => (
                <option key={doc.id} value={doc.id}>
                  {doc.filename}
                  {doc.status !== "processed" ? " (nicht extrahiert)" : ""}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => void handleCompare()}
            disabled={compareLoading}
            className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50 hover:border-slate-400 disabled:cursor-not-allowed disabled:opacity-70"
          >
            {compareLoading ? "Vergleiche..." : "Vergleichen"}
          </button>
          <button
            type="button"
            onClick={() => void loadComparisons()}
            disabled={isLoading}
            className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50 hover:border-slate-400 disabled:cursor-not-allowed disabled:opacity-70"
          >
            Neu laden
          </button>
          <button
            type="button"
            onClick={handleDownloadReport}
            disabled={comparisons.length === 0}
            className="inline-flex items-center justify-center gap-2 rounded-lg border border-emerald-300 bg-emerald-50 px-4 py-2 text-sm font-medium text-emerald-700 shadow-sm transition hover:bg-emerald-100 disabled:cursor-not-allowed disabled:opacity-50"
            title="PDF-Prüfbericht herunterladen"
          >
            📄 PDF-Bericht
          </button>
        </div>

        {compareError ? (
          <div className="mt-4 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {compareError}
          </div>
        ) : null}
      </section>

      {errorMessage ? (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">{errorMessage}</div>
      ) : null}

      {isLoading ? (
        <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">
          Vergleichsergebnisse werden geladen...
        </div>
      ) : null}

      {!isLoading && comparisons.length === 0 && lvPositions.length === 0 ? (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-6 text-sm text-amber-700">
          <p className="font-semibold">Hinweis</p>
          <p className="mt-2">
            Diese Seite vergleicht LV-Positionen mit Rechnung und/oder Aufmaß.
            Die aktuelle Dokument-ID ist aber kein LV (keine LV-Positionen vorhanden).
          </p>
          <p className="mt-2">
            Gehe zu einem LV-Dokument in der{" "}
            <Link href="/documents" className="font-medium underline">
              Dokumentenliste
            </Link>
            {" "}und klicke dort auf "Prüfung".
          </p>
        </div>
      ) : null}

      {!isLoading && comparisons.length === 0 && lvPositions.length > 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">
          Noch kein Vergleich durchgeführt. Rechnungs- und/oder Aufmaß-ID angeben, dann "Vergleichen" klicken.
        </div>
      ) : null}

      {!isLoading && comparisons.length > 0 ? (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm text-slate-700">
            <thead className="bg-blue-50/60 text-slate-700">
              <tr>
                <th className="px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">Status</th>
                <th className="px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">OZ</th>
                <th className="px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">Beschreibung</th>
                <th className="px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">Abweichung</th>
                <th className="px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">Begründung</th>
                <th className="px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">VOB/BGB</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {comparisons.map((c) => {
                const lv = ozById.get(c.lv_position_id);
                const info = getStatusInfo(c.status);
                return (
                  <tr key={c.id} className="hover:bg-slate-50">
                    <td className="px-5 py-4">
                      <span className={`inline-flex items-center gap-1 rounded-full ${info.badgeClass} px-2.5 py-1 text-xs font-medium`}>
                        <span>{info.label}</span>
                        <span>{info.text}</span>
                      </span>
                    </td>
                    <td className="px-5 py-4 font-medium text-slate-900">{lv?.oz ?? "?"}</td>
                    <td className="px-5 py-4">{lv?.description ?? "?"}</td>
                    <td className="px-5 py-4">
                      {c.deviation_value !== null
                        ? `${c.deviation_value >= 0 ? "+" : ""}${c.deviation_value.toFixed(2)} %`
                        : "–"}
                    </td>
                    <td className="px-4 py-3 text-slate-600">{c.reason}</td>
                    <td className="px-4 py-3 text-xs text-slate-600">{c.vob_reference ?? "–"}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      ) : null}
    </main>
  );
}
