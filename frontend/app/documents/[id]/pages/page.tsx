"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { Fragment, useEffect, useState } from "react";
import { NavLinks } from "@/lib/NavLinks";
import { PAGE_CONTAINER, PAGE_HEADER, H1, LABEL, CARD, H2, SUBTITLE } from "@/lib/ui";
import { apiUrl } from "@/lib/api";

type DocumentPage = {
  id: string;
  document_id: string;
  page_number: number;
  method: string;
  confidence: number;
  text: string;
  extracted_at: string;
};

type DocumentTypeResult = {
  id: string;
  document_id: string;
  type: string;
  confidence: number;
  reason: string;
  classified_at: string;
};

export default function DocumentPagesPage() {
  const params = useParams<{ id: string }>();
  const documentId = params?.id;
  const [pages, setPages] = useState<DocumentPage[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [errorMessage, setErrorMessage] = useState<string>("");
  const [expandedPageId, setExpandedPageId] = useState<string>("");
  const [classifyLoading, setClassifyLoading] = useState<boolean>(false);
  const [classifyError, setClassifyError] = useState<string>("");
  const [classifyResult, setClassifyResult] = useState<DocumentTypeResult | null>(null);

  // Lädt die Seiten eines Dokuments mit OCR-Ergebnissen aus dem Backend.
  useEffect(() => {
    const loadPages = async () => {
      if (!documentId) {
        setErrorMessage("Dokument-ID fehlt.");
        setIsLoading(false);
        return;
      }

      try {
        setIsLoading(true);
        setErrorMessage("");

        const response = await fetch(apiUrl(`/documents/${documentId}/pages`), {
          method: "GET",
        });

        if (!response.ok) {
          throw new Error("Seiten konnten nicht geladen werden.");
        }

        const data = (await response.json()) as DocumentPage[];
        setPages(data);
      } catch (error) {
        const message = error instanceof Error ? error.message : "Beim Laden der Seiten ist ein Fehler aufgetreten.";
        setErrorMessage(message);
      } finally {
        setIsLoading(false);
      }
    };

    void loadPages();
  }, [documentId]);

  // Rendert die Vorschau mit maximal 200 Zeichen und ergänzt bei Bedarf Auslassungspunkte.
  const renderTextPreview = (text: string) => {
    if (text.length <= 200) {
      return text;
    }

    return `${text.slice(0, 200)}...`;
  };

  const handleClassify = async () => {
    if (!documentId) return;
    setClassifyLoading(true);
    setClassifyError("");
    try {
      const response = await fetch(apiUrl(`/documents/${documentId}/classify`), {
        method: "POST",
      });
      if (!response.ok) {
        const errorText = await response.text().catch(() => "");
        let detail = "Klassifizierung fehlgeschlagen.";
        try {
          const parsed = JSON.parse(errorText);
          if (parsed?.detail) detail = parsed.detail;
        } catch {}
        throw new Error(detail);
      }
      const data = (await response.json()) as DocumentTypeResult;
      setClassifyResult(data);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Klassifizierung fehlgeschlagen.";
      setClassifyError(message);
    } finally {
      setClassifyLoading(false);
    }
  };

  return (
    <main className={PAGE_CONTAINER}>
      <header className={PAGE_HEADER}>
        <div>
          <p className={LABEL}>OCR</p>
          <h1 className={H1}>Seitenübersicht</h1>
        </div>
      </header>

      <NavLinks documentId={documentId ?? ""} />

      <section className={CARD}>
        <div className="mb-4 flex items-center justify-between gap-4">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Dokumenttyp</h2>
            <p className="text-sm text-slate-600">Regelbasierte Klassifizierung (LV, Rechnung, Aufmaß, Nachtrag, Vertrag).</p>
          </div>
          <button
            type="button"
            onClick={() => void handleClassify()}
            disabled={classifyLoading}
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-70"
          >
            {classifyLoading ? "Wird klassifiziert..." : "Klassifizieren"}
          </button>
        </div>

        {classifyError ? (
          <div className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {classifyError}
          </div>
        ) : null}

        {classifyResult ? (
          <div className="flex flex-col gap-2">
            <div className="flex items-center gap-3">
              <span className="text-sm text-slate-600">Typ:</span>
              <span className="inline-flex rounded-full bg-emerald-100 px-2.5 py-1 text-xs font-medium text-emerald-700">
                {classifyResult.type}
              </span>
            </div>
            <div className="flex items-center gap-3">
              <span className="text-sm text-slate-600">Konfidenz:</span>
              <span className="text-sm font-medium text-slate-900">
                {(classifyResult.confidence * 100).toFixed(2)} %
              </span>
            </div>
            <div className="flex items-start gap-3">
              <span className="text-sm text-slate-600">Begründung:</span>
              <span className="text-sm text-slate-700">{classifyResult.reason}</span>
            </div>
          </div>
        ) : null}
      </section>

      {errorMessage ? (
        <div className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700">{errorMessage}</div>
      ) : null}

      {isLoading ? (
        <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">Seiten werden geladen...</div>
      ) : null}

      {!isLoading && pages.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">
          Keine OCR-Seiten vorhanden.
        </div>
      ) : null}

      {!isLoading && pages.length > 0 ? (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-left text-xs md:text-sm text-slate-700">
            <thead className="bg-slate-50 text-slate-700">
              <tr>
                <th className="px-4 py-3 font-medium">Seite</th>
                <th className="px-4 py-3 font-medium">Methode</th>
                <th className="px-4 py-3 font-medium">Konfidenz</th>
                <th className="px-4 py-3 font-medium">Textvorschau</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {pages.map((page) => {
                const pageKey = page.id;
                const isExpanded = expandedPageId === pageKey;

                return (
                  <Fragment key={pageKey}>
                    <tr className="cursor-pointer hover:bg-slate-50" onClick={() => setExpandedPageId((current) => (current === pageKey ? "" : pageKey))}>
                      <td className="px-4 py-3 font-medium text-slate-900">{page.page_number}</td>
                      <td className="px-4 py-3">{page.method}</td>
                      <td className="px-4 py-3">{Number.isFinite(page.confidence) ? `${(page.confidence * 100).toFixed(2)} %` : "0.00 %"}</td>
                      <td className="px-4 py-3 text-slate-600">{renderTextPreview(page.text || "Kein Text verfügbar.")}</td>
                    </tr>

                    {isExpanded ? (
                      <tr>
                        <td colSpan={4} className="bg-slate-50 px-4 py-3">
                          <pre className="max-h-80 overflow-auto whitespace-pre-wrap rounded-md border border-slate-200 bg-white p-3 text-xs leading-6 text-slate-700">
                            {page.text || "Kein Text verfügbar."}
                          </pre>
                        </td>
                      </tr>
                    ) : null}
                  </Fragment>
                );
              })}
            </tbody>
          </table>
        </div>
      ) : null}
    </main>
  );
}
