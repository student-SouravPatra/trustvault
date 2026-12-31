"use client";

import React, { useEffect, useState } from "react";
import { AlertOctagon, ShieldCheck } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { PageHeader, StatusBadge } from "@/components/ui";

interface AlertItem {
  id: string;
  title: string;
  category: string;
  severity: string;
  district: string;
  description: string;
}

export default function ScamCheckPage() {
  const [text, setText] = useState("");
  const [res, setRes] = useState<{ risk_score: number; verdict: string; reasons: string[]; advice: string } | null>(null);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);

  useEffect(() => {
    apiFetch<AlertItem[]>("/community/scam-alerts").then(setAlerts).catch(() => {});
  }, []);

  const check = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!text.trim()) return;
    const data = await apiFetch<typeof res>("/ml/scam-check", {
      method: "POST",
      body: JSON.stringify({ text }),
    });
    setRes(data);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Scam Alerts & Message Checker"
        subtitle="Paste any suspicious SMS, WhatsApp forward, or payment request to check for common fraud signals."
      />

      <form onSubmit={check} className="tv-card space-y-3 p-6">
        <label htmlFor="scam-input" className="block text-sm font-bold">
          Is this message suspicious?
        </label>
        <textarea
          id="scam-input"
          rows={3}
          className="tv-input"
          placeholder="Example: Urgent! Your KYC expired. Share OTP or click http://bit.ly/fake-kyc"
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        <button type="submit" className="tv-btn-primary">
          <AlertOctagon className="h-4 w-4" /> Check Message
        </button>

        {res && (
          <div
            className="space-y-2 rounded-2xl border p-4 text-sm"
            style={{
              background: res.verdict === "high_risk" ? "var(--bad-bg)" : res.verdict === "caution" ? "var(--warn-bg)" : "var(--ok-bg)",
              color: res.verdict === "high_risk" ? "var(--bad-ink)" : res.verdict === "caution" ? "var(--warn-ink)" : "var(--ok-ink)",
              borderColor: "var(--border)",
            }}
          >
            <div className="flex items-center justify-between">
              <strong>Risk Score: {Math.round(res.risk_score * 100)}%</strong>
              <StatusBadge status={res.verdict === "high_risk" ? "altered" : res.verdict === "caution" ? "check_this" : "verified"} label={res.verdict.replace("_", " ")} />
            </div>
            <ul className="list-disc pl-5 text-xs">
              {res.reasons.map((r, i) => <li key={i}>{r}</li>)}
            </ul>
            <p className="text-xs font-semibold">{res.advice}</p>
          </div>
        )}
      </form>

      <div className="space-y-3">
        <h2 className="flex items-center gap-2 text-lg font-bold">
          <ShieldCheck className="h-5 w-5" style={{ color: "var(--accent)" }} /> Community Scam Alert Feed
        </h2>
        <div className="grid gap-3 md:grid-cols-2">
          {alerts.map((a) => (
            <article key={a.id} className="tv-card space-y-2 p-4">
              <div className="flex items-start justify-between gap-2">
                <h3 className="font-bold">{a.title}</h3>
                <StatusBadge status={a.severity === "high" ? "altered" : "check_this"} label={a.district} />
              </div>
              <p className="text-xs" style={{ color: "var(--ink-muted)" }}>{a.description}</p>
            </article>
          ))}
        </div>
      </div>
    </div>
  );
}
