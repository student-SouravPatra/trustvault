"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { CheckCircle2, Fingerprint, Phone, ShieldCheck, Volume2 } from "lucide-react";
import { apiFetch, saveSession } from "@/lib/api";
import { LOCALES, type LocaleCode } from "@/i18n/config";
import { useApp, type AppMode } from "@/lib/app-context";
import { PageHeader } from "@/components/ui";
import { speakText } from "@/lib/voice";

export default function OnboardingPage() {
  const router = useRouter();
  const { locale, setLocale, mode, setMode } = useApp();
  const [phone, setPhone] = useState("+919876500001");
  const [name, setName] = useState("Asha Devi");
  const [otp, setOtp] = useState("");
  const [otpSent, setOtpSent] = useState(false);
  const [devHint, setDevHint] = useState<string | null>(null);
  const [consent, setConsent] = useState(true);
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const requestOtp = async () => {
    setError(null);
    setLoading(true);
    try {
      const res = await apiFetch<{ dev_code_hint?: string }>("/auth/otp/request", {
        method: "POST",
        body: JSON.stringify({ phone, locale }),
      });
      setOtpSent(true);
      setDevHint(res.dev_code_hint || "123456");
      setOtp(res.dev_code_hint || "123456");
      setStatus("OTP sent (mock provider active in dev).");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not send OTP (is backend running?)");
    } finally {
      setLoading(false);
    }
  };

  const verifyOtp = async () => {
    if (!consent) {
      setError("Please confirm consent to continue.");
      return;
    }
    setError(null);
    setLoading(true);
    try {
      const res = await apiFetch<{ access_token: string; refresh_token: string; user: Record<string, unknown> }>(
        "/auth/otp/verify",
        {
          method: "POST",
          body: JSON.stringify({ phone, code: otp || "123456", display_name: name, locale, mode, consent_accepted: true }),
        }
      );
      saveSession(res.access_token, res.refresh_token, res.user);
      setStatus("Signed in! Opening your vault...");
      setTimeout(() => router.push("/vault"), 500);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Invalid OTP");
    } finally {
      setLoading(false);
    }
  };

  const demoPasskey = async () => {
    setError(null);
    setLoading(true);
    try {
      const res = await apiFetch<{ access_token: string; refresh_token: string; user: Record<string, unknown> }>(
        "/auth/passkey/register/verify",
        {
          method: "POST",
          body: JSON.stringify({
            phone,
            credential_id: `webauthn-${phone.replace(/\D/g, "")}`,
            public_key: "demo-cose-public-key",
            label: "Phone Passkey",
          }),
        }
      );
      saveSession(res.access_token, res.refresh_token, res.user);
      router.push("/vault");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Passkey setup failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <PageHeader
        title="Welcome to TrustVault"
        subtitle="Set your language, voice, and sign in without seed phrases or crypto jargon."
      />

      <div className="tv-card space-y-5 p-6">
        <div>
          <label className="mb-2 block text-sm font-bold">1. Choose language</label>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
            {LOCALES.map((loc) => (
              <button
                key={loc.code}
                type="button"
                onClick={() => setLocale(loc.code as LocaleCode)}
                className="min-h-[44px] rounded-xl border px-3 text-sm font-semibold"
                style={{
                  background: locale === loc.code ? "var(--primary)" : "var(--bg)",
                  color: locale === loc.code ? "var(--primary-ink)" : "var(--ink)",
                  borderColor: locale === loc.code ? "var(--primary)" : "var(--border)",
                }}
              >
                {loc.native}
              </button>
            ))}
          </div>
          <button
            type="button"
            onClick={() => speakText("Welcome to TrustVault. Your papers stay safe and private on your phone.", locale)}
            className="mt-3 inline-flex items-center gap-1.5 text-xs font-semibold underline"
            style={{ color: "var(--primary)" }}
          >
            <Volume2 className="h-4 w-4" /> Test voice guidance
          </button>
        </div>

        <div>
          <label className="mb-2 block text-sm font-bold">2. Choose experience mode</label>
          <div className="grid grid-cols-3 gap-2">
            {(["beginner", "intermediate", "pro"] as AppMode[]).map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setMode(m)}
                className="min-h-[44px] rounded-xl border text-sm font-semibold capitalize"
                style={{
                  background: mode === m ? "var(--ok-bg)" : "var(--bg)",
                  color: mode === m ? "var(--ok-ink)" : "var(--ink)",
                  borderColor: mode === m ? "var(--primary)" : "var(--border)",
                }}
              >
                {m}
              </button>
            ))}
          </div>
        </div>

        <div className="space-y-3 border-t pt-4" style={{ borderColor: "var(--border)" }}>
          <div className="text-sm font-bold">3. Sign in with Phone OTP or Passkey</div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="onb-name" className="mb-1 block text-xs font-semibold">Name</label>
              <input id="onb-name" className="tv-input" value={name} onChange={(e) => setName(e.target.value)} />
            </div>
            <div>
              <label htmlFor="onb-phone" className="mb-1 block text-xs font-semibold">Phone number</label>
              <input id="onb-phone" className="tv-input" value={phone} onChange={(e) => setPhone(e.target.value)} />
            </div>
          </div>

          <p className="text-xs" style={{ color: "var(--ink-muted)" }}>
            Seeded demo accounts: <code>+919876500001</code> (Beginner), <code>+919876500002</code> (Intermediate), <code>+919876500003</code> (Pro/NGO). Dev OTP: <code>123456</code>.
          </p>

          <label className="flex items-start gap-2.5 rounded-xl border p-3 text-xs" style={{ borderColor: "var(--border)", background: "var(--bg)" }}>
            <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-0.5 h-4 w-4" />
            <span>
              <strong>DPDP Privacy Consent:</strong> My files are encrypted on my phone before saving. Only unreadable salted fingerprints are sealed on-chain. I can export or erase my data anytime.
            </span>
          </label>

          {otpSent && (
            <div className="space-y-2">
              <label htmlFor="onb-otp" className="block text-xs font-semibold">
                Enter OTP {devHint ? `(Dev hint: ${devHint})` : ""}
              </label>
              <input id="onb-otp" className="tv-input" value={otp} onChange={(e) => setOtp(e.target.value)} placeholder="6-digit code" />
            </div>
          )}

          {status && (
            <div className="flex items-center gap-2 rounded-xl p-3 text-sm font-semibold" style={{ background: "var(--ok-bg)", color: "var(--ok-ink)" }}>
              <CheckCircle2 className="h-4 w-4" /> {status}
            </div>
          )}
          {error && (
            <div className="rounded-xl p-3 text-sm font-semibold" style={{ background: "var(--bad-bg)", color: "var(--bad-ink)" }}>
              {error}
            </div>
          )}

          <div className="flex flex-wrap gap-2">
            {!otpSent ? (
              <button type="button" disabled={loading} onClick={requestOtp} className="tv-btn-primary flex-1">
                <Phone className="h-4 w-4" /> Send OTP
              </button>
            ) : (
              <button type="button" disabled={loading} onClick={verifyOtp} className="tv-btn-primary flex-1">
                <ShieldCheck className="h-4 w-4" /> Verify &amp; Enter Vault
              </button>
            )}
            <button type="button" disabled={loading} onClick={demoPasskey} className="tv-btn-secondary flex-1">
              <Fingerprint className="h-4 w-4" /> Use Passkey
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
