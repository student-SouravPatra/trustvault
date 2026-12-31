"use client";

import React, { useEffect, useState } from "react";
import { AlertTriangle, FileSignature, Sparkles } from "lucide-react";
import { apiFetch, getAccessToken } from "@/lib/api";
import { useApp } from "@/lib/app-context";
import { PageHeader, StatusBadge } from "@/components/ui";
import { formatINR } from "@/lib/utils";

interface Clause {
  id: string;
  heading: string;
  text: string;
}

interface AgreementItem {
  id: string;
  title: string;
  template_type: string;
  summary: string;
  clauses: Clause[];
  status: string;
  signatures_count: number;
  signature_threshold: number;
  escrow?: { amount_inr: number; state: string } | null;
}

export default function AgreementsPage() {
  const { locale } = useApp();
  const [items, setItems] = useState<AgreementItem[]>([]);
  const [tpl, setTpl] = useState("rent");
  const [amount, setAmount] = useState(12000);
  const [withEscrow, setWithEscrow] = useState(true);
  const [question, setQuestion] = useState("");
  const [aiResult, setAiResult] = useState<{
    summary: string;
    risk_flags: { clause_id: string; warning: string }[];
    citations: string[];
    disclaimer: string;
  } | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const load = async () => {
    if (!getAccessToken()) return;
    try {
      setItems(await apiFetch<AgreementItem[]>("/agreements/"));
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    load();
  }, []);

  const createNew = async () => {
    try {
      await apiFetch("/agreements/", {
        method: "POST",
        body: JSON.stringify({ template_type: tpl, amount_inr: amount, enable_escrow: withEscrow }),
      });
      setMsg("Agreement drafted, signed by you, and anchored!");
      await load();
    } catch (e) {
      setMsg(e instanceof Error ? e.message : "Sign in first on Onboarding page.");
    }
  };

  const askAssistant = async (clauses: Clause[]) => {
    const res = await apiFetch<typeof aiResult>("/ml/assistant/explain", {
      method: "POST",
      body: JSON.stringify({ clauses, question, locale }),
    });
    setAiResult(res);
  };

  const fundEscrow = async (id: string, amt: number) => {
    await apiFetch(`/agreements/${id}/escrow/fund?amount_inr=${amt}`, { method: "POST" });
    await load();
  };

  const releaseEscrow = async (id: string) => {
    await apiFetch(`/agreements/${id}/escrow/release`, { method: "POST" });
    await load();
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Smart Agreements & Assistant"
        subtitle="Clear templates for rent, farm lease, freelance work, and small loans — with plain-language AI review and optional escrow."
      />

      {msg && (
        <div className="rounded-xl p-3 text-sm font-semibold" style={{ background: "var(--ok-bg)", color: "var(--ok-ink)" }}>
          {msg}
        </div>
      )}

      <div className="tv-card space-y-4 p-5">
        <div className="flex items-center gap-2 font-bold">
          <FileSignature className="h-4 w-4" style={{ color: "var(--primary)" }} /> Draft a new agreement
        </div>
        <div className="grid gap-3 sm:grid-cols-4">
          <select className="tv-input" value={tpl} onChange={(e) => setTpl(e.target.value)} aria-label="Agreement template">
            <option value="rent">Home Rent Agreement</option>
            <option value="farm_lease">Seasonal Farm Lease</option>
            <option value="freelance">Work &amp; Milestone Escrow</option>
            <option value="small_loan">Family Small Loan Note</option>
            <option value="cooperative">SHG Multi-Party Pool</option>
          </select>
          <input
            type="number"
            className="tv-input"
            aria-label="Amount in INR"
            value={amount}
            onChange={(e) => setAmount(Number(e.target.value))}
          />
          <label className="flex items-center gap-2 rounded-xl border px-3 text-sm font-medium" style={{ borderColor: "var(--border)" }}>
            <input type="checkbox" checked={withEscrow} onChange={(e) => setWithEscrow(e.target.checked)} />
            Optional escrow
          </label>
          <button type="button" onClick={createNew} className="tv-btn-primary">
            Create &amp; Sign
          </button>
        </div>
      </div>

      {/* Contract assistant quick explainer */}
      <div className="tv-card space-y-3 p-5">
        <div className="flex items-center gap-2 font-bold">
          <Sparkles className="h-4 w-4" style={{ color: "var(--accent)" }} /> Ask the Contract Assistant (cites clauses)
        </div>
        <div className="flex flex-col gap-2 sm:flex-row">
          <input
            className="tv-input"
            placeholder="e.g. Are there any risky deposit or penalty clauses?"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
          />
          <button
            type="button"
            onClick={() =>
              askAssistant(
                items[0]?.clauses || [
                  { id: "C1", heading: "Rent", text: "Monthly rent Rs. 12,000 paid with receipt." },
                  { id: "C2", heading: "Deposit", text: "Refundable within 15 days. Late penalty capped." },
                ]
              )
            }
            className="tv-btn-secondary shrink-0"
          >
            Explain Clauses
          </button>
        </div>
        {aiResult && (
          <div className="space-y-2 rounded-2xl border p-4 text-sm" style={{ background: "var(--bg)", borderColor: "var(--border)" }}>
            <p className="font-semibold">{aiResult.summary}</p>
            <div className="text-xs" style={{ color: "var(--ink-muted)" }}>
              Cited clauses: {aiResult.citations.join(", ") || "None"}
            </div>
            {aiResult.risk_flags.map((f, i) => (
              <div key={i} className="flex items-start gap-2 rounded-xl p-2 text-xs" style={{ background: "var(--warn-bg)", color: "var(--warn-ink)" }}>
                <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                <span><strong>[{f.clause_id}]</strong> {f.warning}</span>
              </div>
            ))}
            <p className="text-xs italic" style={{ color: "var(--ink-muted)" }}>{aiResult.disclaimer}</p>
          </div>
        )}
      </div>

      {/* Agreements list */}
      <div className="grid gap-4 md:grid-cols-2">
        {items.map((ag) => (
          <article key={ag.id} className="tv-card flex flex-col justify-between gap-3 p-5">
            <div className="space-y-2">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h3 className="font-bold">{ag.title}</h3>
                  <div className="text-xs capitalize" style={{ color: "var(--ink-muted)" }}>
                    {ag.template_type.replace("_", " ")} · Signatures {ag.signatures_count}/{ag.signature_threshold}
                  </div>
                </div>
                <StatusBadge
                  status={ag.status === "disputed" ? "check_this" : "verified"}
                  label={ag.status.replace("_", " ")}
                />
              </div>
              <p className="text-xs" style={{ color: "var(--ink-muted)" }}>{ag.summary}</p>
              <ul className="space-y-1 text-xs">
                {ag.clauses.slice(0, 3).map((c) => (
                  <li key={c.id} className="rounded-lg px-2.5 py-1.5" style={{ background: "var(--bg-subtle)" }}>
                    <strong>[{c.id}] {c.heading}:</strong> {c.text}
                  </li>
                ))}
              </ul>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 border-t pt-3" style={{ borderColor: "var(--border)" }}>
              <button type="button" onClick={() => askAssistant(ag.clauses)} className="tv-btn-secondary min-h-[36px] text-xs">
                <Sparkles className="h-3.5 w-3.5" /> Review with AI
              </button>
              {ag.escrow && (
                <div className="flex items-center gap-2 text-xs">
                  <span className="font-semibold">Escrow: {formatINR(ag.escrow.amount_inr)} ({ag.escrow.state})</span>
                  {ag.escrow.state === "none" && (
                    <button type="button" onClick={() => fundEscrow(ag.id, ag.escrow!.amount_inr)} className="tv-btn-primary min-h-[32px] px-3 text-xs">
                      Fund
                    </button>
                  )}
                  {ag.escrow.state === "funded" && (
                    <button type="button" onClick={() => releaseEscrow(ag.id)} className="tv-btn-primary min-h-[32px] px-3 text-xs">
                      Release
                    </button>
                  )}
                </div>
              )}
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
