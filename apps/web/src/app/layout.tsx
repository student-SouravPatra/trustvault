import type { Metadata, Viewport } from "next";
import "./globals.css";
import { AppProvider } from "@/lib/app-context";
import { AppShell } from "@/components/shell";

export const metadata: Metadata = {
  title: "TrustVault — Tamper-Proof Family Records & Agreements",
  description:
    "Low-cost, offline-first, voice-friendly PWA to save, prove, and verify identity, land papers, certificates, and agreements safely.",
  manifest: "/manifest.webmanifest",
};

export const viewport: Viewport = {
  themeColor: "#0F5132",
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" data-theme="light" data-contrast="normal" suppressHydrationWarning>
      <body>
        <AppProvider>
          <a href="#main-content" className="skip-link">
            Skip to main content
          </a>
          <AppShell>{children}</AppShell>
        </AppProvider>
      </body>
    </html>
  );
}
