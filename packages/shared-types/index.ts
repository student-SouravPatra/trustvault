/**
 * Shared TrustVault domain types (kept in sync with apps/api Pydantic schemas).
 */

export type UserMode = "beginner" | "intermediate" | "pro";
export type UserRole =
  | "user"
  | "family_member"
  | "notary"
  | "issuer"
  | "verifier"
  | "ngo_admin"
  | "admin";

export type VerificationStatus = "authentic" | "altered" | "revoked" | "check_this";
export type AnchorStatus = "queued_offline" | "queued" | "anchored" | "revoked";
export type AgreementTemplate = "rent" | "farm_lease" | "freelance" | "small_loan" | "cooperative";

export interface PublicVerifyResponse {
  status: VerificationStatus;
  badge: "green" | "amber" | "red";
  label: string;
  salted_hash: string;
  message: string;
  category?: string;
  anchored?: boolean;
  merkle_verified?: boolean | null;
  chain_name?: string | null;
  tx_hash?: string | null;
  block_number?: number | null;
  anchored_at?: string | null;
}

export interface SupportedNetwork {
  id: "local" | "polygon_amoy" | "base_sepolia" | "arbitrum_sepolia";
  name: string;
  chainId: number;
  gaslessPaymaster: boolean;
}
