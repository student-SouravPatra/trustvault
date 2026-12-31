"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, ShieldCheck } from "lucide-react";
import { API_BASE } from "@/lib/api";
import { SkeletonCard, StatusBadge } from "@/components/ui";
import { shortHash } from "@/lib/utils";

interface VerifyResult {
  status: "authentic" | "altered" | "revoked" | "check_this";
  label: string;
  message: string;
  salted_hash: string;
  category?: string;
  title_hint?: string;
  anchored?: boolean;
  merkle_verified?: boolean | null;
  chain_name?: string;
  tx_hash?: string;
  block_number?: number;
  anchored_at?: string;
}

export default function VerifyHashPage() {
  const params = useParams<{ hash: string }>();
  const hash = decodeURIComponent(params.hash || "");
  const [data, setData] = useState<VerifyResult | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(`${API_BASE}/verify/${encodeURIComponent(hash)}`)
      .then((r) => r.json())
      .then((d) => setData(d))
      .catch(() =>
        setData({
          status: "altered",
          label: "Verification offline",
          message: "Could not reach verification server. Please retry when online.",
          salted_hash: hash,
        })
      )
      .finally(() => setLoading(false));
  }, [hash]);

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <Link href="/verify" className="inline-flex items-center gap-1.5 text-sm font-semibold hover:underline">
        <ArrowLeft className="h-4 w-4" /> Verify another record
      </Link>

      {loading || !data ? (
        <SkeletonCard lines={4} />
      ) : (
        <div className="tv-card space-y-5 p-6">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-xl font-bold">
              <ShieldCheck className="h-6 w-6" style={{ color: "var(--primary)" }} />
              Verification Result
            </div>
            <StatusBadge status={data.status} label={data.label} />
          </div>

          <p className="text-base">{data.message}</p>

          <dl className="grid gap-3 rounded-2xl border p-4 text-sm sm:grid-cols-2" style={{ background: "var(--bg)", borderColor: "var(--border)" }}>
            <div>
              <dt className="text-xs" style={{ color: "var(--ink-muted)" }}>Fingerprint</dt>
              <dd className="font-mono font-semibold">{shortHash(data.salted_hash)}</dd>
            </div>
            {data.category && (
              <div>
                <dt className="text-xs" style={{ color: "var(--ink-muted)" }}>Category</dt>
                <dd className="font-semibold capitalize">{data.category}</dd>
              </div>
            )}
            {data.chain_name && (
              <div>
                <dt className="text-xs" style={{ color: "var(--ink-muted)" }}>Ledger</dt>
                <dd className="font-semibold">{data.chain_name}</dd>
              </div>
            )}
            {data.merkle_verified !== undefined && data.merkle_verified !== null && (
              <div>
                <dt className="text-xs" style={{ color: "var(--ink-muted)" }}>Merkle Proof</dt>
                <dd className="font-semibold">{data.merkle_verified ? "Valid" : "Not matched"}</dd>
              </div>
            )}
            {data.tx_hash && (
              <div className="sm:col-span-2">
                <dt className="text-xs" style={{ color: "var(--ink-muted)" }}>Batch Receipt</dt>
                <dd className="font-mono text-xs break-all">{data.tx_hash}</dd>
              </div>
            )}
          </dl>
        </div>
      )}
    </div>
  );
}
