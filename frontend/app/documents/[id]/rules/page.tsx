"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { NavLinks } from "@/lib/NavLinks";
import { useEffect, useState } from "react";
import { apiUrl } from "@/lib/api";

type RuleViolationItem = {
  id: string;
  project_id: string;
  lv_document_id: string;
  rule_id: string;
  rule_name: string;
  paragraph: string;
  severity: string;
  lv_position_id: string | null;
  comparison_result_id: string | null;
  reason: string;
  created_at: string;
};

export default function RulesPage() {
  const params = useParams<{ id: string }>();
  const documentId = params?.id;
  const [violations, setViolations] = useState<RuleViolationItem[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [errorMessage, setErrorMessage] = useState<string>("");
  const [checkLoading, setCheckLoading] = useState<boolean>(false);
  const [checkError, setCheckError] = useState<string>("");

  const getSeverityInfo = (severity: string) => {
    if (severity === "rot") {
      return { label: "🔴", text: "Verstoß", badgeClass: "bg-red-100 text-red-700" };
    }

    if (severity === "gelb") {
      return { label: "🟡", text: "Prüfen", badgeClass: "bg-amber-100 text-amber-700" };
    }

    return { label: "?", text: severity, badgeClass: "bg-slate-100 text-slate-700" };
  };

  const loadViolations = async () => {
    if (!documentId) {
      setErrorMessage("Dokument-ID fehlt.");
      setIsLoading(false);
      return;
    }

    try {
      setIsLoading(true);
      setErrorMessage("");

      const response = await fetch(apiUrl(`/documents/${documentId}/violations`), {
        method: "GET",
      });

      if (!response.ok) {
        throw new Error("Regelverstöße konnten nicht geladen werden.");
      }

      const data = (await response.json()) as RuleViolationItem[];
      setViolations(data);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Beim Laden der Regelverstöße ist ein Fehler aufgetreten.";
      setErrorMessage(message);
    } finally {
      setIsLoading(false);
    }
  };

  const handleCheck = async () => {
    if (!documentId) return;

    setCheckLoading(true);
    setCheckError("");

    try {
      const response = await fetch(apiUrl(`/documents/${documentId}/check-rules`), {
        method: "POST",
      });

      if (!response.ok) {
        const errorText = await response.text().catch(() => "");
        let detail = "Prüfung fehlgeschlagen.";
        try {
          const parsed = JSON.parse(errorText);
          if (parsed?.detail) detail = parsed.detail;
        } catch {
          // no-op
        }
        throw new Error(detail);
      }

      await loadViolations();
    } catch (error) {
      const message = error instanceof Error ? error.message : "Prüfung fehlgeschlagen.";
      setCheckError(message);
    } finally {
      setCheckLoading(false);
    }
  };

  useEffect(() => {
    if (!documentId) {
      setErrorMessage("Dokument-ID fehlt.");
      setIsLoading(false);
      return;
    }

    void loadViolations();
  }, [documentId]);

  return (
    <main className="mx-auto flex min-h-screen max-w-7xl flex-col gap-8 px-8 py-12">
      <header className="flex items-center justify-between gap-6 border-b border-blue-100 pb-6">
        <div>
          <p className="text-sm font-medium uppercase tracking-wide text-slate-500">VOB/B</p>
          <h1 className="text-2xl font-bold text-slate-900">Regelprüfung</h1>
        </div>
        <NavLinks documentId={documentId ?? ""} />
      </header>

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex items-center justify-between gap-4">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Regeln prüfen</h2>
            <p className="text-sm text-slate-600">
              Prüft die Dokumente gegen VOB/B-Regeln. Gefundene Verstöße werden angezeigt.
            </p>
          </div>
          <button
            type="button"
            onClick={() => void handleCheck()}
            disabled={checkLoading}
            className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50 hover:border-slate-400 disabled:cursor-not-allowed disabled:opacity-70"
          >
            {checkLoading ? "Wird geprüft..." : "Regeln prüfen"}
          </button>
        </div>

        {checkError ? (
          <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {checkError}
          </div>
        ) : null}
      </section>

      {errorMessage ? (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">{errorMessage}</div>
      ) : null}

      {isLoading ? (
        <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">
          Regelprüfung wird geladen...
        </div>
      ) : null}

      {!isLoading && violations.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">
          Keine Regelverstöße gefunden. Alle geprüften Regeln sind erfüllt.
        </div>
      ) : null}

      {!isLoading && violations.length > 0 ? (
        <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-left text-xs md:text-sm text-slate-700">
            <thead className="bg-blue-50/60 text-slate-700">
              <tr>
                <th className="px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">Status</th>
                <th className="px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">Regel</th>
                <th className="px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">Paragraph</th>
                <th className="px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">Begründung</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {violations.map((v) => {
                const info = getSeverityInfo(v.severity);
                return (
                  <tr key={v.id} className="hover:bg-slate-50">
                    <td className="px-5 py-4">
                      <span className={`inline-flex items-center gap-1 rounded-full ${info.badgeClass} px-2.5 py-1 text-xs font-medium`}>
                        <span>{info.label}</span>
                        <span>{info.text}</span>
                      </span>
                    </td>
                    <td className="px-5 py-4 font-medium text-slate-900">{v.rule_name}</td>
                    <td className="px-4 py-3 text-slate-600">{v.paragraph}</td>
                    <td className="px-4 py-3 text-slate-600">{v.reason}</td>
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
