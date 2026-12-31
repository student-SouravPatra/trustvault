export const LOCALES = [
  { code: "en", label: "English", native: "English", speechTag: "en-IN" },
  { code: "hi", label: "Hindi", native: "हिन्दी", speechTag: "hi-IN" },
  { code: "ta", label: "Tamil", native: "தமிழ்", speechTag: "ta-IN" },
  { code: "te", label: "Telugu", native: "తెలుగు", speechTag: "te-IN" },
  { code: "bn", label: "Bengali", native: "বাংলা", speechTag: "bn-IN" },
  { code: "mr", label: "Marathi", native: "मराठी", speechTag: "mr-IN" },
] as const;

export type LocaleCode = (typeof LOCALES)[number]["code"];

export const DEFAULT_LOCALE: LocaleCode = "en";

export function getSpeechTag(code: LocaleCode): string {
  return LOCALES.find((l) => l.code === code)?.speechTag ?? "en-IN";
}
