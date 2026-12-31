"use client";

import React, { useEffect, useState } from "react";
import { Building2, KeyRound, ShieldCheck } from "lucide-react";
import { apiFetch, getAccessToken } from "@/lib/api";
import { PageHeader, StatusBadge } from "@/components/ui";

export default function InstitutionPortalPage() {
  const [dpStats, setDpStats] = useState<{ privacy_guarantee: string; noisy_category_counts: Record<string, number> } | null>(null);
  const [metrics, setMetrics] = useState<Record<string, number> | null>(null);
  const [newKey, setNewKey] = useState<string | null>(null);
  const [bulkInput, setBulkInput] = useState("");
  const [bulkResults, setBulkResults] = useState<{ hash: string; status: string; label: string }[]>([]);

  useEffect(() => {
    apiFetch<typeof dpStats>("/admin/ngo/dp-stats").then(setDpStats).catch(() => {});
    if (getAccessToken()) {
      apiFetch<Record<string, number>>("/admin/metrics").then(setMetrics).catch(() => {});
    }
  }, []);

  const createKey = async () => {
    if (!getAccessToken()) return;
    const res = await apiFetch<{ api_key_once: string }>("/institutions/api-keys", {
      method: "POST",
      body: JSON.stringify({ name: "Verification Portal Key" }),
    });
    setNewKey(res.api_key_once);
  };

  const runBulk = async () => {
    if (!getAccessToken()) return;
    const hashes = bulkInput.split(/\s+/).filter(Boolean);
    const res = await apiFetch<{ results: typeof bulkResults }>("/institutions/bulk-verify", {
      method: "POST",
      body: JSON.stringify({ hashes }),
    });
    setBulkResults(res.results);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Institution, Notary & NGO Portal"
        subtitle="Verify documents at scale with API keys, track assisted onboarding, and view differentially private community analytics."
      />

      {metrics && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          {Object.entries(metrics).slice(0, 8).map(([k, v]) => (
            <div key={k} className="tv-card p-4">
              <div className="text-xs capitalize" style={{ color: "var(--ink-muted)" }}>{k.replace("_", " ")}</div>
              <div className="text-2xl font-extrabold" style={{ color: "var(--primary)" }}>{v}</div>
            </div>
          ))}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="tv-card space-y-4 p-5">
          <div className="flex items-center gap-2 font-bold"><KeyRound className="h-4 w-4" style={{ color: "var(--primary)" }} /> API Keys &amp; Bulk Verify</div>
          <button type="button" onClick={createKey} className="tv-btn-secondary text-sm">
            Generate Scoped API Key
          </button>
          {newKey && (
            <code className="block break-all rounded-xl p-3 text-xs" style={{ background: "var(--ok-bg)", color: "var(--ok-ink)" }}>
              Copy once: {newKey}
            </code>
          )}
          <textarea
            rows={3}
            className="tv-input font-mono text-xs"
            placeholder="Paste one or more document hashes (space or newline separated)"
            value={bulkInput}
            onChange={(e) => setBulkInput(e.target.value)}
          />
          <button type="button" onClick={runBulk} className="tv-btn-primary text-sm">
            <ShieldCheck className="h-4 w-4" /> Bulk Verify
          </button>
          {bulkResults.length > 0 && (
            <div className="space-y-1.5">
              {bulkResults.map((r, i) => (
                <div key={i} className="flex items-center justify-between rounded-lg border px-3 py-2 text-xs" style={{ borderColor: "var(--border)" }}>
                  <span className="truncate font-mono max-w-[60%]">{r.hash}</span>
                  <StatusBadge status={r.status === "authentic" ? "verified" : r.status === "revoked" ? "revoked" : "altered"} label={r.label} />
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="tv-card space-y-3 p-5">
          <div className="flex items-center gap-2 font-bold"><Building2 className="h-4 w-4" style={{ color: "var(--accent)" }} /> Differentially Private NGO Insights</div>
          {dpStats ? (
            <>
              <p className="text-xs" style={{ color: "var(--ink-muted)" }}>{dpStats.privacy_guarantee}</p>
              <div className="space-y-2">
                {Object.entries(dpStats.noisy_category_counts).map(([cat, count]) => (
                  <div key={cat} className="flex items-center gap-3 text-sm">
                    <span className="w-28 capitalize font-semibold">{cat}</span>
                    <div className="h-3 flex-1 overflow-hidden rounded-full" style={{ background: "var(--bg-subtle)" }}>
                      <div className="h-full rounded-full" style={{ width: `${Math.min(100, count * 12)}%`, background: "var(--primary)" }} />
                    </div>
                    <span className="w-8 text-right font-mono text-xs">{count}</span>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <p className="text-sm" style={{ color: "var(--ink-muted)" }}>Connect to backend API to view live privacy-preserving statistics.</p>
          )}
        </div>
      </div>
    </div>
  );
}
