"""Deterministic sorted-pair Keccak-256 Merkle tree matching Solidity MerkleProofLib."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

try:
    from eth_hash.auto import keccak as _keccak_fn

    def keccak256(data: bytes) -> bytes:
        return _keccak_fn(data)

    HASH_ALGORITHM = "keccak256"
except ImportError:  # pragma: no cover - fallback when eth_hash is absent
    def keccak256(data: bytes) -> bytes:
        return hashlib.sha3_256(data).digest()

    HASH_ALGORITHM = "sha3_256_fallback"


def normalize_hex32(hex_str: str) -> bytes:
    clean = hex_str.removeprefix("0x").strip()
    raw = bytes.fromhex(clean)
    if len(raw) != 32:
        return keccak256(raw)
    return raw


def to_hex32(data: bytes) -> str:
    return "0x" + data.hex()


def make_salted_hash(ciphertext_bytes: bytes, salt_hex: str) -> str:
    """Compute SHA-256(salt || ciphertext) so off-chain deletion unlinks on-chain anchors."""
    h = hashlib.sha256()
    h.update(salt_hex.encode("utf-8"))
    h.update(b":")
    h.update(ciphertext_bytes)
    return "0x" + h.hexdigest()


def make_leaf(salted_hash_hex: str) -> str:
    """Leaf hashed into Merkle tree: keccak256(salted_hash_bytes)."""
    return to_hex32(keccak256(normalize_hex32(salted_hash_hex)))


def hash_pair(a: bytes, b: bytes) -> bytes:
    """Sorted-pair hashing matching OpenZeppelin MerkleProof.verify."""
    return keccak256(a + b) if a <= b else keccak256(b + a)


@dataclass
class MerkleBatchResult:
    root: str
    leaves: list[str]
    proofs: dict[str, list[str]]
    algorithm: str = HASH_ALGORITHM


def build_merkle_tree(leaves_hex: list[str]) -> MerkleBatchResult:
    if not leaves_hex:
        raise ValueError("Cannot build Merkle tree with zero leaves")

    normalized = [normalize_hex32(x) for x in leaves_hex]
    levels: list[list[bytes]] = [normalized]

    current = normalized
    while len(current) > 1:
        next_level: list[bytes] = []
        for i in range(0, len(current), 2):
            left = current[i]
            right = current[i + 1] if i + 1 < len(current) else current[i]
            next_level.append(hash_pair(left, right))
        levels.append(next_level)
        current = next_level

    root = to_hex32(levels[-1][0])
    proofs: dict[str, list[str]] = {}
    for idx, leaf_hex in enumerate(leaves_hex):
        proof: list[str] = []
        cursor = idx
        for level in levels[:-1]:
            if cursor % 2 == 0:
                sibling_idx = cursor + 1 if cursor + 1 < len(level) else cursor
            else:
                sibling_idx = cursor - 1
            if len(level) > 1:
                proof.append(to_hex32(level[sibling_idx]))
            cursor //= 2
        proofs[leaf_hex] = proof

    return MerkleBatchResult(root=root, leaves=leaves_hex, proofs=proofs)


def verify_merkle_proof(leaf_hex: str, proof_hex: list[str], root_hex: str) -> bool:
    computed = normalize_hex32(leaf_hex)
    for sibling in proof_hex:
        computed = hash_pair(computed, normalize_hex32(sibling))
    return to_hex32(computed).lower() == root_hex.lower()
