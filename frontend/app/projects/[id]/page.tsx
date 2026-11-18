"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { NavLinks } from "@/lib/NavLinks";
import { BTN_OUTLINE_BLUE, INPUT, PAGE_CONTAINER, PAGE_HEADER, TABLE_CONTAINER, TH, TD, TD_STRONG, EMPTY_STATE, ERROR_BOX } from "@/lib/ui";

type Project = {
  id: string;
  name: string;
  description: string | null;
  created_at: string;
};

type DocumentItem = {
  id: string;
  filename: string;
  status: string;
  content_type: string;
  created_at: string;
};

type AgentTask = {
  id: string;
  document_id: string;
  task_type: string;
  status: string;
  created_at: string;
};

export default function ProjectDetailPage() {
  const params = useParams();
  const projectId = Array.isArray(params?.id) ? params.id[0] : (params?.id ?? "");

  const [project, setProject] = useState<Project | null>(null);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [tasks, setTasks] = useState<AgentTask[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState("");

  const loadAll = async () => {
    if (!projectId) {
      setErrorMessage("Projekt nicht gefunden.");
      setIsLoading(false);
      return;
    }

    try {
      setIsLoading(true);
      setErrorMessage("");

      const [projectsResponse, documentsResponse, tasksResponse] = await Promise.all([
        fetch("http://127.0.0.1:8000/api/v1/projects"),
        fetch(`http://127.0.0.1:8000/api/v1/documents?project_id=${projectId}`),
        fetch(`http://127.0.0.1:8000/api/v1/agent/tasks?project_id=${projectId}`),
      ]);

      if (!projectsResponse.ok) {
        throw new Error("Projekte konnten nicht geladen werden.");
      }

      const allProjects = (await projectsResponse.json()) as Project[];
      const foundProject = allProjects.find((item) => item.id === projectId) ?? null;

      if (!foundProject) {
        setProject(null);
        setDocuments([]);
        setTasks([]);
        setErrorMessage("Projekt nicht gefunden.");
        setIsLoading(false);
        return;
      }

      setProject(foundProject);

      if (documentsResponse.ok) {
        const documentsData = (await documentsResponse.json()) as DocumentItem[];
        setDocuments(documentsData);
      } else {
        setDocuments([]);
      }

      if (tasksResponse.ok) {
        const tasksData = (await tasksResponse.json()) as AgentTask[];
        setTasks(tasksData);
      } else {
        setTasks([]);
      }
    } catch (error) {
      const message = error instanceof Error ? error.message : "Beim Laden des Projekts ist ein Fehler aufgetreten.";
      setErrorMessage(message);
      setProject(null);
      setDocuments([]);
      setTasks([]);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    void loadAll();
  }, [projectId]);

  const formatDate = (value: string) => {
    if (!value) return "-";
    return new Date(value).toLocaleString("de-DE");
  };

  const shortDocId = (value: string) => (value.length > 12 ? `${value.slice(0, 12)}...` : value);

  return (
    <main className={PAGE_CONTAINER}>
      <header className={PAGE_HEADER}>
        <div className="flex items-center gap-4">
          <Link href="/projects" className="text-sm font-medium text-blue-700 underline decoration-blue-300 underline-offset-2 hover:text-blue-900">
            ← Zurück zu Projekten
          </Link>
        </div>

        <div className="flex items-center gap-3">
          <NavLinks documentId="" />
          <Link href="/" className="inline-flex items-center justify-center rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-700">
            Zur Startseite
          </Link>
        </div>
      </header>

      {errorMessage ? <div className={ERROR_BOX}>{errorMessage}</div> : null}

      {isLoading ? (
        <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">Lade Projekt...</div>
      ) : null}

      {!isLoading && project ? (
        <>
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="text-sm font-medium uppercase tracking-wide text-slate-500">Projekt</p>
                <h1 className="mt-1 text-3xl font-bold text-slate-900">{project.name}</h1>
                <p className="mt-2 text-sm text-slate-600">{project.description || "Keine Beschreibung."}</p>
              </div>
            </div>
          </section>

          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="mb-4 text-xl font-semibold text-slate-900">Dokumente ({documents.length})</h2>

            {documents.length === 0 ? (
              <div className={EMPTY_STATE}>Keine Dokumente in diesem Projekt.</div>
            ) : (
              <div className={TABLE_CONTAINER}>
                <table className="min-w-full divide-y divide-slate-200 text-left text-sm text-slate-700">
                  <thead className="bg-blue-50/60 text-slate-700">
                    <tr>
                      <th className={TH}>Dateiname</th>
                      <th className={TH}>Typ</th>
                      <th className={TH}>Status</th>
                      <th className={TH}>Erstellt am</th>
                      <th className={TH}>Aktion</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200">
                    {documents.map((document) => (
                      <tr key={document.id} className="hover:bg-slate-50">
                        <td className={TD_STRONG}>{document.filename}</td>
                        <td className={TD}>{document.content_type || "-"}</td>
                        <td className={TD}>{document.status}</td>
                        <td className={TD}>{formatDate(document.created_at)}</td>
                        <td className={TD}>
                          <Link href={`/documents/${document.id}/pages`} className={BTN_OUTLINE_BLUE}>
                            Öffnen
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="mb-4 text-xl font-semibold text-slate-900">Agent-Tasks ({tasks.length})</h2>

            {tasks.length === 0 ? (
              <div className={EMPTY_STATE}>Keine Tasks in diesem Projekt.</div>
            ) : (
              <div className={TABLE_CONTAINER}>
                <table className="min-w-full divide-y divide-slate-200 text-left text-sm text-slate-700">
                  <thead className="bg-blue-50/60 text-slate-700">
                    <tr>
                      <th className={TH}>Task-Typ</th>
                      <th className={TH}>Dokument-ID</th>
                      <th className={TH}>Status</th>
                      <th className={TH}>Erstellt am</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200">
                    {tasks.map((task) => (
                      <tr key={task.id} className="hover:bg-slate-50">
                        <td className={TD_STRONG}>{task.task_type}</td>
                        <td className={TD}>{shortDocId(task.document_id)}</td>
                        <td className={TD}>{task.status}</td>
                        <td className={TD}>{formatDate(task.created_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      ) : null}
    </main>
  );
}
