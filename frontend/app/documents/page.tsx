"use client";

import Link from "next/link";
import { Fragment, useEffect, useState } from "react";
import { NavLinks } from "@/lib/NavLinks";
import { useProject } from "@/lib/ProjectContext";
import { BTN_PRIMARY, BTN_SMALL, BTN_DANGER, LINK } from "@/lib/ui";
import { apiUrl } from "@/lib/api";

type DocumentItem = {
  id: string;
  filename: string;
  file_size: number;
  uploaded_at: string;
  status: string;
};

export default function DocumentsPage() {
  const { activeProject, projects, isLoading: isProjectLoading } = useProject();
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [errorMessage, setErrorMessage] = useState<string>("");
  const [ocrLoadingById, setOcrLoadingById] = useState<Record<string, boolean>>({});
  const [ocrErrorById, setOcrErrorById] = useState<Record<string, string>>({});
  const [ocrDoneById, setOcrDoneById] = useState<Record<string, boolean>>({});
  const [deleteLoadingById, setDeleteLoadingById] = useState<Record<string, boolean>>({});
  const [deleteErrorById, setDeleteErrorById] = useState<Record<string, string>>({});
  const [moveDocumentId, setMoveDocumentId] = useState<string | null>(null);
  const [moveTargetProjectId, setMoveTargetProjectId] = useState<string>("");

  // Lädt alle Dokumente aus dem Backend. Wird bei Initialisierung und nach einem Upload erneut aufgerufen.
  const refreshDocuments = async () => {
    try {
      setIsLoading(true);
      setErrorMessage("");

      const projectId = activeProject?.id ?? "default";
      const url = apiUrl(`/documents?project_id=${projectId}`);

      const response = await fetch(url, {
        method: "GET",
      });

      if (!response.ok) {
        throw new Error("Dokumente konnten nicht geladen werden.");
      }

      const data = (await response.json()) as DocumentItem[];
      setDocuments(data);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Beim Laden der Dokumente ist ein Fehler aufgetreten.";
      setErrorMessage(message);
    } finally {
      setIsLoading(false);
    }
  };

  // Startet die OCR für ein einzelnes Dokument und setzt den passenden Zeilenstatus.
  const handleOcrStart = async (documentId: string) => {
    setOcrLoadingById((previous) => ({ ...previous, [documentId]: true }));
    setOcrErrorById((previous) => ({ ...previous, [documentId]: "" }));

    try {
      const response = await fetch(apiUrl(`/documents/${documentId}/ocr`), {
        method: "POST",
      });

      if (!response.ok) {
        const errorText = await response.text().catch(() => "");
        throw new Error(errorText || "OCR konnte nicht gestartet werden.");
      }

      setOcrDoneById((previous) => ({ ...previous, [documentId]: true }));
    } catch (error) {
      const message = error instanceof Error ? error.message : "OCR konnte nicht gestartet werden.";
      setOcrErrorById((previous) => ({ ...previous, [documentId]: message }));
    } finally {
      setOcrLoadingById((previous) => ({ ...previous, [documentId]: false }));
    }
  };

  // Verschiebt ein Dokument in ein anderes Projekt.
  const handleMoveDocument = async (documentId: string, newProjectId: string) => {
    if (!newProjectId || newProjectId === activeProject?.id) {
      setMoveDocumentId(null);
      setMoveTargetProjectId("");
      return;
    }

    const formData = new FormData();
    formData.append("project_id", newProjectId);

    try {
      const response = await fetch(apiUrl(`/documents/${documentId}/project`), {
        method: "PUT",
        body: formData,
      });

      if (!response.ok) {
        const errorText = await response.text().catch(() => "");
        throw new Error(errorText || "Dokument konnte nicht verschoben werden.");
      }

      setMoveDocumentId(null);
      setMoveTargetProjectId("");
      await refreshDocuments();
    } catch (error) {
      const message = error instanceof Error ? error.message : "Dokument konnte nicht verschoben werden.";
      setErrorMessage(message);
    }
  };

  // Löscht ein Dokument nach Bestätigung und lädt die Liste neu.
  const handleDelete = async (documentId: string, filename: string) => {
    const confirmed = window.confirm(
      `Dokument "${filename}" wirklich löschen?\n\nAlle zugehörigen Positionen, Vergleiche und Prüfungen werden ebenfalls gelöscht.`
    );
    if (!confirmed) {
      return;
    }

    setDeleteLoadingById((previous) => ({ ...previous, [documentId]: true }));
    setDeleteErrorById((previous) => ({ ...previous, [documentId]: "" }));

    try {
      const response = await fetch(apiUrl(`/documents/${documentId}`), {
        method: "DELETE",
      });

      if (!response.ok && response.status !== 204) {
        const errorText = await response.text().catch(() => "");
        throw new Error(errorText || "Dokument konnte nicht gelöscht werden.");
      }

      await refreshDocuments();
    } catch (error) {
      const message = error instanceof Error ? error.message : "Dokument konnte nicht gelöscht werden.";
      setDeleteErrorById((previous) => ({ ...previous, [documentId]: message }));
    } finally {
      setDeleteLoadingById((previous) => ({ ...previous, [documentId]: false }));
    }
  };

  useEffect(() => {
    if (isProjectLoading || !activeProject?.id) {
      return;
    }

    const loadDocuments = async () => {
      try {
        setIsLoading(true);
        setErrorMessage("");
        const projectId = activeProject.id;
        const res = await fetch(apiUrl(`/documents?project_id=${projectId}`));
        if (!res.ok) {
          throw new Error("Dokumente konnten nicht geladen werden.");
        }
        const data = (await res.json()) as DocumentItem[];
        setDocuments(data);
      } catch (error) {
        const message = error instanceof Error ? error.message : "Beim Laden der Dokumente ist ein Fehler aufgetreten.";
        setErrorMessage(message);
        setDocuments([]);
      } finally {
        setIsLoading(false);
      }
    };

    void loadDocuments();

    const handleRefresh = () => {
      void loadDocuments();
    };

    window.addEventListener("documents:refresh", handleRefresh);

    return () => {
      window.removeEventListener("documents:refresh", handleRefresh);
    };
  }, [activeProject?.id, isProjectLoading]);


  const getStatusBadge = (status: string) => {
    const normalized = (status || "").toLowerCase();
    if (normalized === "processed") {
      return {
        label: status,
        className: "bg-emerald-100 text-emerald-700 border border-emerald-200",
      };
    }
    if (normalized === "processing") {
      return {
        label: status,
        className: "bg-blue-100 text-blue-700 border border-blue-200",
      };
    }
    if (normalized === "error" || normalized === "failed") {
      return {
        label: status,
        className: "bg-red-100 text-red-700 border border-red-200",
      };
    }
    // Fallback: uploaded / unbekannt
    return {
      label: status,
      className: "bg-amber-100 text-amber-800 border border-amber-200",
    };
  };

  return (
    <main className="mx-auto flex min-h-screen max-w-6xl flex-col gap-8 px-8 py-12">
      <header className="flex items-center justify-between gap-6 border-b border-blue-100 pb-6">
        <div>
          <p className="text-sm font-medium uppercase tracking-wide text-slate-500">Frontend</p>
          <h1 className="text-2xl font-bold text-slate-900">Dokumentenliste</h1>
          {activeProject ? (
            <p className="mt-2 text-sm text-slate-600">Projekt: {activeProject.name}</p>
          ) : null}
        </div>

        <div className="flex items-center gap-3">
          <NavLinks documentId="" />
          <Link
            href="/"
            className="inline-flex items-center justify-center rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-700"
          >
            Zur Startseite
          </Link>
        </div>
      </header>

      {errorMessage ? (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">{errorMessage}</div>
      ) : null}

      {isLoading ? (
        <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">Dokumente werden geladen...</div>
      ) : null}

      {!isLoading && documents.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">
          Keine Dokumente vorhanden.
        </div>
      ) : null}

      {!isLoading && documents.length > 0 ? (
        <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-left text-xs md:text-sm text-slate-700">
            <thead className="bg-blue-50/60 text-slate-700">
              <tr>
                <th className="px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">Dateiname</th>
                <th className="hidden md:table-cell px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">Größe</th>
                <th className="hidden md:table-cell px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">Upload-Zeit</th>
                <th className="px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">Status</th>
                <th className="px-5 py-4 text-xs font-semibold uppercase tracking-wide text-slate-600">Aktion</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {documents.map((document) => (
                <Fragment key={document.id}>
                  <tr className="hover:bg-slate-50">
                    <td className="px-5 py-4 font-medium text-slate-900">
                      <Link
                        href={
                          document.filename.toLowerCase().endsWith(".xlsx") ||
                          document.filename.toLowerCase().endsWith(".xlsm")
                            ? `/documents/${document.id}/positions`
                            : `/documents/${document.id}/pages`
                        }
                        className="text-blue-700 underline hover:text-blue-900"
                      >
                        {document.filename}
                      </Link>
                    </td>
                    <td className="hidden md:table-cell px-5 py-4">{document.file_size.toLocaleString("de-DE")} Bytes</td>
                    <td className="hidden md:table-cell px-5 py-4">{new Date(document.uploaded_at).toLocaleString("de-DE")}</td>
                    <td className="px-5 py-4">
                      {(() => {
                        const badge = getStatusBadge(document.status);
                        return (
                          <span
                            className={`inline-flex rounded-full px-2.5 py-1 text-xs font-medium ${badge.className}`}
                          >
                            {badge.label}
                          </span>
                        );
                      })()}
                    </td>
                    <td className="px-5 py-4">
                      <div className="flex items-center gap-2 flex-wrap">
                        {document.status === "processed" ? (
                          <>
                            <Link
                              href={`/documents/${document.id}/positions`}
                              className={BTN_SMALL}
                            >
                              Positionen
                            </Link>
                            <Link
                              href={`/documents/${document.id}/comparisons`}
                              className="inline-flex items-center justify-center rounded-md bg-blue-600 px-3 py-1.5 text-sm font-medium text-white shadow-sm transition hover:bg-blue-700"
                            >
                              Prüfung
                            </Link>
                          </>
                        ) : document.status === "processing" ? (
                          <span className="rounded-md border border-slate-200 bg-slate-50 px-3 py-1.5 text-sm font-medium text-slate-400">
                            Wird verarbeitet...
                          </span>
                        ) : (
                          <button
                            type="button"
                            onClick={() => void handleOcrStart(document.id)}
                            disabled={ocrLoadingById[document.id]}
                            className={BTN_SMALL}
                          >
                            {ocrLoadingById[document.id] ? "Wird verarbeitet..." : "OCR starten"}
                          </button>
                        )}

                        {projects.filter((project) => project.id !== activeProject?.id).length > 0 ? (
                          moveDocumentId === document.id ? (
                            <div className="flex items-center gap-2">
                              <select
                                value={moveTargetProjectId}
                                onChange={(event) => setMoveTargetProjectId(event.target.value)}
                                className="rounded border border-slate-300 bg-white px-2 py-1 text-sm text-slate-700 shadow-sm outline-none focus:border-blue-500"
                              >
                                <option value="">Projekt wählen</option>
                                {projects
                                  .filter((project) => project.id !== activeProject?.id)
                                  .map((project) => (
                                    <option key={project.id} value={project.id}>
                                      {project.name}
                                    </option>
                                  ))}
                              </select>
                              <button
                                type="button"
                                onClick={() => void handleMoveDocument(document.id, moveTargetProjectId)}
                                className={BTN_SMALL}
                                disabled={!moveTargetProjectId}
                              >
                                OK
                              </button>
                              <button
                                type="button"
                                onClick={() => {
                                  setMoveDocumentId(null);
                                  setMoveTargetProjectId("");
                                }}
                                className="rounded border border-slate-300 bg-white px-2 py-1 text-xs font-medium text-slate-700"
                              >
                                Abbruch
                              </button>
                            </div>
                          ) : (
                            <button
                              type="button"
                              onClick={() => {
                                const targetProject = projects.find((project) => project.id !== activeProject?.id);
                                setMoveDocumentId(document.id);
                                setMoveTargetProjectId(targetProject?.id ?? "");
                              }}
                              className={BTN_SMALL}
                            >
                              Verschieben
                            </button>
                          )
                        ) : null}

                        <button
                          type="button"
                          onClick={() => void handleDelete(document.id, document.filename)}
                          disabled={deleteLoadingById[document.id]}
                          className={BTN_DANGER}
                        >
                          {deleteLoadingById[document.id] ? "Wird gelöscht..." : "Löschen"}
                        </button>
                      </div>
                    </td>
                  </tr>

                  {ocrErrorById[document.id] ? (
                    <tr>
                      <td colSpan={5} className="px-4 py-2">
                        <div className="rounded-md border border-red-200 bg-red-50 p-2 text-sm text-red-700">
                          {ocrErrorById[document.id]}
                        </div>
                      </td>
                    </tr>
                  ) : null}

                  {deleteErrorById[document.id] ? (
                    <tr>
                      <td colSpan={5} className="px-4 py-2">
                        <div className="rounded-md border border-red-200 bg-red-50 p-2 text-sm text-red-700">
                          {deleteErrorById[document.id]}
                        </div>
                      </td>
                    </tr>
                  ) : null}
                </Fragment>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </main>
  );
}
