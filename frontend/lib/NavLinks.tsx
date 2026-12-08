"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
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

  return (
    <nav className="border-b border-slate-200 pb-4">
      <div className="flex flex-wrap items-center gap-2">
        {projects.length > 0 ? (
          <select
            value={activeProject?.id ?? ""}
            onChange={(event) => {
              const selectedProject = projects.find((project) => project.id === event.target.value);
              if (selectedProject) {
                setActiveProject(selectedProject);
              }
            }}
            className="rounded border border-slate-300 bg-white px-2 py-1 text-sm text-slate-700 shadow-sm"
          >
            {projects.map((project) => (
              <option key={project.id} value={project.id}>
                {project.name}
              </option>
            ))}
          </select>
        ) : null}
        {LINKS.map((link) => {
          const isActive = pathname === link.href || pathname === `/${link.href}`;
          return (
            <Link
              key={link.href}
              href={link.href}
              className={isActive ? NAV_LINK_ACTIVE : NAV_LINK}
            >
              {link.icon} {link.label}
            </Link>
          );
        })}
      </div>
    </nav>
  );
}
