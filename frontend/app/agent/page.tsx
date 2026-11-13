"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { NavLinks } from "@/lib/NavLinks";

type AgentTask = {
  id: string;
  document_id: string | null;
  task_type: string;
  status: string;
  created_at: string;
};

const API_BASE = "http://127.0.0.1:8000";

export default function AgentPage() {
  const [status, setStatus] = useState({ pending: 0, running: 0, done: 0, error: 0 });
  const [tasks, setTasks] = useState<AgentTask[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState("");

  const loadStatus = async () => {
    try {
      const response = await fetch(`${API_BASE}/api/v1/agent/status`);
      if (!response.ok) {
        throw new Error("Status konnte nicht geladen werden.");
      }
      const data = await response.json();
      setStatus({
        pending: Number(data.pending ?? 0),
        running: Number(data.running ?? 0),
        done: Number(data.done ?? 0),
        error: Number(data.error ?? 0),
      });
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Unbekannter Fehler");
    }
  };

  const loadTasks = async () => {
    try {
      const response = await fetch(`${API_BASE}/api/v1/agent/tasks`);
      if (!response.ok) {
        throw new Error("Aufgaben konnten nicht geladen werden.");
      }
      const data = await response.json();
      setTasks(Array.isArray(data) ? data : []);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Unbekannter Fehler");
    }
  };

  const runAgent = async () => {
    setErrorMessage("");
    try {
      const response = await fetch(`${API_BASE}/api/v1/agent/run`, {
        method: "POST",
      });

      if (!response.ok) {
        throw new Error("Agent konnte nicht gestartet werden.");
      }

      await response.json();
      await loadStatus();
      await loadTasks();
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Unbekannter Fehler");
    }
  };

  useEffect(() => {
    const refresh = async () => {
      setIsLoading(true);
      await loadStatus();
      await loadTasks();
      setIsLoading(false);
    };

    void refresh();

    const intervalId = setInterval(() => {
      void refresh();
    }, 5000);

    return () => clearInterval(intervalId);
  }, []);

  const statusCards = [
    { key: "pending", label: "Wartend", color: "bg-amber-100 text-amber-700" },
    { key: "running", label: "Läuft", color: "bg-blue-100 text-blue-700" },
    { key: "done", label: "Erledigt", color: "bg-emerald-100 text-emerald-700" },
    { key: "error", label: "Fehler", color: "bg-red-100 text-red-700" },
  ] as const;

  const getStatusClass = (taskStatus: string) => {
    switch (taskStatus) {
      case "pending":
        return "bg-amber-100 text-amber-700";
      case "running":
        return "bg-blue-100 text-blue-700";
      case "done":
        return "bg-emerald-100 text-emerald-700";
      case "error":
        return "bg-red-100 text-red-700";
      default:
        return "bg-slate-100 text-slate-700";
    }
  };

  return (
    <main className="mx-auto flex min-h-screen max-w-7xl flex-col gap-8 px-8 py-12">
      <header className="flex items-center justify-between gap-6 border-b border-blue-100 pb-6">
        <div>
          <p className="text-sm font-medium uppercase tracking-wide text-slate-500">KI-Agent</p>
          <h1 className="text-2xl font-bold text-slate-900">🤖 Agent-Dashboard</h1>
          <p className="mt-1 text-sm text-slate-500">
            Hier siehst du, was dein digitaler Mitarbeiter gerade macht.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <NavLinks documentId="" />
          <Link
            href="/documents"
            className="inline-flex items-center justify-center rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-700"
          >
            ← Zur Dokumentenliste
          </Link>
          <Link
            href="/agent/hilfe"
            className="inline-flex items-center justify-center rounded-md border border-blue-300 bg-blue-50 px-4 py-2 text-sm font-medium text-blue-700 transition hover:bg-blue-100"
          >
            📖 Hilfe
          </Link>
        </div>
      </header>

      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        {statusCards.map((card) => (
          <div key={card.key} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ${card.color}`}>
              {card.label}
            </div>
            <div className="mt-4 text-3xl font-bold text-slate-900">{status[card.key]}</div>
          </div>
        ))}
      </div>

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex items-center justify-between gap-4">
          <div>
            <h2 className="text-lg font-semibold">Agent manuell starten</h2>
            <p className="text-sm text-slate-600">
              Falls der Agent nicht automatisch läuft, kannst du ihn hier manuell triggern.
            </p>
          </div>
          <button
            onClick={() => void runAgent()}
            className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
            disabled={isLoading}
          >
            ▶ Agent starten
          </button>
        </div>
        {errorMessage ? (
          <p className="mt-4 text-sm text-red-600">{errorMessage}</p>
        ) : null}
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="mb-4 text-lg font-semibold">Letzte Aufgaben</h2>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead>
              <tr className="text-slate-600">
                <th className="pb-3 pr-4 font-medium">Task-ID</th>
                <th className="pb-3 pr-4 font-medium">Typ</th>
                <th className="pb-3 pr-4 font-medium">Dokument</th>
                <th className="pb-3 pr-4 font-medium">Status</th>
                <th className="pb-3 font-medium">Zeit</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {tasks.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-4 text-slate-500">
                    {isLoading ? "Lädt Aufgaben..." : "Keine Aufgaben vorhanden."}
                  </td>
                </tr>
              ) : (
                tasks.map((task) => (
                  <tr key={task.id}>
                    <td className="py-3 pr-4 font-mono text-slate-700">{task.id.slice(0, 8)}</td>
                    <td className="py-3 pr-4 text-slate-700">{task.task_type}</td>
                    <td className="py-3 pr-4 text-slate-700">{task.document_id?.slice(0, 8) ?? "–"}</td>
                    <td className="py-3 pr-4">
                      <span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ${getStatusClass(task.status)}`}>
                        {task.status}
                      </span>
                    </td>
                    <td className="py-3 text-slate-700">
                      {new Date(task.created_at).toLocaleString("de-DE")}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  );
}
