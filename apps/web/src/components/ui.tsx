"use client";

import React from "react";
import { AlertTriangle, CheckCircle2, ShieldAlert, Volume2 } from "lucide-react";
import { cn } from "@/lib/utils";
import { speakText } from "@/lib/voice";
import { useApp } from "@/lib/app-context";

export function StatusBadge({
  status,
  label,
}: {
  status: "verified" | "authentic" | "check_this" | "altered" | "revoked" | "queued" | "anchored";
  label?: string;
}) {
  if (status === "verified" || status === "authentic" || status === "anchored") {
    return (
      <span
        className="inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold"
        style={{ background: "var(--ok-bg)", color: "var(--ok-ink)" }}
      >
        <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
        {label ?? (status === "anchored" ? "Sealed on ledger" : "Verified")}
      </span>
    );
  }
  if (status === "check_this" || status === "queued") {
    return (
      <span
        className="inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold"
        style={{ background: "var(--warn-bg)", color: "var(--warn-ink)" }}
      >
        <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
        {label ?? (status === "queued" ? "Saved · Queued" : "Check this")}
      </span>
    );
  }
  return (
    <span
      className="inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold"
      style={{ background: "var(--bad-bg)", color: "var(--bad-ink)" }}
    >
      <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
      {label ?? (status === "revoked" ? "Revoked" : "Altered")}
    </span>
  );
}

export function VoiceReadButton({ text, className }: { text: string; className?: string }) {
  const { locale, t } = useApp();
  return (
    <button
      type="button"
      onClick={() => speakText(text, locale)}
      aria-label={`${t.listen}: ${text.slice(0, 40)}`}
      className={cn(
        "inline-flex min-h-[40px] items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-semibold transition hover:opacity-90",
        className
      )}
      style={{ borderColor: "var(--border)", background: "var(--bg-subtle)", color: "var(--ink)" }}
    >
      <Volume2 className="h-3.5 w-3.5" aria-hidden="true" />
      <span>{t.listen}</span>
    </button>
  );
}

export function SkeletonCard({ lines = 3 }: { lines?: number }) {
  return (
    <div className="tv-card animate-pulse p-5" aria-busy="true" aria-label="Loading">
      <div className="mb-3 h-5 w-1/3 rounded" style={{ background: "var(--bg-subtle)" }} />
      {Array.from({ length: lines }).map((_, idx) => (
        <div
          key={idx}
          className="mb-2 h-3.5 rounded"
          style={{ width: `${90 - idx * 14}%`, background: "var(--bg-subtle)" }}
        />
      ))}
    </div>
  );
}

export function PageHeader({
  title,
  subtitle,
  action,
}: {
  title: string;
  subtitle?: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">{title}</h1>
        {subtitle && (
          <p className="mt-1 max-w-2xl text-sm sm:text-base" style={{ color: "var(--ink-muted)" }}>
            {subtitle}
          </p>
        )}
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <VoiceReadButton text={`${title}. ${subtitle ?? ""}`} />
        {action}
      </div>
    </div>
  );
}
