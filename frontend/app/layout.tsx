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
  themeColor: "#0f172a",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="de">
      <body>
        <ProjectProvider>
          {children}
        </ProjectProvider>
        <ChatWidget />
      </body>
    </html>
  );
}
