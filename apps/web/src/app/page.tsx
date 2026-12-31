"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  Calculator,
  CheckCircle2,
  ChevronDown,
  Download,
  FileSignature,
  Lock,
  Mic,
  ShieldCheck,
  Sparkles,
  Users,
  WifiOff,
} from "lucide-react";
import { useApp, type AppMode } from "@/lib/app-context";
import { StatusBadge, VoiceReadButton } from "@/components/ui";
import { formatINR } from "@/lib/utils";

const CORRIDORS: Record<string, { label: string; rate: number; tradPct: number }> = {
  "AED-INR": { label: "UAE (AED) → India", rate: 22.85, tradPct: 0.055 },
  "SAR-INR": { label: "Saudi (SAR) → India", rate: 22.38, tradPct: 0.058 },
  "USD-INR": { label: "USA (USD) → India", rate: 84.1, tradPct: 0.062 },
  "GBP-INR": { label: "UK (GBP) → India", rate: 106.4, tradPct: 0.06 },
};

const FAQS = [
  {
    q: "Do I need to understand crypto or save a seed phrase?",
    a: "Never. Your phone passkey or OTP handles security invisibly. If you lose your phone, trusted contacts or a local help center help recover your account.",
  },
  {
    q: "Does TrustVault put my personal papers on a public blockchain?",
    a: "No. Your file is encrypted on your phone before upload. Only an unreadable, salted fingerprint is sealed in a batch. Deleting your file unlinks that fingerprint forever.",
  },
  {
    q: "What if I have weak signal or no internet?",
    a: "Everything works offline first. Save papers on your phone right away — TrustVault shows 'Saved locally' and syncs automatically when you reconnect.",
  },
  {
    q: "What happens if an upload is flagged as suspicious?",
    a: "Nothing is ever auto-rejected. An amber 'Check this' badge explains why in plain language, and you can request a human review or appeal anytime.",
  },
];

export default function LandingPage() {
  const { t, mode, setMode } = useApp();
  const [demoInput, setDemoInput] = useState("TV-DEMO-VERIFIED-712");
  const [demoResult, setDemoResult] = useState<"verified" | "check_this" | "altered">("verified");
  const [corridor, setCorridor] = useState("AED-INR");
  const [amount, setAmount] = useState(1000);
  const [openFaq, setOpenFaq] = useState<number | null>(0);
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const [installPrompt, setInstallPrompt] = useState<any>(null);

  useEffect(() => {
    const handler = (e: Event) => {
      e.preventDefault();
      setInstallPrompt(e);
    };
    window.addEventListener("beforeinstallprompt", handler);
    return () => window.removeEventListener("beforeinstallprompt", handler);
  }, []);

  const runDemoVerify = (sample: string) => {
    setDemoInput(sample);
    const up = sample.toUpperCase();
    if (up.includes("ALTER") || up.includes("FAKE")) setDemoResult("altered");
    else if (up.includes("CHECK") || up.includes("REVIEW")) setDemoResult("check_this");
    else setDemoResult("verified");
  };

  const c = CORRIDORS[corridor];
  const inrAmt = amount * c.rate;
  const tradFee = Math.max(180, inrAmt * c.tradPct);
  const tvFee = Math.max(12, inrAmt * 0.008);
  const saved = Math.max(0, tradFee - tvFee);

  return (
    <div className="space-y-14">
      {/* Hero */}
      <section
        className="relative overflow-hidden rounded-3xl border px-6 py-10 sm:px-10 sm:py-14"
        style={{
          background:
            "linear-gradient(145deg, var(--bg-elev) 0%, var(--ok-bg) 100%)",
          borderColor: "var(--border)",
        }}
      >
        <div className="max-w-3xl space-y-5">
          <div className="flex flex-wrap items-center gap-2">
            <span
              className="inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold"
              style={{ background: "var(--accent-soft)", color: "var(--accent)" }}
            >
              <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
              Made for India · 6 Languages · Offline-first
            </span>
            <VoiceReadButton text={`${t.heroTitle}. ${t.heroSubtitle}`} />
          </div>

          <h1 className="text-3xl font-extrabold tracking-tight sm:text-5xl sm:leading-[1.12]">
            {t.heroTitle}
          </h1>

          <p className="max-w-2xl text-base sm:text-lg" style={{ color: "var(--ink-muted)" }}>
            {t.heroSubtitle}
          </p>

          <div className="flex flex-wrap gap-3 pt-2">
            <Link href="/vault" className="tv-btn-primary text-base">
              <Lock className="h-5 w-5" aria-hidden="true" />
              {t.ctaStart}
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
            <Link href="/verify" className="tv-btn-secondary text-base">
              <ShieldCheck className="h-5 w-5" aria-hidden="true" />
              {t.ctaVerify}
            </Link>
            {installPrompt && (
              <button
                type="button"
                onClick={() => installPrompt.prompt()}
                className="tv-btn-secondary text-sm"
              >
                <Download className="h-4 w-4" aria-hidden="true" />
                Install App
              </button>
            )}
          </div>

          <div className="grid grid-cols-2 gap-3 pt-5 sm:grid-cols-4">
            {[
              { icon: WifiOff, label: "Works Offline" },
              { icon: Mic, label: "Voice Friendly" },
              { icon: Lock, label: "Zero Data On-Chain" },
              { icon: CheckCircle2, label: "₹0 Gas Fees" },
            ].map((item) => {
              const Icon = item.icon;
              return (
                <div
                  key={item.label}
                  className="flex items-center gap-2 rounded-xl border px-3 py-2.5 text-xs font-semibold sm:text-sm"
                  style={{ background: "var(--bg-elev)", borderColor: "var(--border)" }}
                >
                  <Icon className="h-4 w-4 shrink-0" style={{ color: "var(--primary)" }} aria-hidden="true" />
                  <span>{item.label}</span>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Three-Mode Explainer */}
      <section aria-labelledby="modes-heading" className="space-y-4">
        <div>
          <h2 id="modes-heading" className="text-2xl font-bold tracking-tight">
            One app that grows with you
          </h2>
          <p className="text-sm" style={{ color: "var(--ink-muted)" }}>
            Choose your comfort level now — you can switch anytime.
          </p>
        </div>
        <div className="grid gap-4 md:grid-cols-3">
          {(
            [
              {
                id: "beginner" as AppMode,
                title: t.beginner,
                desc: t.beginnerDesc,
                icon: Users,
                tags: ["Save", "Share proof", "Verify"],
              },
              {
                id: "intermediate" as AppMode,
                title: t.intermediate,
                desc: t.intermediateDesc,
                icon: FileSignature,
                tags: ["Agreements", "Remittance", "Credentials"],
              },
              {
                id: "pro" as AppMode,
                title: t.pro,
                desc: t.proDesc,
                icon: ShieldCheck,
                tags: ["APIs", "Bulk verify", "NGO Dashboard"],
              },
            ] as const
          ).map((m) => {
            const Icon = m.icon;
            const active = mode === m.id;
            return (
              <button
                key={m.id}
                type="button"
                onClick={() => setMode(m.id)}
                className="tv-card flex flex-col items-start gap-3 p-5 text-left transition hover:-translate-y-0.5"
                style={{
                  borderColor: active ? "var(--primary)" : "var(--border)",
                  borderWidth: active ? 2 : 1,
                }}
              >
                <div className="flex w-full items-center justify-between">
                  <span
                    className="flex h-11 w-11 items-center justify-center rounded-xl"
                    style={{
                      background: active ? "var(--primary)" : "var(--bg-subtle)",
                      color: active ? "var(--primary-ink)" : "var(--primary)",
                    }}
                  >
                    <Icon className="h-5 w-5" aria-hidden="true" />
                  </span>
                  {active && (
                    <span className="text-xs font-bold" style={{ color: "var(--primary)" }}>
                      Active Mode
                    </span>
                  )}
                </div>
                <div className="text-lg font-bold">{m.title}</div>
                <p className="text-sm" style={{ color: "var(--ink-muted)" }}>
                  {m.desc}
                </p>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {m.tags.map((tag) => (
                    <span
                      key={tag}
                      className="rounded-full px-2.5 py-0.5 text-xs font-semibold"
                      style={{ background: "var(--bg-subtle)" }}
                    >
                      {tag}
                    </span>
                  ))}
                </div>
              </button>
            );
          })}
        </div>
      </section>

      {/* Live Verify Demo + Remittance Calculator */}
      <section className="grid gap-6 lg:grid-cols-2">
        <div className="tv-card space-y-4 p-6">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5" style={{ color: "var(--primary)" }} aria-hidden="true" />
            <h2 className="text-xl font-bold">Try Instant Verify Demo</h2>
          </div>
          <p className="text-sm" style={{ color: "var(--ink-muted)" }}>
            See how landlords, banks, or employers check a record in one tap — without needing an account.
          </p>
          <div className="flex flex-wrap gap-2">
            <button type="button" onClick={() => runDemoVerify("TV-DEMO-VERIFIED-712")} className="tv-btn-secondary min-h-[38px] text-xs">
              Genuine Land Paper
            </button>
            <button type="button" onClick={() => runDemoVerify("TV-DEMO-CHECK-204")} className="tv-btn-secondary min-h-[38px] text-xs">
              Needs Review
            </button>
            <button type="button" onClick={() => runDemoVerify("TV-DEMO-ALTERED-999")} className="tv-btn-secondary min-h-[38px] text-xs">
              Altered Copy
            </button>
          </div>
          <div className="flex gap-2">
            <input
              aria-label="Document code or fingerprint"
              className="tv-input"
              value={demoInput}
              onChange={(e) => runDemoVerify(e.target.value)}
            />
            <Link href="/verify" className="tv-btn-primary shrink-0">
              Open
            </Link>
          </div>
          <div
            className="flex flex-col gap-2 rounded-2xl border p-4"
            style={{ background: "var(--bg)", borderColor: "var(--border)" }}
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-mono" style={{ color: "var(--ink-muted)" }}>
                {demoInput}
              </span>
              <StatusBadge status={demoResult} />
            </div>
            <p className="text-sm">
              {demoResult === "verified" &&
                "Authentic record matched the tamper-proof ledger. Zero personal data revealed."}
              {demoResult === "check_this" &&
                "Fingerprint matches, but automated pre-check flagged bottom-right compression for human review."}
              {demoResult === "altered" &&
                "No matching fingerprint found. This file may have been edited or forged."}
            </p>
          </div>
        </div>

        <div className="tv-card space-y-4 p-6">
          <div className="flex items-center gap-2">
            <Calculator className="h-5 w-5" style={{ color: "var(--accent)" }} aria-hidden="true" />
            <h2 className="text-xl font-bold">Family Remittance Fee Calculator</h2>
          </div>
          <p className="text-sm" style={{ color: "var(--ink-muted)" }}>
            Compare traditional transfer fees against low-cost TrustVault mock rails.
          </p>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="calc-corridor" className="mb-1 block text-xs font-semibold">
                Corridor
              </label>
              <select
                id="calc-corridor"
                className="tv-input"
                value={corridor}
                onChange={(e) => setCorridor(e.target.value)}
              >
                {Object.entries(CORRIDORS).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="calc-amount" className="mb-1 block text-xs font-semibold">
                Amount sent ({corridor.split("-")[0]})
              </label>
              <input
                id="calc-amount"
                type="number"
                min={50}
                max={50000}
                className="tv-input"
                value={amount}
                onChange={(e) => setAmount(Math.max(0, Number(e.target.value)))}
              />
            </div>
          </div>
          <div className="grid grid-cols-3 gap-2.5">
            <div className="rounded-xl border p-3" style={{ background: "var(--bg)", borderColor: "var(--border)" }}>
              <div className="text-[11px]" style={{ color: "var(--ink-muted)" }}>Traditional Fee</div>
              <div className="text-base font-bold line-through">{formatINR(tradFee)}</div>
            </div>
            <div className="rounded-xl border p-3" style={{ background: "var(--bg)", borderColor: "var(--border)" }}>
              <div className="text-[11px]" style={{ color: "var(--ink-muted)" }}>TrustVault Fee</div>
              <div className="text-base font-bold" style={{ color: "var(--primary)" }}>{formatINR(tvFee)}</div>
            </div>
            <div className="rounded-xl border p-3" style={{ background: "var(--ok-bg)", borderColor: "var(--primary)" }}>
              <div className="text-[11px]" style={{ color: "var(--ok-ink)" }}>Family Saves</div>
              <div className="text-base font-extrabold" style={{ color: "var(--ok-ink)" }}>{formatINR(saved)}</div>
            </div>
          </div>
          <Link href="/remittance" className="tv-btn-secondary w-full text-sm">
            Compare Cash-Out Partners
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </section>

      {/* FAQ */}
      <section aria-labelledby="faq-heading" className="space-y-3">
        <h2 id="faq-heading" className="text-2xl font-bold tracking-tight">
          Common questions
        </h2>
        <div className="space-y-2">
          {FAQS.map((item, idx) => {
            const open = openFaq === idx;
            return (
              <div key={item.q} className="tv-card overflow-hidden">
                <button
                  type="button"
                  onClick={() => setOpenFaq(open ? null : idx)}
                  aria-expanded={open}
                  className="flex w-full items-center justify-between px-5 py-4 text-left font-semibold"
                >
                  <span>{item.q}</span>
                  <ChevronDown
                    className={`h-4 w-4 shrink-0 transition ${open ? "rotate-180" : ""}`}
                    aria-hidden="true"
                  />
                </button>
                {open && (
                  <div className="px-5 pb-4 text-sm" style={{ color: "var(--ink-muted)" }}>
                    {item.a}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
