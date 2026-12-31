"use client";

import React, { useEffect, useState } from "react";
import { AlertTriangle, MapPin, Send } from "lucide-react";
import { apiFetch, getAccessToken } from "@/lib/api";
import { PageHeader, StatusBadge } from "@/components/ui";
import { formatINR } from "@/lib/utils";

interface Quote {
  amount_inr: number;
  fee_inr: number;
  traditional_fee_inr: number;
  savings_inr: number;
  fx_rate: number;
  eta_minutes: number;
}

interface Partner {
  id: string;
  name: string;
  type: string;
  fee_inr: number;
  hours: string;
  districts: string[];
}

export default function RemittancePage() {
  const [corridor, setCorridor] = useState("AED-INR");
  const [rail, setRail] = useState("stablecoin_mock");
  const [amountSrc, setAmountSrc] = useState(500);
  const [quote, setQuote] = useState<Quote | null>(null);
  const [partners, setPartners] = useState<Partner[]>([]);
  const [recipient, setRecipient] = useState("Sunita Devi");
  const [phone, setPhone] = useState("+919822112233");
  const [isNew, setIsNew] = useState(false);
  const [result, setResult] = useState<{ status: string; savings_inr: number; fraud_check: { flagged: boolean; score: number; reasons: string[] } } | null>(null);

  useEffect(() => {
    apiFetch<Quote>(`/transfers/quote?corridor=${corridor}&amount_source=${amountSrc}&rail=${rail}`)
      .then(setQuote)
      .catch(() => {});
  }, [corridor, amountSrc, rail]);

  useEffect(() => {
    apiFetch<Partner[]>("/transfers/partners").then(setPartners).catch(() => {});
  }, []);

  const sendTransfer = async () => {
    if (!getAccessToken()) return;
    const res = await apiFetch<typeof result>("/transfers/", {
      method: "POST",
      headers: { "Idempotency-Key": `ui-${Date.now()}` },
      body: JSON.stringify({
        recipient_name: recipient,
        recipient_phone: phone,
        corridor,
        amount_source: amountSrc,
        rail,
        is_new_recipient: isNew,
      }),
    });
    setResult(res);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Low-Cost Family Remittance (Mock Rail)"
        subtitle="Live fee comparison vs traditional providers, explainable fraud protection, and local cash-out partner directory."
      />

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="tv-card space-y-4 p-6">
          <h2 className="text-lg font-bold">Send Money Home</h2>
          <div className="grid gap-3 sm:grid-cols-2">
            <select className="tv-input" value={corridor} onChange={(e) => setCorridor(e.target.value)} aria-label="Corridor">
              <option value="AED-INR">UAE (AED) → India</option>
              <option value="SAR-INR">Saudi (SAR) → India</option>
              <option value="USD-INR">USA (USD) → India</option>
              <option value="GBP-INR">UK (GBP) → India</option>
            </select>
            <select className="tv-input" value={rail} onChange={(e) => setRail(e.target.value)} aria-label="Rail">
              <option value="stablecoin_mock">Stablecoin Mock (0.8%)</option>
              <option value="upi_mock">UPI-linked Mock (1.1%)</option>
            </select>
            <input type="number" className="tv-input" value={amountSrc} onChange={(e) => setAmountSrc(Number(e.target.value))} aria-label="Amount source" />
            <input className="tv-input" value={recipient} onChange={(e) => setRecipient(e.target.value)} placeholder="Recipient name" />
            <input className="tv-input sm:col-span-2" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="Recipient phone" />
          </div>
          <label className="flex items-center gap-2 text-xs font-medium">
            <input type="checkbox" checked={isNew} onChange={(e) => setIsNew(e.target.checked)} />
            First-time recipient (triggers extra fraud review)
          </label>

          {quote && (
            <div className="grid grid-cols-3 gap-2 rounded-2xl border p-3 text-center text-xs" style={{ background: "var(--bg)", borderColor: "var(--border)" }}>
              <div>
                <div style={{ color: "var(--ink-muted)" }}>Family gets</div>
                <div className="text-sm font-bold">{formatINR(quote.amount_inr)}</div>
              </div>
              <div>
                <div style={{ color: "var(--ink-muted)" }}>Our fee</div>
                <div className="text-sm font-bold" style={{ color: "var(--primary)" }}>{formatINR(quote.fee_inr)}</div>
              </div>
              <div>
                <div style={{ color: "var(--ok-ink)" }}>You save</div>
                <div className="text-sm font-extrabold" style={{ color: "var(--ok-ink)" }}>{formatINR(quote.savings_inr)}</div>
              </div>
            </div>
          )}

          <button type="button" onClick={sendTransfer} className="tv-btn-primary w-full">
            <Send className="h-4 w-4" /> Send (Mock Transfer)
          </button>

          {result && (
            <div className="space-y-2 rounded-xl border p-4 text-sm" style={{ background: result.fraud_check.flagged ? "var(--warn-bg)" : "var(--ok-bg)", borderColor: "var(--border)" }}>
              <div className="flex items-center justify-between">
                <strong>Status: {result.status}</strong>
                <StatusBadge status={result.fraud_check.flagged ? "check_this" : "verified"} />
              </div>
              <p className="text-xs">
                <AlertTriangle className="mr-1 inline h-3.5 w-3.5" />
                Fraud check ({result.fraud_check.score}): {result.fraud_check.reasons.join(" ")}
              </p>
            </div>
          )}
        </div>

        <div className="space-y-3">
          <h2 className="text-lg font-bold">Nearby Cash-Out Partners</h2>
          {partners.map((p) => (
            <div key={p.id} className="tv-card flex items-start justify-between gap-3 p-4">
              <div className="space-y-1">
                <div className="flex items-center gap-1.5 font-bold">
                  <MapPin className="h-4 w-4" style={{ color: "var(--accent)" }} /> {p.name}
                </div>
                <div className="text-xs" style={{ color: "var(--ink-muted)" }}>{p.type} · Open {p.hours}</div>
                <div className="text-xs" style={{ color: "var(--ink-muted)" }}>Areas: {p.districts.join(", ")}</div>
              </div>
              <span className="rounded-full px-3 py-1 text-xs font-bold" style={{ background: "var(--ok-bg)", color: "var(--ok-ink)" }}>
                Fee: {p.fee_inr === 0 ? "Free" : `₹${p.fee_inr}`}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
