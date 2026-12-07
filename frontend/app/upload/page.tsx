"use client";

import Link from "next/link";
import { ChangeEvent, FormEvent, useState } from "react";
import { useProject } from "@/lib/ProjectContext";
import { apiUrl } from "@/lib/api";

type UploadStatus = "idle" | "uploading" | "uploaded" | "error";
type UploadMode = "pdf" | "excel";

type UploadedDocument = {
  id: string;
  filename: string;
  file_size: number;
  uploaded_at: string;
  status: string;
};

export default function UploadPage() {
  const { activeProject } = useProject();
  const [mode, setMode] = useState<UploadMode>("pdf");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [status, setStatus] = useState<UploadStatus>("idle");
  const [errorMessage, setErrorMessage] = useState<string>("");
  const [uploadedDocument, setUploadedDocument] = useState<UploadedDocument | null>(null);

  const handleFileChange = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0] ?? null;
    setSelectedFile(file);
    setStatus("idle");
    setErrorMessage("");
    setUploadedDocument(null);
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    if (!selectedFile) {
      setStatus("error");
      setErrorMessage(mode === "pdf" ? "Bitte eine PDF-Datei auswählen." : "Bitte eine Excel-Datei auswählen.");
      return;
    }

    const formData = new FormData();
    formData.append("file", selectedFile);
    formData.append("project_id", activeProject?.id || "default");

    const endpoint =
      mode === "pdf"
        ? apiUrl("/documents/upload")
        : apiUrl("/documents/upload-excel");

    setStatus("uploading");
    setErrorMessage("");

    try {
      const response = await fetch(endpoint, {
        method: "POST",
        body: formData,
      });

      const contentType = response.headers.get("content-type") ?? "";
      let responseData: Partial<UploadedDocument> & { detail?: string };

      if (contentType.includes("application/json")) {
        responseData = (await response.json()) as Partial<UploadedDocument> & { detail?: string };
      } else {
        const errorText = await response.text();
        throw new Error(errorText || `Upload fehlgeschlagen (HTTP ${response.status}).`);
      }

      if (!response.ok) {
        setStatus("error");
        let msg = "Upload fehlgeschlagen.";
        if (typeof responseData.detail === "string") {
          msg = responseData.detail;
        } else if (Array.isArray(responseData.detail)) {
          msg = JSON.stringify(responseData.detail);
        }
        setErrorMessage(msg);
        return;
      }

      setUploadedDocument({
        id: responseData.id ?? "",
        filename: responseData.filename ?? selectedFile.name,
        file_size: responseData.file_size ?? selectedFile.size,
        uploaded_at: responseData.uploaded_at ?? new Date().toISOString(),
        status: responseData.status ?? "uploaded",
      });
      window.dispatchEvent(new CustomEvent("documents:refresh"));
      setStatus("uploaded");
      setErrorMessage("");
    } catch (error) {
      const message = error instanceof Error ? error.message : "Beim Upload ist ein Fehler aufgetreten.";
      setStatus("error");
      setErrorMessage(message);
    }
  };

  return (
    <main className="mx-auto flex min-h-screen max-w-2xl flex-col gap-6 p-8">
      <header className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-bold text-slate-900">Dokument hochladen</h1>

        <Link
          href="/"
          className="inline-flex items-center justify-center rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-700"
        >
          Zur Startseite
        </Link>
      </header>

      <section className="flex flex-col gap-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">Format wählen</h2>
          <p className="text-sm text-slate-600">
            PDF (OCR nötig) oder Excel (Positionen sind direkt strukturiert)
          </p>
        </div>

        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => {
              setMode("pdf");
              setSelectedFile(null);
              setStatus("idle");
              setErrorMessage("");
              setUploadedDocument(null);
            }}
            className={`rounded-md px-4 py-2 text-sm font-medium transition ${
              mode === "pdf"
                ? "bg-slate-900 text-white"
                : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
            }`}
          >
            PDF
          </button>
          <button
            type="button"
            onClick={() => {
              setMode("excel");
              setSelectedFile(null);
              setStatus("idle");
              setErrorMessage("");
              setUploadedDocument(null);
            }}
            className={`rounded-md px-4 py-2 text-sm font-medium transition ${
              mode === "excel"
                ? "bg-emerald-600 text-white"
                : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
            }`}
          >
            Excel (.xlsx)
          </button>
        </div>

        {mode === "excel" ? (
          <div className="rounded-md border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">
            <p className="font-medium">Excel-Format:</p>
            <p className="mt-1">
              Spalten (in der ersten Zeile): <code className="rounded bg-white px-1">OZ</code>,{" "}
              <code className="rounded bg-white px-1">Beschreibung</code>,{" "}
              <code className="rounded bg-white px-1">Menge</code>,{" "}
              <code className="rounded bg-white px-1">Einheit</code>,{" "}
              <code className="rounded bg-white px-1">EP</code>,{" "}
              <code className="rounded bg-white px-1">GP</code>
            </p>
            <p className="mt-1 text-xs">Die Positionen werden direkt angelegt – kein OCR nötig.</p>
          </div>
        ) : null}
      </section>

      <form onSubmit={handleSubmit} className="flex flex-col gap-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <input
          type="file"
          accept={mode === "pdf" ? "application/pdf" : ".xlsx,.xlsm,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}
          onChange={handleFileChange}
          className="block w-full text-sm text-slate-600 file:mr-4 file:rounded-md file:border-0 file:bg-slate-100 file:px-4 file:py-2 file:text-sm file:font-medium file:text-slate-700"
        />

        <button
          type="submit"
          disabled={status === "uploading" || !selectedFile}
          className="rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white disabled:cursor-not-allowed disabled:bg-slate-300"
        >
          {status === "uploading" ? "Wird hochgeladen..." : "Hochladen"}
        </button>

        <div className="text-sm text-slate-600">
          Status: <span className="font-medium text-slate-800">{status}</span>
        </div>

        {errorMessage ? (
          <div className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {errorMessage}
          </div>
        ) : null}
      </form>

      {uploadedDocument ? (
        <section className="rounded-xl border border-slate-200 bg-slate-50 p-5">
          <h2 className="mb-3 text-lg font-semibold text-slate-900">Erfolgreich hochgeladen</h2>
          <dl className="space-y-2 text-sm text-slate-700">
            <div className="flex gap-2">
              <dt className="font-medium">ID:</dt>
              <dd>{uploadedDocument.id}</dd>
            </div>
            <div className="flex gap-2">
              <dt className="font-medium">Dateiname:</dt>
              <dd>{uploadedDocument.filename}</dd>
            </div>
            <div className="flex gap-2">
              <dt className="font-medium">Dateigröße:</dt>
              <dd>{uploadedDocument.file_size} Bytes</dd>
            </div>
            <div className="flex gap-2">
              <dt className="font-medium">Upload-Zeit:</dt>
              <dd>{uploadedDocument.uploaded_at}</dd>
            </div>
            <div className="flex gap-2">
              <dt className="font-medium">Status:</dt>
              <dd>{uploadedDocument.status}</dd>
            </div>
          </dl>
          {mode === "excel" ? (
            <p className="mt-3 text-sm text-emerald-700">
              ✓ Die Positionen wurden direkt angelegt. Du kannst sie in der{" "}
              <Link href="/documents" className="font-medium underline">
                Dokumentenliste
              </Link>{" "}
              ansehen.
            </p>
          ) : null}
        </section>
      ) : null}
    </main>
  );
}
