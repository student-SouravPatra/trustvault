"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  Lock,
  QrCode,
  RefreshCw,
  Share2,
  ShieldCheck,
  Trash2,
  Upload,
} from "lucide-react";
import { apiFetch, API_BASE, getAccessToken } from "@/lib/api";
import { encryptFileForVault } from "@/lib/crypto";
import { offlineDb, queueOfflineRecord, type OfflineVaultItem } from "@/lib/db";
import { useApp } from "@/lib/app-context";
import { PageHeader, SkeletonCard, StatusBadge } from "@/components/ui";
import { shortHash } from "@/lib/utils";

interface VaultDoc {
  id: string;
  title: string;
  category: string;
  salted_hash: string;
  anchor_status: string;
  forgery_status: "verified" | "check_this" | "altered";
  forgery_reasons: string[];
  forgery_score: number;
  review_status: string;
  created_at: string;
}

export default function VaultPage() {
  const { mode, t, online } = useApp();
  const [docs, setDocs] = useState<VaultDoc[]>([]);
  const [offlineItems, setOfflineItems] = useState<OfflineVaultItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("property");
  const [hintText, setHintText] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [qrDoc, setQrDoc] = useState<VaultDoc | null>(null);
  const [authed, setAuthed] = useState(false);

  const loadAll = async () => {
    setLoading(true);
    const hasToken = Boolean(getAccessToken());
    setAuthed(hasToken);
    if (offlineDb) {
      const local = await offlineDb.vaultItems.toArray();
      setOfflineItems(local.filter((i) => !i.synced));
    }
    if (hasToken && navigator.onLine) {
      try {
        const res = await apiFetch<{ items: VaultDoc[] }>("/vault/documents");
        setDocs(res.items || []);
      } catch {
        // Fallback silently to cached view
      }
    }
    setLoading(false);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;
    setBusy(true);
    setMessage(null);
    const clientRecordId = `cli-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;

    try {
      let saltedHash = `0x${Array.from(crypto.getRandomValues(new Uint8Array(32)), (b) => b.toString(16).padStart(2, "0")).join("")}`;
      let ivB64 = "";
      let wrappedDekB64 = "";
      let cipherBlob: Blob = new Blob([new TextEncoder().encode(title)], { type: "application/octet-stream" });

      if (file) {
        const bundle = await encryptFileForVault(file);
        saltedHash = bundle.saltedHash;
        ivB64 = bundle.ivB64;
        wrappedDekB64 = bundle.wrappedDekB64;
        cipherBlob = bundle.ciphertextBlob;
      }

      if (!online || !getAccessToken()) {
        await queueOfflineRecord({
          id: clientRecordId,
          clientRecordId,
          title,
          category,
          saltedHash,
          fileSizeBytes: file?.size ?? 0,
          anchorStatus: "queued_offline",
          forgeryStatus: "verified",
          createdAt: new Date().toISOString(),
        });
        setMessage(t.savedLocally);
        setTitle("");
        setFile(null);
        await loadAll();
        return;
      }

      const fd = new FormData();
      fd.append("title", title);
      fd.append("category", category);
      fd.append("client_record_id", clientRecordId);
      fd.append("hint_text", hintText);
      fd.append("salted_hash_override", saltedHash);
      if (ivB64) fd.append("iv_b64", ivB64);
      if (wrappedDekB64) fd.append("wrapped_dek_b64", wrappedDekB64);
      fd.append("ciphertext", cipherBlob, `${file?.name || "record"}.enc`);
      if (file && file.type.startsWith("image/")) {
        fd.append("preview_image", file);
      }

      await apiFetch("/vault/documents", { method: "POST", body: fd });
      setMessage("Encrypted on your phone & saved! Queued for the next ledger seal.");
      setTitle("");
      setHintText("");
      setFile(null);
      await loadAll();
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Could not save document");
    } finally {
      setBusy(false);
    }
  };

  const handleSyncOffline = async () => {
    if (!offlineDb || !getAccessToken()) return;
    setBusy(true);
    try {
      const queue = await offlineDb.syncQueue.toArray();
      if (queue.length > 0) {
        await apiFetch("/sync/push", {
          method: "POST",
          body: JSON.stringify({
            mutations: queue.map((q) => ({
              client_record_id: q.clientRecordId,
              entity: q.entity,
              payload: q.payload,
            })),
          }),
        });
        await offlineDb.syncQueue.clear();
        for (const item of await offlineDb.vaultItems.toArray()) {
          await offlineDb.vaultItems.update(item.id, { synced: true });
        }
        setMessage(`Synced ${queue.length} offline record(s).`);
        await loadAll();
      }
    } finally {
      setBusy(false);
    }
  };

  const handleAnchorBatch = async () => {
    setBusy(true);
    try {
      const res = await apiFetch<{ anchored_count: number }>("/anchor/batch", { method: "POST" });
      setMessage(`Sealed ${res.anchored_count} record(s) in a Merkle batch!`);
      await loadAll();
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Batch anchor failed");
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async (id: string) => {
    await apiFetch(`/vault/documents/${id}`, { method: "DELETE" });
    setMessage("Document ciphertext and salt erased (DPDP effective erasure).");
    await loadAll();
  };

  const handleAppeal = async (id: string) => {
    await apiFetch(`/vault/documents/${id}/appeal`, {
      method: "POST",
      body: JSON.stringify({ reason: "This is an original photo scanned in low light. Please review." }),
    });
    setMessage("Appeal submitted for human review.");
    await loadAll();
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="My Encrypted Vault"
        subtitle="Files are locked with AES-GCM encryption on your phone before upload. Zero personal data goes on-chain."
        action={
          !authed ? (
            <Link href="/onboarding" className="tv-btn-primary text-sm">
              Sign in to sync
            </Link>
          ) : (
            <div className="flex gap-2">
              {offlineItems.length > 0 && (
                <button type="button" onClick={handleSyncOffline} disabled={busy} className="tv-btn-secondary text-sm">
                  <RefreshCw className="h-4 w-4" /> Sync ({offlineItems.length})
                </button>
              )}
              <button type="button" onClick={handleAnchorBatch} disabled={busy} className="tv-btn-secondary text-sm">
                <ShieldCheck className="h-4 w-4" /> Seal Batch Now
              </button>
            </div>
          )
        }
      />

      {/* Beginner mode big 3-action strip */}
      {mode === "beginner" && (
        <div className="grid grid-cols-3 gap-3">
          <a href="#save-form" className="tv-card flex min-h-[110px] flex-col items-center justify-center gap-2 p-4 text-center font-bold transition hover:opacity-90" style={{ background: "var(--ok-bg)", color: "var(--ok-ink)" }}>
            <Upload className="h-8 w-8" />
            <span>{t.save}</span>
          </a>
          <Link href="/zk" className="tv-card flex min-h-[110px] flex-col items-center justify-center gap-2 p-4 text-center font-bold transition hover:opacity-90">
            <Share2 className="h-8 w-8" style={{ color: "var(--primary)" }} />
            <span>{t.shareProof}</span>
          </Link>
          <Link href="/verify" className="tv-card flex min-h-[110px] flex-col items-center justify-center gap-2 p-4 text-center font-bold transition hover:opacity-90">
            <ShieldCheck className="h-8 w-8" style={{ color: "var(--accent)" }} />
            <span>{t.verify}</span>
          </Link>
        </div>
      )}

      {message && (
        <div role="status" className="rounded-2xl border px-4 py-3 text-sm font-semibold" style={{ background: "var(--ok-bg)", color: "var(--ok-ink)", borderColor: "var(--primary)" }}>
          {message}
        </div>
      )}

      {/* Upload & encrypt form */}
      <form id="save-form" onSubmit={handleSave} className="tv-card space-y-4 p-5">
        <div className="flex items-center gap-2 font-bold">
          <Lock className="h-4 w-4" style={{ color: "var(--primary)" }} />
          Save a new paper (encrypts locally in browser)
        </div>
        <div className="grid gap-3 sm:grid-cols-3">
          <input
            aria-label="Document title"
            required
            placeholder="e.g. Home Rent Agreement 2026"
            className="tv-input sm:col-span-2"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
          <select aria-label="Category" className="tv-input" value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="property">Land / Property</option>
            <option value="identity">Identity Card</option>
            <option value="agreement">Rent / Agreement</option>
            <option value="certificate">Degree / Certificate</option>
            <option value="finance">Income / Receipt</option>
          </select>
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          <input
            aria-label="Choose file"
            type="file"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            className="tv-input py-2 text-xs"
          />
          <input
            aria-label="Optional text note for OCR extraction"
            placeholder="Optional OCR text hint (e.g. Rs. 12,000 District: Pune)"
            className="tv-input"
            value={hintText}
            onChange={(e) => setHintText(e.target.value)}
          />
        </div>
        <button type="submit" disabled={busy} className="tv-btn-primary">
          <Upload className="h-4 w-4" />
          {busy ? "Encrypting & Saving..." : online && authed ? "Encrypt & Save Securely" : "Save Offline (Sync Later)"}
        </button>
      </form>

      {/* Offline queued items */}
      {offlineItems.length > 0 && (
        <div className="space-y-2">
          <h2 className="text-sm font-bold uppercase tracking-wider" style={{ color: "var(--warn-ink)" }}>
            Saved on this phone (waiting to sync)
          </h2>
          {offlineItems.map((item) => (
            <div key={item.id} className="tv-card flex items-center justify-between gap-3 p-4">
              <div>
                <div className="font-semibold">{item.title}</div>
                <div className="text-xs font-mono" style={{ color: "var(--ink-muted)" }}>{shortHash(item.saltedHash)}</div>
              </div>
              <StatusBadge status="queued" label="Offline queued" />
            </div>
          ))}
        </div>
      )}

      {/* Vault list */}
      {loading ? (
        <div className="grid gap-3 sm:grid-cols-2">
          <SkeletonCard />
          <SkeletonCard />
        </div>
      ) : docs.length === 0 ? (
        <div className="tv-card p-8 text-center text-sm" style={{ color: "var(--ink-muted)" }}>
          {authed
            ? "No documents saved yet. Use the form above to lock your first paper."
            : "Sign in on the Onboarding page to view your synced vault, or save records offline right now!"}
        </div>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2">
          {docs.map((doc) => (
            <article key={doc.id} className="tv-card flex flex-col justify-between gap-3 p-5">
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="font-bold">{doc.title}</h3>
                    <div className="text-xs capitalize" style={{ color: "var(--ink-muted)" }}>
                      {doc.category} · {shortHash(doc.salted_hash)}
                    </div>
                  </div>
                  <StatusBadge status={doc.forgery_status} />
                </div>

                {doc.forgery_status !== "verified" && doc.forgery_reasons?.length > 0 && (
                  <div className="rounded-xl p-2.5 text-xs" style={{ background: "var(--warn-bg)", color: "var(--warn-ink)" }}>
                    <AlertTriangle className="mr-1 inline h-3.5 w-3.5" />
                    {doc.forgery_reasons[0]}
                  </div>
                )}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 border-t pt-3" style={{ borderColor: "var(--border)" }}>
                <StatusBadge
                  status={doc.anchor_status === "anchored" ? "anchored" : "queued"}
                  label={doc.anchor_status === "anchored" ? "Sealed on ledger" : "Saved · Queued"}
                />
                <div className="flex items-center gap-1.5">
                  <button type="button" onClick={() => setQrDoc(doc)} className="tv-btn-secondary min-h-[36px] px-2.5 text-xs">
                    <QrCode className="h-3.5 w-3.5" /> QR
                  </button>
                  <Link href={`/verify/${doc.salted_hash}`} className="tv-btn-secondary min-h-[36px] px-2.5 text-xs">
                    Verify
                  </Link>
                  {doc.forgery_status !== "verified" && (
                    <button type="button" onClick={() => handleAppeal(doc.id)} className="tv-btn-secondary min-h-[36px] px-2.5 text-xs">
                      Appeal
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => handleDelete(doc.id)}
                    aria-label={`Erase ${doc.title}`}
                    className="inline-flex h-9 w-9 items-center justify-center rounded-xl border"
                    style={{ borderColor: "var(--border)", color: "var(--bad-ink)" }}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}

      {/* QR Share Modal */}
      {qrDoc && (
        <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="tv-card max-w-sm space-y-4 p-6 text-center">
            <h3 className="text-lg font-bold">Share One-Tap Verify QR</h3>
            <p className="text-xs" style={{ color: "var(--ink-muted)" }}>{qrDoc.title}</p>
            <img
              src={`${API_BASE}/verify/qr/${qrDoc.salted_hash}`}
              alt="Verification QR Code"
              className="mx-auto h-48 w-48 rounded-xl border bg-white p-2"
            />
            <code className="block break-all rounded-lg p-2 text-[11px]" style={{ background: "var(--bg-subtle)" }}>
              {qrDoc.salted_hash}
            </code>
            <button type="button" onClick={() => setQrDoc(null)} className="tv-btn-primary w-full">
              Close
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
