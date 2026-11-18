"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { NavLinks } from "@/lib/NavLinks";
import { BTN_PRIMARY, BTN_DANGER, BTN_SMALL_DANGER, INPUT, PAGE_CONTAINER, PAGE_HEADER, TABLE_CONTAINER, TH, TD, TD_STRONG, EMPTY_STATE, ERROR_BOX } from "@/lib/ui";

type Project = {
  id: string;
  name: string;
  description: string | null;
  created_at: string;
};

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState("");
  const [newName, setNewName] = useState("");
  const [newDescription, setNewDescription] = useState("");
  const [isCreating, setIsCreating] = useState(false);

  const loadProjects = async () => {
    try {
      setIsLoading(true);
      setErrorMessage("");

      const response = await fetch("http://127.0.0.1:8000/api/v1/projects", {
        method: "GET",
      });

      if (!response.ok) {
        throw new Error("Projekte konnten nicht geladen werden.");
      }

      const data = (await response.json()) as Project[];
      setProjects(data);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Beim Laden der Projekte ist ein Fehler aufgetreten.";
      setErrorMessage(message);
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreate = async () => {
    if (!newName.trim()) {
      setErrorMessage("Bitte geben Sie einen Projektnamen ein.");
      return;
    }

    setIsCreating(true);
    setErrorMessage("");

    try {
      const response = await fetch("http://127.0.0.1:8000/api/v1/projects", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          name: newName,
          description: newDescription || null,
        }),
      });

      if (!response.ok) {
        const errorText = await response.text().catch(() => "");
        throw new Error(errorText || "Projekt konnte nicht erstellt werden.");
      }

      setNewName("");
      setNewDescription("");
      await loadProjects();
    } catch (error) {
      const message = error instanceof Error ? error.message : "Projekt konnte nicht erstellt werden.";
      setErrorMessage(message);
    } finally {
      setIsCreating(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (id === "default") {
      return;
    }

    const confirmed = window.confirm("Projekt wirklich löschen?");
    if (!confirmed) {
      return;
    }

    try {
      setErrorMessage("");
      const response = await fetch(`http://127.0.0.1:8000/api/v1/projects/${id}`, {
        method: "DELETE",
      });

      if (!response.ok && response.status !== 204) {
        const errorText = await response.text().catch(() => "");
        throw new Error(errorText || "Projekt konnte nicht gelöscht werden.");
      }

      await loadProjects();
    } catch (error) {
      const message = error instanceof Error ? error.message : "Projekt konnte nicht gelöscht werden.";
      setErrorMessage(message);
    }
  };

  useEffect(() => {
    void loadProjects();
  }, []);

  return (
    <main className={PAGE_CONTAINER}>
      <header className={PAGE_HEADER}>
        <div>
          <p className="text-sm font-medium uppercase tracking-wide text-slate-500">Frontend</p>
          <h1 className="text-2xl font-bold text-slate-900">Projekte</h1>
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

      {errorMessage ? <div className={ERROR_BOX}>{errorMessage}</div> : null}

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="mb-5 text-xl font-semibold text-slate-900">Neues Projekt</h2>

        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="mb-2 block text-sm font-medium text-slate-700">Name</label>
            <input
              type="text"
              value={newName}
              onChange={(event) => setNewName(event.target.value)}
              placeholder="Projektname"
              className={INPUT}
            />
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-slate-700">Beschreibung</label>
            <input
              type="text"
              value={newDescription}
              onChange={(event) => setNewDescription(event.target.value)}
              placeholder="Optionale Beschreibung"
              className={INPUT}
            />
          </div>
        </div>

        <div className="mt-5 flex justify-end">
          <button
            type="button"
            onClick={() => void handleCreate()}
            disabled={!newName.trim() || isCreating}
            className={BTN_PRIMARY + " disabled:cursor-not-allowed"}
          >
            {isCreating ? "Wird erstellt..." : "Projekt erstellen"}
          </button>
        </div>
      </section>

      {isLoading ? (
        <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">
          Projekte werden geladen...
        </div>
      ) : null}

      {!isLoading && projects.length === 0 ? (
        <div className={EMPTY_STATE}>Keine Projekte vorhanden.</div>
      ) : null}

      {!isLoading && projects.length > 0 ? (
        <div className={TABLE_CONTAINER}>
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm text-slate-700">
            <thead className="bg-blue-50/60 text-slate-700">
              <tr>
                <th className={TH}>Name</th>
                <th className={TH}>Beschreibung</th>
                <th className={TH}>Erstellt am</th>
                <th className={TH}>Aktionen</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {projects.map((project) => (
                <tr key={project.id} className="hover:bg-slate-50">
                  <td className={TD_STRONG}>{project.name}</td>
                  <td className={TD}>{project.description || "-"}</td>
                  <td className={TD}>{new Date(project.created_at).toLocaleString("de-DE")}</td>
                  <td className={TD}>
                    <div className="flex items-center gap-2">
                      <Link
                        href={`/projects/${project.id}`}
                        className="rounded bg-blue-600 px-3 py-1 text-sm text-white transition hover:bg-blue-700"
                      >
                        Öffnen
                      </Link>
                      <button
                        type="button"
                        onClick={() => void handleDelete(project.id)}
                        disabled={project.id === "default"}
                        className={BTN_SMALL_DANGER + " disabled:cursor-not-allowed"}
                      >
                        Löschen
                      </button>
                    </div>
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
