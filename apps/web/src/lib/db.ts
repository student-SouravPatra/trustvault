import Dexie, { type EntityTable } from "dexie";

export interface OfflineVaultItem {
  id: string;
  clientRecordId: string;
  title: string;
  category: string;
  saltedHash: string;
  fileSizeBytes: number;
  anchorStatus: "queued_offline" | "queued" | "anchored" | "revoked";
  forgeryStatus: "verified" | "check_this" | "altered";
  createdAt: string;
  synced: boolean;
}

export interface SyncQueueMutation {
  id?: number;
  clientRecordId: string;
  entity: "document";
  payload: Record<string, unknown>;
  createdAt: string;
}

class TrustVaultDB extends Dexie {
  vaultItems!: EntityTable<OfflineVaultItem, "id">;
  syncQueue!: EntityTable<SyncQueueMutation, "id">;

  constructor() {
    super("TrustVaultOfflineDB");
    this.version(1).stores({
      vaultItems: "id, clientRecordId, category, anchorStatus, synced, createdAt",
      syncQueue: "++id, clientRecordId, entity, createdAt",
    });
  }
}

export const offlineDb = typeof window !== "undefined" ? new TrustVaultDB() : null;

export async function queueOfflineRecord(item: Omit<OfflineVaultItem, "synced">) {
  if (!offlineDb) return;
  await offlineDb.vaultItems.put({ ...item, synced: false });
  await offlineDb.syncQueue.add({
    clientRecordId: item.clientRecordId,
    entity: "document",
    payload: {
      title: item.title,
      category: item.category,
      salted_hash: item.saltedHash,
      file_size_bytes: item.fileSizeBytes,
    },
    createdAt: item.createdAt,
  });
}

export async function getPendingSyncCount(): Promise<number> {
  if (!offlineDb) return 0;
  return offlineDb.syncQueue.count();
}
