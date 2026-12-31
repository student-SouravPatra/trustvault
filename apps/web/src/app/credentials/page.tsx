"use client";

import React, { useEffect, useState } from "react";
import { Award, ShieldCheck } from "lucide-react";
import { apiFetch, getAccessToken } from "@/lib/api";
import { PageHeader, StatusBadge } from "@/components/ui";
import { shortHash } from "@/lib/utils";

interface Issuer {
  id: string;
  name: string;
  category: string;
  did: string;
  allowlisted: boolean;
}

interface Cred {
  id: string;
  credential_type: string;
  issuer_name: string;
  vc_hash: string;
  status: string;
}

export default function CredentialsPage() {
  const [issuers, setIssuers] = useState<Issuer[]>([]);
  const [creds, setCreds] = useState<Cred[]>([]);
  const [selectedIssuer, setSelectedIssuer] = useState("");
  const [ctype, setCtype] = useState("Education");
  const [msg, setMsg] = useState<string | null>(null);

  const load = async () => {
    try {
      const iss = await apiFetch<Issuer[]>("/credentials/issuers");
      setIssuers(iss);
      if (iss[0] && !selectedIssuer) setSelectedIssuer(iss[0].id);
    } catch {
      // ignore
    }
    if (getAccessToken()) {
      try {
        setCreds(await apiFetch<Cred[]>("/credentials/"));
      } catch {
        // ignore
      }
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const issueDemo = async () => {
    if (!selectedIssuer) return;
    try {
      await apiFetch("/credentials/issue", {
        method: "POST",
        body: JSON.stringify({ issuer_id: selectedIssuer, credential_type: ctype }),
      });
      setMsg(`Signed W3C ${ctype} Verifiable Credential issued to your did:key!`);
      await load();
    } catch (e) {
      setMsg(e instanceof Error ? e.message : "Sign in on Onboarding first.");
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Verifiable Credentials (W3C DID)"
        subtitle="Portable, Ed25519-signed education, employment, and income proofs issued by trusted banks, colleges, and employers."
      />
      {msg && (
        <div className="rounded-xl p-3 text-sm font-semibold" style={{ background: "var(--ok-bg)", color: "var(--ok-ink)" }}>{msg}</div>
      )}

      <div className="tv-card space-y-4 p-5">
        <div className="flex items-center gap-2 font-bold"><Award className="h-4 w-4" style={{ color: "var(--primary)" }} /> Request a signed credential (demo)</div>
        <div className="grid gap-3 sm:grid-cols-3">
          <select className="tv-input" value={selectedIssuer} onChange={(e) => setSelectedIssuer(e.target.value)} aria-label="Issuer">
            {issuers.map((i) => <option key={i.id} value={i.id}>{i.name} ({i.category})</option>)}
          </select>
          <select className="tv-input" value={ctype} onChange={(e) => setCtype(e.target.value)} aria-label="Credential type">
            <option value="Education">Education Degree</option>
            <option value="Employment">Employment Proof</option>
            <option value="Income">Income Band Proof</option>
          </select>
          <button type="button" onClick={issueDemo} className="tv-btn-primary">Issue Proof</button>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="space-y-3">
          <h2 className="text-lg font-bold">My Proofs</h2>
          {creds.length === 0 ? (
            <div className="tv-card p-6 text-sm" style={{ color: "var(--ink-muted)" }}>Sign in and request a proof above to see W3C Verifiable Credentials here.</div>
          ) : creds.map((c) => (
            <div key={c.id} className="tv-card flex items-center justify-between gap-2 p-4">
              <div>
                <div className="font-bold">{c.credential_type} Credential</div>
                <div className="text-xs" style={{ color: "var(--ink-muted)" }}>{c.issuer_name} · {shortHash(c.vc_hash)}</div>
              </div>
              <StatusBadge status={c.status === "revoked" ? "revoked" : "verified"} />
            </div>
          ))}
        </div>

        <div className="space-y-3">
          <h2 className="text-lg font-bold">Allowlisted Issuer Registry</h2>
          {issuers.map((iss) => (
            <div key={iss.id} className="tv-card flex items-start justify-between gap-2 p-4">
              <div className="space-y-1">
                <div className="flex items-center gap-1.5 font-bold">
                  <ShieldCheck className="h-4 w-4" style={{ color: "var(--primary)" }} />
                  {iss.name}
                </div>
                <div className="text-xs capitalize" style={{ color: "var(--ink-muted)" }}>{iss.category}</div>
                <code className="block break-all text-[11px]" style={{ color: "var(--ink-muted)" }}>{iss.did}</code>
              </div>
              <StatusBadge status={iss.allowlisted ? "verified" : "revoked"} label={iss.allowlisted ? "Trusted" : "Blocked"} />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
