"use client";

import React, { useState } from "react";
import { KeyRound, ShieldCheck } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { PageHeader, StatusBadge } from "@/components/ui";

export default function ZKProofPage() {
  const [proofType, setProofType] = useState<"age_over_18" | "district_owner">("age_over_18");
  const [age, setAge] = useState(24);
  const [district, setDistrict] = useState("Satara");
  const [targetDistrict, setTargetDistrict] = useState("Satara");
  const [bundle, setBundle] = useState<Record<string, unknown> | null>(null);
  const [verifyMsg, setVerifyMsg] = useState<{ valid: boolean; message: string } | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const generate = async () => {
    setErr(null);
    setVerifyMsg(null);
    try {
      const res = await apiFetch<Record<string, unknown>>("/zk/proofs", {
        method: "POST",
        body: JSON.stringify({
          proof_type: proofType,
          private_inputs:
            proofType === "age_over_18"
              ? { age, min_age: 18 }
              : { district, target_district: targetDistrict, parcel_secret: "private-deed-01" },
        }),
      });
      setBundle(res);
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Sign in first to generate a saved proof.");
    }
  };

  const verify = async () => {
    if (!bundle) return;
    const res = await apiFetch<{ valid: boolean; message: string }>("/verify/proof", {
      method: "POST",
      body: JSON.stringify({ proof_bundle: bundle }),
    });
    setVerifyMsg(res);
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <PageHeader
        title="Private Proof (Zero-Knowledge)"
        subtitle="Prove facts like 'I am over 18' or 'I own a plot in Satara' without revealing your birthday, ID number, or full deed."
      />

      <div className="tv-card space-y-4 p-6">
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setProofType("age_over_18")}
            className="min-h-[42px] rounded-xl border px-4 text-sm font-semibold"
            style={{
              background: proofType === "age_over_18" ? "var(--primary)" : "var(--bg)",
              color: proofType === "age_over_18" ? "var(--primary-ink)" : "var(--ink)",
              borderColor: "var(--border)",
            }}
          >
            Prove Age ≥ 18
          </button>
          <button
            type="button"
            onClick={() => setProofType("district_owner")}
            className="min-h-[42px] rounded-xl border px-4 text-sm font-semibold"
            style={{
              background: proofType === "district_owner" ? "var(--primary)" : "var(--bg)",
              color: proofType === "district_owner" ? "var(--primary-ink)" : "var(--ink)",
              borderColor: "var(--border)",
            }}
          >
            Prove Plot Ownership in District
          </button>
        </div>

        {proofType === "age_over_18" ? (
          <div>
            <label htmlFor="zk-age" className="mb-1 block text-xs font-semibold">
              Your private age (stays hidden from verifier)
            </label>
            <input id="zk-age" type="number" className="tv-input max-w-xs" value={age} onChange={(e) => setAge(Number(e.target.value))} />
          </div>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="zk-dist" className="mb-1 block text-xs font-semibold">Your private parcel district</label>
              <input id="zk-dist" className="tv-input" value={district} onChange={(e) => setDistrict(e.target.value)} />
            </div>
            <div>
              <label htmlFor="zk-target" className="mb-1 block text-xs font-semibold">District requested by verifier</label>
              <input id="zk-target" className="tv-input" value={targetDistrict} onChange={(e) => setTargetDistrict(e.target.value)} />
            </div>
          </div>
        )}

        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={generate} className="tv-btn-primary">
            <KeyRound className="h-4 w-4" /> Generate Zero-Knowledge Proof
          </button>
          {bundle && (
            <button type="button" onClick={verify} className="tv-btn-secondary">
              <ShieldCheck className="h-4 w-4" /> Verify Publicly
            </button>
          )}
        </div>

        {err && <div className="rounded-xl p-3 text-sm font-semibold" style={{ background: "var(--bad-bg)", color: "var(--bad-ink)" }}>{err}</div>}

        {verifyMsg && (
          <div className="flex items-center justify-between gap-2 rounded-xl p-4 text-sm font-semibold" style={{ background: verifyMsg.valid ? "var(--ok-bg)" : "var(--bad-bg)", color: verifyMsg.valid ? "var(--ok-ink)" : "var(--bad-ink)" }}>
            <span>{verifyMsg.message}</span>
            <StatusBadge status={verifyMsg.valid ? "verified" : "altered"} />
          </div>
        )}

        {bundle && (
          <div className="space-y-2">
            <div className="text-xs font-bold uppercase tracking-wider" style={{ color: "var(--ink-muted)" }}>
              Public Proof Bundle (Private inputs stripped · circuit: eligibility_v1)
            </div>
            <pre className="max-h-64 overflow-auto rounded-xl border p-3 text-[11px]" style={{ background: "var(--bg)", borderColor: "var(--border)" }}>
              {JSON.stringify(bundle, null, 2)}
            </pre>
          </div>
        )}
      </div>
    </div>
  );
}
