/**
 * Client-side AES-GCM-256 encryption using the browser Web Crypto API.
 * Plaintext files never leave the user's device; only ciphertext & salted hash are uploaded.
 */

function toBase64(bytes: Uint8Array): string {
  let binary = "";
  for (let i = 0; i < bytes.byteLength; i++) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary);
}

function fromBase64(b64: string): Uint8Array {
  const binary = atob(b64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes;
}

export function toHex(bytes: Uint8Array): string {
  return "0x" + Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

export async function deriveMasterKey(passphrase: string, saltBytes: Uint8Array): Promise<CryptoKey> {
  const enc = new TextEncoder();
  const baseKey = await crypto.subtle.importKey(
    "raw",
    enc.encode(passphrase),
    "PBKDF2",
    false,
    ["deriveKey"]
  );
  return crypto.subtle.deriveKey(
    { name: "PBKDF2", salt: saltBytes as BufferSource, iterations: 100000, hash: "SHA-256" },
    baseKey,
    { name: "AES-GCM", length: 256 },
    true,
    ["wrapKey", "unwrapKey", "encrypt", "decrypt"]
  );
}

export interface EncryptedUploadBundle {
  ciphertextBlob: Blob;
  ivB64: string;
  wrappedDekB64: string;
  saltedHash: string;
  saltHex: string;
}

export async function encryptFileForVault(
  file: File,
  passphrase = "trustvault-local-device-key-v1"
): Promise<EncryptedUploadBundle> {
  const raw = new Uint8Array(await file.arrayBuffer());
  const dek = await crypto.subtle.generateKey({ name: "AES-GCM", length: 256 }, true, ["encrypt", "decrypt"]);
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const encryptedBuf = await crypto.subtle.encrypt({ name: "AES-GCM", iv }, dek, raw);
  const cipherBytes = new Uint8Array(encryptedBuf);

  // Wrap per-document DEK using master key derived from user passphrase/passkey secret
  const wrapSalt = crypto.getRandomValues(new Uint8Array(16));
  const masterKey = await deriveMasterKey(passphrase, wrapSalt);
  const wrappedBuf = await crypto.subtle.wrapKey("raw", dek, masterKey, { name: "AES-GCM", iv });

  // Salted SHA-256 hash of ciphertext for on-chain Merkle anchoring (enables DPDP effective erasure)
  const docSalt = crypto.getRandomValues(new Uint8Array(16));
  const saltHex = Array.from(docSalt, (b) => b.toString(16).padStart(2, "0")).join("");
  const prefix = new TextEncoder().encode(`${saltHex}:`);
  const combined = new Uint8Array(prefix.length + cipherBytes.length);
  combined.set(prefix, 0);
  combined.set(cipherBytes, prefix.length);
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", combined));

  const packedWrap = new Uint8Array(wrapSalt.length + wrappedBuf.byteLength);
  packedWrap.set(wrapSalt, 0);
  packedWrap.set(new Uint8Array(wrappedBuf), wrapSalt.length);

  return {
    ciphertextBlob: new Blob([cipherBytes], { type: "application/octet-stream" }),
    ivB64: toBase64(iv),
    wrappedDekB64: toBase64(packedWrap),
    saltedHash: toHex(digest),
    saltHex,
  };
}

export async function exportSelfCustodyBackup(passphrase: string): Promise<string> {
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const mk = await deriveMasterKey(passphrase, salt);
  const raw = await crypto.subtle.exportKey("raw", mk);
  return JSON.stringify(
    {
      format: "trustvault-key-backup-v1",
      createdAt: new Date().toISOString(),
      saltB64: toBase64(salt),
      keyFingerprint: toHex(new Uint8Array(await crypto.subtle.digest("SHA-256", raw))).slice(0, 18),
    },
    null,
    2
  );
}

export { fromBase64 };
