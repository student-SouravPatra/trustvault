"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Building2,
  Contrast,
  FileSignature,
  Globe,
  Home,
  Lock,
  Menu,
  Moon,
  Send,
  Shield,
  ShieldCheck,
  Sun,
  UserCheck,
  Wifi,
  WifiOff,
  X,
  Zap,
  AlertOctagon,
  MapPin,
  Settings,
  KeyRound,
} from "lucide-react";
import { LOCALES, type LocaleCode } from "@/i18n/config";
import { useApp, type AppMode } from "@/lib/app-context";
import { cn } from "@/lib/utils";

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const {
    locale,
    setLocale,
    t,
    mode,
    setMode,
    theme,
    toggleTheme,
    highContrast,
    toggleHighContrast,
    lowDataMode,
    toggleLowDataMode,
    online,
  } = useApp();
  const [menuOpen, setMenuOpen] = useState(false);

  const primaryNav = [
    { href: "/", label: t.navHome, icon: Home },
    { href: "/vault", label: t.navVault, icon: Lock },
    { href: "/verify", label: t.navVerify, icon: ShieldCheck },
    ...(mode !== "beginner"
      ? [
          { href: "/agreements", label: t.navAgreements, icon: FileSignature },
          { href: "/remittance", label: "Send Money", icon: Send },
        ]
      : []),
  ];

  const moreLinks = [
    { href: "/onboarding", label: "Sign In / Setup", icon: UserCheck },
    { href: "/agreements", label: "Smart Agreements", icon: FileSignature },
    { href: "/credentials", label: "Verifiable Proofs (VC)", icon: ShieldCheck },
    { href: "/zk", label: "Private Proof (ZK)", icon: KeyRound },
    { href: "/remittance", label: "Low-Cost Remittance", icon: Send },
    { href: "/recovery", label: "Trusted Contacts & Recovery", icon: Lock },
    { href: "/land", label: "Land Parcels & Nominee", icon: MapPin },
    { href: "/scam-check", label: "Scam Alerts & Checker", icon: AlertOctagon },
    { href: "/institution", label: "Institution & NGO Portal", icon: Building2 },
    { href: "/settings", label: "Accessibility & Privacy", icon: Settings },
  ];

  return (
    <div className="flex min-h-screen flex-col">
      {!online && (
        <div
          role="status"
          className="flex items-center justify-center gap-2 px-4 py-2 text-xs font-semibold sm:text-sm"
          style={{ background: "var(--warn-bg)", color: "var(--warn-ink)" }}
        >
          <WifiOff className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{t.offlineBanner}</span>
        </div>
      )}

      <header
        className="sticky top-0 z-40 border-b backdrop-blur-md"
        style={{
          background: "color-mix(in srgb, var(--bg-elev) 90%, transparent)",
          borderColor: "var(--border)",
        }}
      >
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-2 px-4 py-3">
          <Link href="/" className="flex items-center gap-2.5 font-bold tracking-tight">
            <span
              className="flex h-10 w-10 items-center justify-center rounded-xl"
              style={{ background: "var(--primary)", color: "var(--primary-ink)" }}
            >
              <Shield className="h-5 w-5" aria-hidden="true" />
            </span>
            <div className="leading-tight">
              <div className="text-base font-extrabold">{t.appName}</div>
              <div className="hidden text-[11px] font-medium sm:block" style={{ color: "var(--ink-muted)" }}>
                {online ? t.onlineStatus : t.offlineStatus} · {mode.toUpperCase()}
              </div>
            </div>
          </Link>

          <nav aria-label="Primary navigation" className="hidden items-center gap-1 md:flex">
            {primaryNav.map((item) => {
              const Icon = item.icon;
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={cn(
                    "inline-flex min-h-[42px] items-center gap-1.5 rounded-xl px-3 text-sm font-semibold transition",
                    active ? "shadow-xs" : "hover:opacity-80"
                  )}
                  style={{
                    background: active ? "var(--ok-bg)" : "transparent",
                    color: active ? "var(--ok-ink)" : "var(--ink)",
                  }}
                >
                  <Icon className="h-4 w-4" aria-hidden="true" />
                  <span>{item.label}</span>
                </Link>
              );
            })}
          </nav>

          <div className="flex items-center gap-1.5">
            <span
              title={online ? t.onlineStatus : t.offlineStatus}
              className="hidden h-9 items-center gap-1 rounded-full px-2.5 text-xs font-semibold sm:inline-flex"
              style={{
                background: online ? "var(--ok-bg)" : "var(--warn-bg)",
                color: online ? "var(--ok-ink)" : "var(--warn-ink)",
              }}
            >
              {online ? <Wifi className="h-3.5 w-3.5" /> : <WifiOff className="h-3.5 w-3.5" />}
            </span>

            <label className="sr-only" htmlFor="lang-select">
              Select language
            </label>
            <div className="relative flex items-center">
              <Globe className="pointer-events-none absolute left-2.5 h-3.5 w-3.5" style={{ color: "var(--ink-muted)" }} aria-hidden="true" />
              <select
                id="lang-select"
                value={locale}
                onChange={(e) => setLocale(e.target.value as LocaleCode)}
                className="min-h-[40px] rounded-xl border py-1.5 pl-8 pr-2 text-xs font-semibold"
                style={{
                  background: "var(--bg-elev)",
                  borderColor: "var(--border)",
                  color: "var(--ink)",
                }}
              >
                {LOCALES.map((loc) => (
                  <option key={loc.code} value={loc.code}>
                    {loc.native}
                  </option>
                ))}
              </select>
            </div>

            <button
              type="button"
              onClick={toggleLowDataMode}
              title={t.lowData}
              aria-label={t.lowData}
              aria-pressed={lowDataMode}
              className="hidden h-10 w-10 items-center justify-center rounded-xl border sm:inline-flex"
              style={{
                borderColor: lowDataMode ? "var(--accent)" : "var(--border)",
                background: lowDataMode ? "var(--accent-soft)" : "var(--bg-elev)",
                color: lowDataMode ? "var(--accent)" : "var(--ink)",
              }}
            >
              <Zap className="h-4 w-4" aria-hidden="true" />
            </button>

            <button
              type="button"
              onClick={toggleHighContrast}
              title={t.highContrast}
              aria-label={t.highContrast}
              aria-pressed={highContrast}
              className="hidden h-10 w-10 items-center justify-center rounded-xl border sm:inline-flex"
              style={{
                borderColor: highContrast ? "var(--primary)" : "var(--border)",
                background: "var(--bg-elev)",
                color: "var(--ink)",
              }}
            >
              <Contrast className="h-4 w-4" aria-hidden="true" />
            </button>

            <button
              type="button"
              onClick={toggleTheme}
              aria-label={theme === "light" ? "Switch to dark theme" : "Switch to light theme"}
              className="inline-flex h-10 w-10 items-center justify-center rounded-xl border"
              style={{ borderColor: "var(--border)", background: "var(--bg-elev)", color: "var(--ink)" }}
            >
              {theme === "light" ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
            </button>

            <button
              type="button"
              onClick={() => setMenuOpen((o) => !o)}
              aria-label={menuOpen ? "Close menu" : "Open menu"}
              className="inline-flex h-10 w-10 items-center justify-center rounded-xl border"
              style={{ borderColor: "var(--border)", background: "var(--bg-elev)", color: "var(--ink)" }}
            >
              {menuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {/* Drawer menu for mode switch + all P0/P1/P2 modules */}
        {menuOpen && (
          <div
            className="border-t px-4 py-4"
            style={{ background: "var(--bg-elev)", borderColor: "var(--border)" }}
          >
            <div className="mx-auto max-w-6xl space-y-4">
              <div>
                <div className="mb-2 text-xs font-bold uppercase tracking-wider" style={{ color: "var(--ink-muted)" }}>
                  Experience Mode
                </div>
                <div className="flex flex-wrap gap-2">
                  {(["beginner", "intermediate", "pro"] as AppMode[]).map((m) => (
                    <button
                      key={m}
                      type="button"
                      onClick={() => setMode(m)}
                      className="min-h-[40px] rounded-xl border px-4 text-sm font-semibold capitalize"
                      style={{
                        background: mode === m ? "var(--primary)" : "var(--bg-subtle)",
                        color: mode === m ? "var(--primary-ink)" : "var(--ink)",
                        borderColor: mode === m ? "var(--primary)" : "var(--border)",
                      }}
                    >
                      {t[m]}
                    </button>
                  ))}
                </div>
              </div>
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 md:grid-cols-3">
                {moreLinks.map((lnk) => {
                  const Icon = lnk.icon;
                  return (
                    <Link
                      key={lnk.href}
                      href={lnk.href}
                      onClick={() => setMenuOpen(false)}
                      className="flex min-h-[46px] items-center gap-2.5 rounded-xl border px-3 py-2 text-sm font-semibold transition hover:opacity-85"
                      style={{ borderColor: "var(--border)", background: "var(--bg)" }}
                    >
                      <Icon className="h-4 w-4 shrink-0" style={{ color: "var(--primary)" }} aria-hidden="true" />
                      <span>{lnk.label}</span>
                    </Link>
                  );
                })}
              </div>
            </div>
          </div>
        )}
      </header>

      <main id="main-content" className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 pb-24 md:pb-10">
        {children}
      </main>

      {/* Mobile bottom tab bar */}
      <nav
        aria-label="Mobile navigation"
        className="fixed bottom-0 left-0 right-0 z-30 flex items-center justify-around border-t py-1.5 md:hidden"
        style={{ background: "var(--bg-elev)", borderColor: "var(--border)" }}
      >
        <Link href="/" className="flex min-h-[48px] flex-col items-center justify-center px-2 text-[11px] font-semibold">
          <Home className="h-5 w-5" style={{ color: pathname === "/" ? "var(--primary)" : "var(--ink-muted)" }} />
          <span>{t.navHome}</span>
        </Link>
        <Link href="/vault" className="flex min-h-[48px] flex-col items-center justify-center px-2 text-[11px] font-semibold">
          <Lock className="h-5 w-5" style={{ color: pathname === "/vault" ? "var(--primary)" : "var(--ink-muted)" }} />
          <span>{t.navVault}</span>
        </Link>
        <Link href="/verify" className="flex min-h-[48px] flex-col items-center justify-center px-2 text-[11px] font-semibold">
          <ShieldCheck className="h-5 w-5" style={{ color: pathname.startsWith("/verify") ? "var(--primary)" : "var(--ink-muted)" }} />
          <span>{t.navVerify}</span>
        </Link>
        <button
          type="button"
          onClick={() => setMenuOpen((o) => !o)}
          className="flex min-h-[48px] flex-col items-center justify-center px-2 text-[11px] font-semibold"
        >
          <Menu className="h-5 w-5" style={{ color: "var(--ink-muted)" }} />
          <span>{t.navMore}</span>
        </button>
      </nav>

      <footer
        className="hidden border-t py-6 text-xs md:block"
        style={{ borderColor: "var(--border)", color: "var(--ink-muted)" }}
      >
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2 px-4">
          <span>TrustVault · Open-source · Zero personal data stored on-chain · DPDP Act 2023 aware</span>
          <div className="flex gap-4">
            <Link href="/verify" className="hover:underline">Verify</Link>
            <Link href="/scam-check" className="hover:underline">Scam Help (1930)</Link>
            <Link href="/institution" className="hover:underline">NGO &amp; Lender Portal</Link>
            <Link href="/settings" className="hover:underline">Privacy &amp; Accessibility</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
