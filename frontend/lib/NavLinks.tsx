"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { NAV_LINK, NAV_LINK_ACTIVE } from "@/lib/ui";

type NavLinksProps = {
  documentId: string;
};

const LINKS = [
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

  return (
    <nav className="flex flex-wrap items-center gap-2 border-b border-slate-200 pb-4">
      <Link
        href="/documents"
        className={`${NAV_LINK} !text-slate-500`}
        title="Zurück zur Dokumentenliste"
      >
        ← Dokumente
      </Link>
      <span className="mx-1 h-6 w-px bg-slate-200" aria-hidden="true" />
      {LINKS.map((link) => {
        const isSettingsLink = link.href === "/settings";
        const href = isSettingsLink ? link.href : `/documents/${documentId}/${link.href}`;
        const isActive = pathname === href;
        return (
          <Link
            key={link.href}
            href={href}
            className={isActive ? NAV_LINK_ACTIVE : NAV_LINK}
          >
            <span aria-hidden="true">{link.icon}</span>
            <span>{link.label}</span>
          </Link>
        );
      })}
    </nav>
  );
}
