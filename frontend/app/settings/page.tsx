"use client";

import { useEffect, useState } from "react";

import { NavLinks } from "@/lib/NavLinks";

const API_BASE = "http://127.0.0.1:8000";

export default function SettingsPage() {
  const [status, setStatus] = useState<{
    configured: boolean;
    source: string;
    model: string;
  } | null>(null);
  const [apiKey, setApiKey] = useState<string>("");
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [isSaving, setIsSaving] = useState<boolean>(false);
  const [isTesting, setIsTesting] = useState<boolean>(false);
  const [isDeleting, setIsDeleting] = useState<boolean>(false);
  const [successMessage, setSuccessMessage] = useState<string>("");
  const [errorMessage, setErrorMessage] = useState<string>("");

  const loadStatus = async () => {
    setIsLoading(true);
    setErrorMessage("");
    setSuccessMessage("");

    try {
      const response = await fetch(`${API_BASE}/api/v1/settings/groq`);
      if (!response.ok) {
        throw new Error("Status konnte nicht geladen werden.");
      }

      const data = await response.json();
      setStatus(data);
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Unbekannter Fehler beim Laden des Status."
      );
    } finally {
      setIsLoading(false);
    }
  };

  const handleSave = async () => {
    setIsSaving(true);
    setErrorMessage("");
    setSuccessMessage("");

    try {
      const response = await fetch(`${API_BASE}/api/v1/settings/groq`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ api_key: apiKey.trim() }),
      });

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(data?.detail || "Speichern fehlgeschlagen.");
      }

      setSuccessMessage(data?.message || "API-Key gespeichert.");
      await loadStatus();
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Unbekannter Fehler beim Speichern."
      );
    } finally {
      setIsSaving(false);
    }
  };

  const handleTest = async () => {
    setIsTesting(true);
    setErrorMessage("");
    setSuccessMessage("");

    try {
      const response = await fetch(`${API_BASE}/api/v1/settings/groq/test`, {
        method: "POST",
      });

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(data?.detail || "Verbindungstest fehlgeschlagen.");
      }

      setSuccessMessage(data?.message || "Verbindung erfolgreich.");
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Unbekannter Fehler beim Verbindungstest."
      );
    } finally {
      setIsTesting(false);
    }
  };

  const handleDelete = async () => {
    setIsDeleting(true);
    setErrorMessage("");
    setSuccessMessage("");

    try {
      const response = await fetch(`${API_BASE}/api/v1/settings/groq`, {
        method: "DELETE",
      });

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(data?.detail || "Löschen fehlgeschlagen.");
      }

      setApiKey("");
      setSuccessMessage(data?.message || "API-Key gelöscht.");
      await loadStatus();
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Unbekannter Fehler beim Löschen."
      );
    } finally {
      setIsDeleting(false);
    }
  };

  useEffect(() => {
    loadStatus();
  }, []);

  return (
    <main className="mx-auto max-w-5xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="mb-6">
        <NavLinks documentId="" />
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-6 flex items-center justify-between gap-4">
          <div>
            <p className="text-sm font-medium uppercase tracking-wide text-slate-500">
              Groq KI-Integration
            </p>
            <h1 className="mt-1 text-2xl font-bold text-slate-900">Einstellungen</h1>
          </div>
        </div>

        {isLoading ? (
          <div className="rounded-lg border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-600">
            Status wird geladen...
          </div>
        ) : (
          <div className="mb-6 rounded-xl border border-slate-200 bg-slate-50 p-4">
            {status?.configured ? (
              <div className="flex items-center gap-2 text-green-700">
                <span className="text-lg">✅</span>
                <span className="font-semibold">Konfiguriert</span>
              </div>
            ) : (
              <div className="flex items-center gap-2 text-amber-700">
                <span className="text-lg">⚠️</span>
                <span className="font-semibold">Nicht konfiguriert</span>
              </div>
            )}

            <div className="mt-3 text-sm text-slate-600">
              <span className="font-medium text-slate-700">Modell:</span> {status?.model || "-"}
            </div>
            <div className="mt-1 text-sm text-slate-600">
              <span className="font-medium text-slate-700">Quelle:</span> {status?.source || "none"}
            </div>
          </div>
        )}

        <div className="space-y-4">
          <div>
            <label htmlFor="groq-api-key" className="mb-2 block text-sm font-medium text-slate-700">
              Groq API-Key
            </label>
            <input
              id="groq-api-key"
              type="password"
              value={apiKey}
              onChange={(event) => setApiKey(event.target.value)}
              placeholder="gsk_..."
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-sm text-slate-900 shadow-sm outline-none transition focus:border-slate-500 focus:ring-2 focus:ring-slate-200"
            />
          </div>

          <div className="flex flex-wrap gap-3">
            <button
              type="button"
              onClick={handleSave}
              disabled={isSaving || isLoading}
              className="inline-flex items-center justify-center rounded-lg border border-slate-300 bg-slate-900 px-4 py-2 text-sm font-medium text-white shadow-sm transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isSaving ? "Speichern..." : "Speichern"}
            </button>

            <button
              type="button"
              onClick={handleTest}
              disabled={isTesting || isLoading}
              className="inline-flex items-center justify-center rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isTesting ? "Teste..." : "Verbindung testen"}
            </button>

            {status?.configured && (
              <button
                type="button"
                onClick={handleDelete}
                disabled={isDeleting}
                className="inline-flex items-center justify-center rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-sm font-medium text-red-700 shadow-sm transition hover:bg-red-100 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {isDeleting ? "Lösche..." : "Löschen"}
              </button>
            )}
          </div>
        </div>

        {successMessage && (
          <div className="mt-6 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
            {successMessage}
          </div>
        )}

        {errorMessage && (
          <div className="mt-6 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {errorMessage}
          </div>
        )}

        <div className="mt-8 rounded-xl border border-slate-200 bg-slate-50 p-5 text-sm leading-7 text-slate-700">
          <h2 className="mb-3 text-lg font-semibold text-slate-900">📖 So bekommst du deinen kostenlosen Groq API-Key:</h2>

          <ol className="list-decimal space-y-1 pl-5">
            <li>Gehe zu https://console.groq.com</li>
            <li>Melde dich kostenlos an (Google, GitHub oder E-Mail)</li>
            <li>Klicke links im Menü auf &apos;API Keys&apos;</li>
            <li>Klicke auf &apos;Create API Key&apos;</li>
            <li>Name: z.B. &apos;VOB-Check&apos;</li>
            <li>Kopiere den Key (beginnt mit &apos;gsk_&apos;)</li>
            <li>Füge ihn oben in das Eingabefeld ein und klicke &apos;Speichern&apos;</li>
          </ol>

          <div className="mt-4 space-y-1 text-slate-600">
            <p>ⓘ Der Key wird nur lokal auf deinem PC gespeichert.</p>
            <p>ⓘ Der Groq Free Tier ist dauerhaft kostenlos.</p>
            <p>ⓘ Reicht für ca. 50-100 Dokumente pro Tag.</p>
          </div>
        </div>
      </div>
    </main>
  );
}
