"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { Search, ShieldCheck } from "lucide-react";
import { PageHeader } from "@/components/ui";

export default function VerifySearchPage() {
  const router = useRouter();
  const [hash, setHash] = useState("");

  const onSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!hash.trim()) return;
    router.push(`/verify/${encodeURIComponent(hash.trim())}`);
  };

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <PageHeader
        title="Verify Any Record"
        subtitle="Check if a document, certificate, or agreement is genuine, altered, or revoked — no login required."
      />
      <form onSubmit={onSubmit} className="tv-card space-y-4 p-6">
        <label htmlFor="verify-hash-input" className="block text-sm font-bold">
          Paste document fingerprint (hash) or scan QR link
        </label>
        <input
          id="verify-hash-input"
          className="tv-input font-mono text-sm"
          placeholder="0x..."
          value={hash}
          onChange={(e) => setHash(e.target.value)}
        />
        <button type="submit" className="tv-btn-primary w-full">
          <Search className="h-4 w-4" /> Verify Now
        </button>
      </form>
      <div className="tv-card flex items-start gap-3 p-5 text-sm" style={{ background: "var(--ok-bg)", color: "var(--ok-ink)" }}>
        <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0" />
        <div>
          <strong>Privacy protected:</strong> Verification checks only the mathematical fingerprint anchored in TrustVault. No personal address, photo, or private content is ever shown to the verifier.
        </div>
      </div>
    </div>
  );
}
