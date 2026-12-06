import type { Metadata, Viewport } from "next";

import { ChatWidget } from "@/components/ChatWidget";
import { ProjectProvider } from "@/lib/ProjectContext";

import "./globals.css";

export const metadata: Metadata = {
  title: "VOB-Check",
  description: "Prüfwerkzeug für Rechnungen, Aufmaße und Nachträge.",
  manifest: "/manifest.webmanifest",
  applicationName: "VOB-Check",
  appleWebApp: {
    capable: true,
    statusBarStyle: "default",
    title: "VOB-Check",
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#0f172a",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="de">
      <body className="p-4 md:p-8 [&_button]:min-h-11 [&_button]:min-w-11 [&_h1]:text-xl md:[&_h1]:text-3xl [&_h2]:text-lg md:[&_h2]:text-2xl">
        <ProjectProvider>
          {children}
        </ProjectProvider>
        <ChatWidget />
      </body>
    </html>
  );
}
