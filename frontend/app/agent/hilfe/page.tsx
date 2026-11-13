"use client";

import Link from "next/link";

const steps = [
  {
    icon: "📄",
    title: "OCR",
    description: "Er liest den Text aus deinen PDFs (auch aus Scans).",
  },
  {
    icon: "🔍",
    title: "Klassifikation",
    description: "Er erkennt automatisch, ob es ein LV, eine Rechnung oder ein Aufmaß ist.",
  },
  {
    icon: "📊",
    title: "Extraktion",
    description: "Er holt die Positionen mit Mengen, Preisen und Einheiten heraus.",
  },
  {
    icon: "⚖️",
    title: "Vergleich",
    description: "Er vergleicht die Positionen mit anderen Dokumenten und markiert Abweichungen.",
  },
];

export default function AgentHelpPage() {
  return (
    <main className="mx-auto flex min-h-screen max-w-6xl flex-col gap-6 px-8 py-12">
      <header className="border-b border-blue-100 pb-6">
        <h1 className="text-2xl font-bold text-slate-900">📖 So funktioniert dein KI-Agent</h1>
        <p className="mt-1 text-sm text-slate-500">Was dein digitaler Mitarbeiter für dich tut.</p>
      </header>

      <section className="rounded-2xl border border-blue-200 bg-blue-50 p-6">
        <p className="text-slate-700">
          Der KI-Agent arbeitet wie ein digitaler Mitarbeiter. Sobald du ein Dokument hochlädst, erkennt er
          selbstständig, was zu tun ist, und führt die Prüfung automatisch durch. Du musst nur noch die
          Ergebnisse kontrollieren.
        </p>
      </section>

      <section className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
        {steps.map((step) => (
          <div key={step.title} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center justify-between gap-3">
              <div className="text-2xl">{step.icon}</div>
              <span className="inline-flex rounded-full bg-blue-100 px-2.5 py-1 text-xs font-medium text-blue-700">
                Automatisch
              </span>
            </div>
            <h2 className="mt-4 text-lg font-semibold text-slate-900">Schritt {steps.indexOf(step) + 1}: {step.title}</h2>
            <p className="mt-2 text-sm text-slate-600">{step.description}</p>
          </div>
        ))}
      </section>

      <section className="rounded-2xl border border-emerald-200 bg-emerald-50 p-6">
        <h2 className="text-lg font-semibold text-emerald-900">💡 Tipps für die Nutzung</h2>
        <ul className="mt-3 space-y-2 text-sm text-emerald-800">
          <li>• Lade deine PDFs direkt hoch – der Agent startet automatisch.</li>
          <li>• Du musst nichts klicken – nur warten, bis alle Tasks auf "done" sind.</li>
          <li>• Prüfe den Status im Agent-Dashboard (🤖).</li>
          <li>• Wenn etwas fehlt: Nutze "Agent manuell starten" im Dashboard.</li>
          <li>• Für den Vergleich: Wähle Rechnung + Aufmaß aus den Dropdowns.</li>
        </ul>
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-6">
        <h2 className="text-lg font-semibold">✅ Was der Agent für dich macht</h2>
        <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2">
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
            <p className="font-medium text-slate-800">📄 Dokumente automatisch verarbeiten</p>
            <p className="text-sm text-slate-600">OCR, Klassifikation und Extraktion laufen ohne dein Eingreifen.</p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
            <p className="font-medium text-slate-800">🔍 Fehler finden</p>
            <p className="text-sm text-slate-600">Mengen- und Preisabweichungen werden automatisch erkannt.</p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
            <p className="font-medium text-slate-800">⚖️ Dokumente vergleichen</p>
            <p className="text-sm text-slate-600">LV, Rechnung und Aufmaß werden gegenübergestellt.</p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
            <p className="font-medium text-slate-800">📜 VOB/B prüfen</p>
            <p className="text-sm text-slate-600">Regelverstöße werden mit Paragraphen markiert.</p>
          </div>
        </div>
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-6">
        <h2 className="text-lg font-semibold">❓ Häufige Fragen</h2>
        <div className="mt-3 space-y-3">
          <div>
            <p className="font-medium text-slate-800">Was kostet der Agent?</p>
            <p className="text-sm text-slate-600">Der Agent ist im Preis enthalten. Keine monatlichen Kosten.</p>
          </div>
          <div>
            <p className="font-medium text-slate-800">Was passiert, wenn der Agent einen Fehler macht?</p>
            <p className="text-sm text-slate-600">
              Du siehst es im Dashboard unter "Fehler". Du kannst den Task manuell neu starten.
            </p>
          </div>
          <div>
            <p className="font-medium text-slate-800">Kann ich den Agenten auch manuell starten?</p>
            <p className="text-sm text-slate-600">Ja, im Dashboard unter "Agent manuell starten".</p>
          </div>
          <div>
            <p className="font-medium text-slate-800">Was mache ich mit den Ergebnissen?</p>
            <p className="text-sm text-slate-600">
              Prüfe die Positionen, vergleiche die Dokumente und nutze die Regeln zur VOB/B-Prüfung.
            </p>
          </div>
        </div>
      </section>

      <div className="flex items-center gap-3">
        <Link href="/agent" className="rounded-lg bg-blue-600 px-4 py-2 text-white transition hover:bg-blue-700">
          ← Zurück zum Dashboard
        </Link>
        <Link href="/documents" className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-slate-700 transition hover:bg-slate-50">
          Zur Dokumentenliste
        </Link>
      </div>
    </main>
  );
}
