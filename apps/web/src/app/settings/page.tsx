"use client";

import React, { useState } from "react";
import { Download, KeyRound, Trash2 } from "lucide-react";
import { apiFetch, clearSession } from "@/lib/api";
import { exportSelfCustodyBackup } from "@/lib/crypto";
import { useApp, type FontScale } from "@/lib/app-context";
import { PageHeader } from "@/components/ui";

export default function SettingsPage() {
  const {
    theme,
    toggleTheme,
    highContrast,
    toggleHighContrast,
    lowDataMode,
    toggleLowDataMode,
    fontScale,
    setFontScale,
  } = useApp();
  const [msg, setMsg] = useState<string | null>(null);
  const [backupJson, setBackupJson] = useState<string | null>(null);

  const exportKeys = async () => {
    const out = await exportSelfCustodyBackup("trustvault-user-export-passphrase");
    setBackupJson(out);
    setMsg("Encrypted self-custody key fingerprint generated locally.");
  };

  const exportDpdp = async () => {
    try {
      const data = await apiFetch("/users/me/export");
      setBackupJson(JSON.stringify(data, null, 2));
      setMsg("DPDP Act 2023 data portability export ready.");
    } catch (e) {
      setMsg(e instanceof Error ? e.message : "Sign in first to export server metadata.");
    }
  };

  const eraseAccount = async () => {
    try {
      await apiFetch("/users/me", { method: "DELETE" });
      clearSession();
      setMsg("All off-chain ciphertext and salts erased (effective erasure under DPDP Act).");
    } catch (e) {
      setMsg(e instanceof Error ? e.message : "Sign in first.");
    }
  };

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <PageHeader
        title="Accessibility, Privacy & Keys"
        subtitle="Tune readability, low-data mode, DPDP data rights, and Pro self-custody key backup."
      />
      {msg && <div className="rounded-xl p-3 text-sm font-semibold" style={{ background: "var(--ok-bg)", color: "var(--ok-ink)" }}>{msg}</div>}

      <div className="tv-card space-y-4 p-6">
        <h2 className="text-lg font-bold">Accessibility &amp; Data Savings</h2>
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={toggleTheme} className="tv-btn-secondary text-sm">
            Theme: {theme}
          </button>
          <button type="button" onClick={toggleHighContrast} className="tv-btn-secondary text-sm">
            High Contrast: {highContrast ? "ON" : "OFF"}
          </button>
          <button type="button" onClick={toggleLowDataMode} className="tv-btn-secondary text-sm">
            Low-Data Mode: {lowDataMode ? "ON" : "OFF"}
          </button>
        </div>
        <div>
          <span className="mb-2 block text-xs font-bold">Font Size (WCAG readable scaling)</span>
          <div className="flex gap-2">
            {(["100", "115", "130"] as FontScale[]).map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => setFontScale(s)}
                className="min-h-[40px] rounded-xl border px-4 text-sm font-semibold"
                style={{
                  background: fontScale === s ? "var(--primary)" : "var(--bg)",
                  color: fontScale === s ? "var(--primary-ink)" : "var(--ink)",
                  borderColor: "var(--border)",
                }}
              >
                {s}%
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="tv-card space-y-4 p-6">
        <h2 className="text-lg font-bold">Privacy Rights (India DPDP Act 2023) &amp; Pro Keys</h2>
        <p className="text-xs" style={{ color: "var(--ink-muted)" }}>
          Only salted hashes of encrypted files ever reach the ledger. Deleting off-chain ciphertext and per-document salts makes historical hashes irreversibly unlinkable (effective erasure).
        </p>
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={exportDpdp} className="tv-btn-secondary text-sm">
            <Download className="h-4 w-4" /> Export My Data
          </button>
          <button type="button" onClick={exportKeys} className="tv-btn-secondary text-sm">
            <KeyRound className="h-4 w-4" /> Export Key Backup (Pro)
          </button>
          <button type="button" onClick={eraseAccount} className="tv-btn-secondary text-sm" style={{ color: "var(--bad-ink)" }}>
            <Trash2 className="h-4 w-4" /> Erase My Account
          </button>
        </div>
        {backupJson && (
          <pre className="max-h-56 overflow-auto rounded-xl border p-3 text-[11px]" style={{ background: "var(--bg)", borderColor: "var(--border)" }}>
            {backupJson}
          </pre>
        )}
      </div>
    </div>
  );
}
