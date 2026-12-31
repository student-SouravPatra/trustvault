/**
 * Voice helper wrapping Web Speech API (TTS + STT) with locale tags for 6 Indian languages.
 * Swappable to backend Whisper/Piper via /api/v1/voice when deployed.
 */
import { getSpeechTag, type LocaleCode } from "@/i18n/config";

export function speakText(text: string, locale: LocaleCode = "en"): boolean {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) return false;
  try {
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = getSpeechTag(locale);
    utter.rate = 0.94;
    window.speechSynthesis.speak(utter);
    return true;
  } catch {
    return false;
  }
}

export function listenOnce(
  locale: LocaleCode,
  onResult: (transcript: string) => void,
  onError?: (err: string) => void
): boolean {
  if (typeof window === "undefined") return false;
  const SpeechRec =
    (window as unknown as Record<string, unknown>).SpeechRecognition ||
    (window as unknown as Record<string, unknown>).webkitSpeechRecognition;
  if (!SpeechRec) {
    onError?.("Voice input is not supported on this browser.");
    return false;
  }
  try {
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const rec = new (SpeechRec as any)();
    rec.lang = getSpeechTag(locale);
    rec.interimResults = false;
    rec.maxAlternatives = 1;
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    rec.onresult = (event: any) => {
      const text = event.results?.[0]?.[0]?.transcript || "";
      if (text) onResult(text);
    };
    rec.onerror = () => onError?.("Could not hear audio. Please try again.");
    rec.start();
    return true;
  } catch {
    onError?.("Voice input failed to start.");
    return false;
  }
}
