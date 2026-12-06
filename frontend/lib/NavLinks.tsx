"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { useProject } from "@/lib/ProjectContext";
import { NAV_LINK, NAV_LINK_ACTIVE } from "@/lib/ui";

type NavLinksProps = {
  documentId: string;
};

const LINKS = [
  { href: "/projects", label: "Projekte", icon: "📁" },
  { href: "/agent", label: "Agent", icon: "👷" },
  { href: "pages", label: "Seiten", icon: "📄" },
  { href: "positions", label: "LV-Positionen", icon: "📋" },
  { href: "rechnung-positions", label: "Rechnung", icon: "🧾" },
  { href: "aufmass-positions", label: "Aufmaß", icon: "📐" },
  { href: "nachtrag-positions", label: "Nachtrag", icon: "➕" },
  { href: "comparisons", label: "Prüfung", icon: "⚖️" },
  { href: "rules", label: "Regeln", icon: "📜" },
  { href: "/settings", label: "⚙️ Einstellungen", icon: "⚙️" },
];

export function NavLinks({ documentId }: NavLinksProps) {
  const pathname = usePathname();
  const { activeProject, projects, setActiveProject } = useProject();
  const [isOpen, setIsOpen] = useState(false);

  return (
    <nav className="relative border-b border-slate-200 pb-4">
      <button
        type="button"
        className="md:hidden rounded border border-slate-300 bg-white px-3 py-2 text-lg text-slate-700 shadow-sm"
        aria-label="Navigation öffnen"
        aria-expanded={isOpen}
        onClick={() => setIsOpen((open) => !open)}
      >
        ☰
      </button>

      {isOpen ? (
        <div className="md:hidden absolute left-0 top-full z-20 mt-1 flex w-full flex-col gap-1 rounded border border-slate-200 bg-white p-2 shadow-lg">
          {projects.length > 0 ? (
            <select
              value={activeProject?.id ?? ""}
              onChange={(event) => {
                const selectedProject = projects.find((project) => project.id === event.target.value);
                if (selectedProject) {
                  setActiveProject(selectedProject);
                }
              }}
              className="rounded border border-slate-300 bg-white px-2 py-2 text-sm text-slate-700 shadow-sm outline-none focus:border-blue-500"
            >
              {projects.map((project) => (
                <option key={project.id} value={project.id}>
                  {project.name}
                </option>
              ))}
            </select>
          ) : null}
          <Link
            href="/documents"
            className={`${NAV_LINK} !text-slate-500`}
            title="Zurück zur Dokumentenliste"
            onClick={() => setIsOpen(false)}
          >
            ← Dokumente
          </Link>
          {LINKS.map((link) => {
            const isGlobalLink = ["/settings", "/agent", "/projects"].includes(link.href);

            if (!isGlobalLink && !documentId) {
              return null;
            }

            const href = isGlobalLink ? link.href : `/documents/${documentId}/${link.href}`;
            const isActive = pathname === href;
            const isAgentLink = link.href === "/agent";

            let className = isActive ? NAV_LINK_ACTIVE : NAV_LINK;
            if (isAgentLink) {
              className = isActive
                ? "!inline-flex !items-center !justify-center !gap-2 !rounded-lg !border !border-violet-900 !bg-violet-900 !px-3 !py-1.5 !text-xs !font-bold !text-white !shadow-lg !transition"
                : "!inline-flex !items-center !justify-center !gap-2 !rounded-lg !border !border-violet-600 !bg-violet-600 !px-3 !py-1.5 !text-xs !font-bold !text-white !shadow-lg !transition hover:!bg-violet-700 hover:!border-violet-700";
            }

            return (
              <Link
                key={link.href}
                href={href}
                className={className}
                onClick={() => setIsOpen(false)}
              >
                <span aria-hidden="true">{link.icon}</span>
                <span>{link.label}</span>
              </Link>
            );
          })}
        </div>
      ) : null}

      <div className="hidden md:flex flex-wrap items-center gap-2">
        {projects.length > 0 ? (
          <select
            value={activeProject?.id ?? ""}
            onChange={(event) => {
              const selectedProject = projects.find((project) => project.id === event.target.value);
              if (selectedProject) {
                setActiveProject(selectedProject);
              }
            }}
            className="rounded border border-slate-300 bg-white px-2 py-1 text-sm text-slate-700 shadow-sm outline-none focus:border-blue-500"
          >
            {projects.map((project) => (
              <option key={project.id} value={project.id}>
                {project.name}
              </option>
            ))}
          </select>
        ) : null}
        <Link
          href="/documents"
          className={`${NAV_LINK} !text-slate-500`}
          title="Zurück zur Dokumentenliste"
        >
          ← Dokumente
        </Link>
        <span className="mx-1 h-6 w-px bg-slate-200" aria-hidden="true" />
        {LINKS.map((link) => {
          const isGlobalLink = ["/settings", "/agent", "/projects"].includes(link.href);

          if (!isGlobalLink && !documentId) {
            return null;
          }

          const href = isGlobalLink ? link.href : `/documents/${documentId}/${link.href}`;
          const isActive = pathname === href;
          const isAgentLink = link.href === "/agent";

          let className = isActive ? NAV_LINK_ACTIVE : NAV_LINK;
          if (isAgentLink) {
            className = isActive
              ? "!inline-flex !items-center !justify-center !gap-2 !rounded-lg !border !border-violet-900 !bg-violet-900 !px-3 !py-1.5 !text-xs !font-bold !text-white !shadow-lg !transition"
              : "!inline-flex !items-center !justify-center !gap-2 !rounded-lg !border !border-violet-600 !bg-violet-600 !px-3 !py-1.5 !text-xs !font-bold !text-white !shadow-lg !transition hover:!bg-violet-700 hover:!border-violet-700";
          }

          return (
            <Link
              key={link.href}
              href={href}
              className={className}
            >
              <span aria-hidden="true">{link.icon}</span>
              <span>{link.label}</span>
            </Link>
          );
        })}
      </div>
    </nav>
  );
}
