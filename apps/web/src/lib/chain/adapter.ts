/**
 * TypeScript Chain Abstraction Layer — keeps network selection swappable across the UI.
 */

export interface ChainNetworkMeta {
  id: "local" | "polygon_amoy" | "base_sepolia" | "arbitrum_sepolia";
  label: string;
  chainId: number;
  avgBatchCostInr: number;
  gasless: boolean;
}

export const SUPPORTED_CHAINS: ChainNetworkMeta[] = [
  { id: "local", label: "Local Ledger (Anvil)", chainId: 31337, avgBatchCostInr: 0, gasless: true },
  { id: "polygon_amoy", label: "Polygon Amoy L2", chainId: 80002, avgBatchCostInr: 0.15, gasless: true },
  { id: "base_sepolia", label: "Base Sepolia L2", chainId: 84532, avgBatchCostInr: 0.22, gasless: true },
  { id: "arbitrum_sepolia", label: "Arbitrum Sepolia L2", chainId: 421614, avgBatchCostInr: 0.18, gasless: true },
];

export function getActiveChainMeta(): ChainNetworkMeta {
  const env = process.env.NEXT_PUBLIC_ACTIVE_CHAIN || "local";
  return SUPPORTED_CHAINS.find((c) => c.id === env) ?? SUPPORTED_CHAINS[0];
}
