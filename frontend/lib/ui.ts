/**
 * Zentrale UI-Klassen für das Bauprüf-Tool.
 * Alle Buttons, Cards, Badges und Tabellen-Styles an EINER Stelle.
 * Aendere hier die Farben/Groessen, und alle Seiten passen sich an.
 */

// ---------------------------------------------------------------
// Buttons
// ---------------------------------------------------------------

// Primaer (blau gefuellt) - Hauptaktionen
export const BTN_PRIMARY =
  "inline-flex items-center justify-center gap-2 rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-medium text-white shadow-sm transition hover:bg-blue-700 focus:ring-2 focus:ring-blue-300 disabled:cursor-not-allowed disabled:bg-blue-300";

// Sekundaer (weiss, grauer Rand) - Standard-Aktionen
export const BTN_SECONDARY =
  "inline-flex items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50 hover:border-slate-400 disabled:cursor-not-allowed disabled:opacity-70";

// Blau umrandet - fuer Links zu Aktionen
export const BTN_OUTLINE_BLUE =
  "inline-flex items-center justify-center gap-2 rounded-lg border border-blue-300 bg-white px-5 py-2.5 text-sm font-medium text-blue-700 shadow-sm transition hover:bg-blue-50 hover:border-blue-400 disabled:cursor-not-allowed disabled:opacity-70";

// Gefahr (rot) - fuer Löschen
export const BTN_DANGER =
  "inline-flex items-center justify-center gap-2 rounded-lg border border-red-300 bg-white px-4 py-2 text-sm font-medium text-red-700 transition hover:bg-red-50 hover:border-red-400 disabled:cursor-not-allowed disabled:opacity-70";

// Klein (fuer Tabellen-Aktionen)
export const BTN_SMALL =
  "inline-flex items-center justify-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-70";

// Klein blau (fuer Tabellen-Hauptaktion)
export const BTN_SMALL_PRIMARY =
  "inline-flex items-center justify-center gap-1.5 rounded-md bg-blue-600 px-3 py-1.5 text-xs font-medium text-white shadow-sm transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-blue-300";

// Klein rot (fuer Tabellen-Löschen)
export const BTN_SMALL_DANGER =
  "inline-flex items-center justify-center gap-1.5 rounded-md border border-red-300 bg-white px-3 py-1.5 text-xs font-medium text-red-700 transition hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-70";

// ---------------------------------------------------------------
// Cards
// ---------------------------------------------------------------

// Standard-Card
export const CARD =
  "rounded-2xl border border-slate-200 bg-white p-6 shadow-sm";

// Card luftig (mehr Padding)
export const CARD_AIRY =
  "rounded-2xl border border-slate-200 bg-white p-8 shadow-sm";

// Card mit blauem Rand (Hervorhebung)
export const CARD_HIGHLIGHT =
  "rounded-2xl border border-blue-200 bg-blue-50/50 p-6 shadow-sm";

// Statistik-Card (Bento)
export const CARD_STAT =
  "rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:shadow-md";

// ---------------------------------------------------------------
// Header & Navigation
// ---------------------------------------------------------------

// Seiten-Header mit blauer Akzentlinie
export const PAGE_HEADER =
  "flex items-center justify-between gap-6 border-b border-blue-100 pb-6";

// Container fuer Seiteninhalt (luftig)
export const PAGE_CONTAINER =
  "mx-auto flex min-h-screen max-w-6xl flex-col gap-8 px-8 py-12";

// Container breit (fuer Tabellen)
export const PAGE_CONTAINER_WIDE =
  "mx-auto flex min-h-screen max-w-7xl flex-col gap-8 px-8 py-12";

// Navigations-Button (inaktiv)
export const NAV_LINK =
  "inline-flex items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:border-blue-300 hover:bg-blue-50 hover:text-blue-700";

// Navigations-Button (aktiv)
export const NAV_LINK_ACTIVE =
  "inline-flex items-center justify-center gap-2 rounded-lg border border-blue-500 bg-blue-600 px-3 py-1.5 text-xs font-medium text-white shadow-sm";

// ---------------------------------------------------------------
// Tabellen
// ---------------------------------------------------------------

// Tabellen-Container
export const TABLE_CONTAINER =
  "overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-sm";

// Tabellen-Header (hellblau)
export const THEAD = "bg-blue-50/60";

// Header-Zelle
export const TH =
  "px-5 py-4 text-left text-xs font-semibold uppercase tracking-wide text-slate-600";

// Zeile (hover)
export const TR = "transition hover:bg-blue-50/40";

// Zelle
export const TD = "px-5 py-4 text-sm text-slate-700";

// Zelle fett (fuer OZ / Dateiname)
export const TD_STRONG = "px-5 py-4 text-sm font-medium text-slate-900";

// ---------------------------------------------------------------
// Status-Badges
// ---------------------------------------------------------------

// Grundklasse fuer alle Badges
const BADGE_BASE =
  "inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium";

// Status processed / OK (gruen)
export const BADGE_SUCCESS = `${BADGE_BASE} border border-emerald-200 bg-emerald-50 text-emerald-700`;

// Status processing / Info (blau)
export const BADGE_INFO = `${BADGE_BASE} border border-blue-200 bg-blue-50 text-blue-700`;

// Status uploaded / Warnung (gelb)
export const BADGE_WARNING = `${BADGE_BASE} border border-amber-200 bg-amber-50 text-amber-800`;

// Status error / Fehler (rot)
export const BADGE_DANGER = `${BADGE_BASE} border border-red-200 bg-red-50 text-red-700`;

// Neutral
export const BADGE_NEUTRAL = `${BADGE_BASE} border border-slate-200 bg-slate-50 text-slate-700`;

// ---------------------------------------------------------------
// Fehler / Hinweise
// ---------------------------------------------------------------

// Fehler-Box
export const ERROR_BOX =
  "rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700";

// Warnung-Box
export const WARNING_BOX =
  "rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800";

// Info-Box (blau)
export const INFO_BOX =
  "rounded-xl border border-blue-200 bg-blue-50 p-4 text-sm text-blue-800";

// Erfolg-Box (gruen)
export const SUCCESS_BOX =
  "rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800";

// ---------------------------------------------------------------
// Links
// ---------------------------------------------------------------

// Standard-Link
export const LINK =
  "text-sm font-medium text-blue-700 underline decoration-blue-300 underline-offset-2 transition hover:decoration-blue-700";

// Link zurueck (mit Pfeil)
export const LINK_BACK =
  "text-sm font-medium text-slate-600 transition hover:text-blue-700";

// ---------------------------------------------------------------
// Inputs
// ---------------------------------------------------------------

// Text-Input
export const INPUT =
  "w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-700 shadow-sm transition focus:border-blue-500 focus:ring-2 focus:ring-blue-200 focus:outline-none";

// Editierbares Input (fuer Korrektur-UI)
export const INPUT_EDIT =
  "w-full rounded border border-blue-400 bg-white px-2 py-1 text-sm focus:border-blue-500 focus:ring-2 focus:ring-blue-300 focus:outline-none";

// ---------------------------------------------------------------
// Typografie
// ---------------------------------------------------------------

// Seiten-Titel
export const H1 = "text-3xl font-bold text-slate-900";

// Abschnitts-Titel
export const H2 = "text-xl font-semibold text-slate-900";

// Kleinere Titel
export const H3 = "text-base font-semibold text-slate-900";

// Untertitel / Beschreibung
export const SUBTITLE = "text-sm text-slate-600";

// Label (uppercase)
export const LABEL =
  "text-xs font-semibold uppercase tracking-wide text-blue-600";

// Leerer Zustand
export const EMPTY_STATE =
  "rounded-2xl border border-dashed border-slate-300 bg-slate-50 p-12 text-center text-sm text-slate-500";
