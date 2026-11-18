import type { Metadata } from "next";

import { ChatWidget } from "@/components/ChatWidget";
import { ProjectProvider } from "@/lib/ProjectContext";

import "./globals.css";

export const metadata: Metadata = {
  title: "Bauprüf-Tool",
  description: "Prüfwerkzeug für Rechnungen, Aufmaße und Nachträge.",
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
