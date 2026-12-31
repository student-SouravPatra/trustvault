"use client";

import React, { useEffect, useState } from "react";
import { ShieldAlert, UserPlus, Users } from "lucide-react";
import { apiFetch, getAccessToken } from "@/lib/api";
import { PageHeader, StatusBadge } from "@/components/ui";

interface Guardian {
  id: string;
  label: string;
  contact_masked: string;
  status: string;
}

interface RecoveryReq {
  id: string;
  proposed_device: string;
  threshold: number;
  approvals_count: number;
  execute_after: string;
  status: string;
}

export default function RecoveryPage() {
  const [guardians, setGuardians] = useState<Guardian[]>([]);
  const [reqs, setReqs] = useState<RecoveryReq[]>([]);
  const [label, setLabel] = useState("");
  const [contact, setContact] = useState("");
  const [msg, setMsg] = useState<string | null>(null);

  const load = async () => {
    if (!getAccessToken()) return;
    const data = await apiFetch<{ guardians: Guardian[]; recovery_requests: RecoveryReq[] }>("/users/guardians");
    setGuardians(data.guardians);
    setReqs(data.recovery_requests);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const addGuardian = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/users/guardians", {
      method: "POST",
      body: JSON.stringify({ label, contact }),
    });
    setLabel("");
    setContact("");
    setMsg("Trusted contact added.");
    await load();
  };

  const startRecovery = async () => {
    await apiFetch("/users/recovery/initiate", {
      method: "POST",
      body: JSON.stringify({ proposed_device: "New Android Phone", timelock_hours: 48 }),
    });
    setMsg("Recovery started with 48-hour safety delay. You can cancel anytime.");
    await load();
  };

  const cancelRecovery = async (id: string) => {
    await apiFetch(`/users/recovery/${id}/cancel`, { method: "POST" });
    setMsg("Recovery cancelled safely.");
    await load();
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <PageHeader
        title="Trusted Contacts & Recovery"
        subtitle="Never lose your vault if you lose your phone. No seed phrases — recover with family or a local help center and a 48-hour safety lock."
      />
      {msg && <div className="rounded-xl p-3 text-sm font-semibold" style={{ background: "var(--ok-bg)", color: "var(--ok-ink)" }}>{msg}</div>}

      <form onSubmit={addGuardian} className="tv-card grid gap-3 p-5 sm:grid-cols-3">
        <input required className="tv-input" placeholder="e.g. Sister / JanSeva Desk" value={label} onChange={(e) => setLabel(e.target.value)} />
        <input required className="tv-input" placeholder="+91 98..." value={contact} onChange={(e) => setContact(e.target.value)} />
        <button type="submit" className="tv-btn-primary"><UserPlus className="h-4 w-4" /> Add Contact</button>
      </form>

      <div className="space-y-3">
        <h2 className="flex items-center gap-2 text-lg font-bold"><Users className="h-5 w-5" /> Your Trusted Contacts</h2>
        {guardians.map((g) => (
          <div key={g.id} className="tv-card flex items-center justify-between p-4">
            <div>
              <div className="font-bold">{g.label}</div>
              <div className="text-xs" style={{ color: "var(--ink-muted)" }}>{g.contact_masked}</div>
            </div>
            <StatusBadge status="verified" label="Active Guardian" />
          </div>
        ))}
      </div>

      <div className="tv-card space-y-3 p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 font-bold"><ShieldAlert className="h-4 w-4" style={{ color: "var(--accent)" }} /> Recovery Safety Window (48h Time-Lock)</div>
          <button type="button" onClick={startRecovery} className="tv-btn-secondary text-xs">Simulate Phone Loss</button>
        </div>
        {reqs.map((r) => (
          <div key={r.id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border p-3 text-sm" style={{ background: "var(--bg)", borderColor: "var(--border)" }}>
            <div>
              <div className="font-semibold">{r.proposed_device}</div>
              <div className="text-xs" style={{ color: "var(--ink-muted)" }}>
                Approvals: {r.approvals_count}/{r.threshold} · Status: {r.status}
              </div>
            </div>
            {r.status !== "cancelled" && (
              <button type="button" onClick={() => cancelRecovery(r.id)} className="tv-btn-secondary min-h-[34px] text-xs">Cancel</button>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
