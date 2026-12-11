"""Dataset hygiene: MinHash/LSH deduplication, n-gram leakage quarantine, and hash-chained ablation record.

Extracted and adapted to Python 3 stdlib from:
- dataforge-align/src/dataforge_align/io_utils.py
- dataforge-align/src/dataforge_align/dedup.py
- dataforge-align/src/dataforge_align/leakage.py
- dataforge-align/src/dataforge_align/ledger.py
"""

from __future__ import annotations

import hashlib
import json
import random
import re
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

_WHITESPACE_RE = re.compile(r"\s+")
_TOKEN_RE = re.compile(r"[a-z0-9_]+")
_MERSENNE_PRIME = (1 << 61) - 1
GENESIS_HASH = "GENESIS"


# ---------------------------------------------------------------------------
# Canonical text & hashing helpers
# ---------------------------------------------------------------------------


def normalize_text(text: str) -> str:
    """Lowercase and collapse whitespace for deterministic comparisons."""
    return _WHITESPACE_RE.sub(" ", text.strip().lower())


def tokenize(text: str) -> list[str]:
    """Extract lowercase alphanumeric/underscore word tokens."""
    return _TOKEN_RE.findall(text.lower())


def record_text(record: dict[str, Any]) -> str:
    """Build a canonical text representation for SFT or preference records."""
    prompt = str(record.get("prompt", "")).strip()
    if "chosen" in record or "rejected" in record:
        chosen = str(record.get("chosen", "")).strip()
        rejected = str(record.get("rejected", "")).strip()
        return f"{prompt}\n{chosen}\n{rejected}".strip()
    completion = str(record.get("completion", record.get("response", ""))).strip()
    return f"{prompt}\n{completion}".strip()


def record_prompt_and_target(record: dict[str, Any]) -> str:
    """Return prompt + primary target (chosen for DPO, completion for SFT)."""
    prompt = str(record.get("prompt", "")).strip()
    target = str(
        record.get("chosen", record.get("completion", record.get("response", "")))
    ).strip()
    return f"{prompt}\n{target}".strip()


def sha256_text(text: str) -> str:
    """Compute hex SHA-256 digest of a UTF-8 string."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_records(records: Iterable[dict[str, Any]]) -> str:
    """Compute deterministic SHA-256 over a sequence of JSON-serializable records."""
    hasher = hashlib.sha256()
    for rec in records:
        canonical = json.dumps(rec, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        hasher.update(canonical.encode("utf-8"))
        hasher.update(b"\n")
    return hasher.hexdigest()


# ---------------------------------------------------------------------------
# Exact SHA-256 + MinHash & Banded LSH Deduplication
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class DedupConfig:
    """Configuration for exact SHA-256 and MinHash + LSH deduplication."""

    shingle_size: int = 3
    num_perm: int = 64
    lsh_bands: int = 16
    jaccard_threshold: float = 0.78
    seed: int = 42

    def __post_init__(self) -> None:
        if self.shingle_size < 1:
            raise ValueError("shingle_size must be >= 1")
        if self.num_perm < 4:
            raise ValueError("num_perm must be >= 4")
        if self.lsh_bands < 1 or self.num_perm % self.lsh_bands != 0:
            raise ValueError("num_perm must be evenly divisible by lsh_bands")
        if not (0.0 < self.jaccard_threshold <= 1.0):
            raise ValueError("jaccard_threshold must be in (0, 1]")


@dataclass(slots=True)
class DuplicateMatch:
    """A single detected exact or near-duplicate record."""

    duplicate_id: str
    kept_id: str
    match_type: str  # "exact_sha256" | "minhash_lsh"
    jaccard: float


@dataclass(slots=True)
class DedupResult:
    """Summary and outputs of exact + MinHash/LSH deduplication."""

    total_records: int
    unique_records: int
    exact_duplicates_removed: int
    near_duplicates_removed: int
    duplicate_rate: float
    matches: list[DuplicateMatch] = field(default_factory=list)
    kept_records: list[dict[str, Any]] = field(default_factory=list)
    removed_ids: list[str] = field(default_factory=list)

    def to_summary_dict(self) -> dict[str, Any]:
        return {
            "total_records": self.total_records,
            "unique_records": self.unique_records,
            "exact_duplicates_removed": self.exact_duplicates_removed,
            "near_duplicates_removed": self.near_duplicates_removed,
            "duplicate_rate": round(self.duplicate_rate, 6),
            "removed_ids": list(self.removed_ids),
            "matches": [asdict(m) for m in self.matches],
        }


def build_shingles(text: str, k: int = 3) -> set[str]:
    """Generate k-word shingles from normalized text; falls back to full text for short inputs."""
    tokens = tokenize(text)
    if not tokens:
        return set()
    if len(tokens) < k:
        return {" ".join(tokens)}
    return {" ".join(tokens[i : i + k]) for i in range(len(tokens) - k + 1)}


def jaccard_similarity(a: set[str], b: set[str]) -> float:
    """Compute exact Jaccard similarity between two shingle sets."""
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    union_len = len(a | b)
    return len(a & b) / union_len if union_len else 0.0


def _shingle_hash64(shingle: str) -> int:
    digest = hashlib.blake2b(shingle.encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(digest, "big") % _MERSENNE_PRIME


class MinHashLSH:
    """Deterministic pure-stdlib MinHash signature generator and banded LSH index."""

    def __init__(self, config: DedupConfig | None = None) -> None:
        self.config = config or DedupConfig()
        rng = random.Random(self.config.seed)
        self._a = [rng.randint(1, _MERSENNE_PRIME - 1) for _ in range(self.config.num_perm)]
        self._b = [rng.randint(0, _MERSENNE_PRIME - 1) for _ in range(self.config.num_perm)]
        self._rows_per_band = self.config.num_perm // self.config.lsh_bands
        self._buckets: list[dict[tuple[int, ...], list[int]]] = [
            defaultdict(list) for _ in range(self.config.lsh_bands)
        ]

    def signature(self, shingles: set[str]) -> list[int]:
        """Compute MinHash signature vector of length num_perm."""
        if not shingles:
            return [_MERSENNE_PRIME] * self.config.num_perm
        hashed = [_shingle_hash64(s) for s in shingles]
        p = _MERSENNE_PRIME
        return [
            min((ai * x + bi) % p for x in hashed)
            for ai, bi in zip(self._a, self._b)
        ]

    def query_and_insert(self, doc_idx: int, sig: list[int]) -> set[int]:
        """Return candidate indices sharing at least one LSH band bucket, then insert doc_idx."""
        candidates: set[int] = set()
        r = self._rows_per_band
        for band_idx in range(self.config.lsh_bands):
            start = band_idx * r
            band_key = tuple(sig[start : start + r])
            bucket = self._buckets[band_idx][band_key]
            if bucket:
                candidates.update(bucket)
            bucket.append(doc_idx)
        return candidates


def deduplicate_records(
    records: list[dict[str, Any]],
    config: DedupConfig | None = None,
) -> DedupResult:
    """Remove exact SHA-256 duplicates first, then MinHash + LSH near-duplicates."""
    cfg = config or DedupConfig()
    seen_sha: dict[str, str] = {}
    lsh = MinHashLSH(cfg)

    kept_records: list[dict[str, Any]] = []
    kept_ids: list[str] = []
    kept_shingles: list[set[str]] = []
    matches: list[DuplicateMatch] = []
    removed_ids: list[str] = []
    exact_removed = 0
    near_removed = 0

    for idx, rec in enumerate(records):
        rec_id = str(rec.get("id", f"row_{idx:04d}"))
        norm = normalize_text(record_text(rec))
        digest = sha256_text(norm)

        if digest in seen_sha:
            exact_removed += 1
            removed_ids.append(rec_id)
            matches.append(
                DuplicateMatch(
                    duplicate_id=rec_id,
                    kept_id=seen_sha[digest],
                    match_type="exact_sha256",
                    jaccard=1.0,
                )
            )
            continue

        shingles = build_shingles(norm, k=cfg.shingle_size)
        sig = lsh.signature(shingles)
        candidates = lsh.query_and_insert(len(kept_records), sig)

        best_match_idx: int | None = None
        best_jaccard = 0.0
        for cand_idx in candidates:
            if cand_idx >= len(kept_shingles):
                continue
            sim = jaccard_similarity(shingles, kept_shingles[cand_idx])
            if sim >= cfg.jaccard_threshold and sim > best_jaccard:
                best_jaccard = sim
                best_match_idx = cand_idx

        if best_match_idx is not None:
            near_removed += 1
            removed_ids.append(rec_id)
            matches.append(
                DuplicateMatch(
                    duplicate_id=rec_id,
                    kept_id=kept_ids[best_match_idx],
                    match_type="minhash_lsh",
                    jaccard=round(best_jaccard, 4),
                )
            )
            continue

        seen_sha[digest] = rec_id
        kept_records.append(rec)
        kept_ids.append(rec_id)
        kept_shingles.append(shingles)

    total = len(records)
    dup_rate = (exact_removed + near_removed) / total if total else 0.0
    return DedupResult(
        total_records=total,
        unique_records=len(kept_records),
        exact_duplicates_removed=exact_removed,
        near_duplicates_removed=near_removed,
        duplicate_rate=dup_rate,
        matches=matches,
        kept_records=kept_records,
        removed_ids=removed_ids,
    )


# ---------------------------------------------------------------------------
# Benchmark Leakage Quarantine (Exact + N-gram 8/13 + Fuzzy Jaccard)
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class LeakageConfig:
    """Configuration for train/eval decontamination checks."""

    ngram_sizes: tuple[int, ...] = (8, 13)
    fuzzy_shingle_size: int = 3
    jaccard_threshold: float = 0.55


@dataclass(slots=True)
class QuarantineFinding:
    """Single contamination finding linking a training record to a locked holdout record."""

    train_id: str
    holdout_id: str
    match_type: str  # "exact" | "ngram_13" | "ngram_8" | "fuzzy_jaccard"
    score: float
    evidence: str


@dataclass(slots=True)
class QuarantineReport:
    """Structured contamination & quarantine report."""

    train_records_checked: int
    holdout_records_indexed: int
    contaminated_count: int
    leakage_rate: float
    counts_by_type: dict[str, int] = field(default_factory=dict)
    findings: list[QuarantineFinding] = field(default_factory=list)
    clean_records: list[dict[str, Any]] = field(default_factory=list)
    quarantined_records: list[dict[str, Any]] = field(default_factory=list)

    def to_summary_dict(self) -> dict[str, Any]:
        return {
            "train_records_checked": self.train_records_checked,
            "holdout_records_indexed": self.holdout_records_indexed,
            "contaminated_count": self.contaminated_count,
            "leakage_rate": round(self.leakage_rate, 6),
            "counts_by_type": dict(self.counts_by_type),
            "quarantined_ids": [str(r.get("id", "")) for r in self.quarantined_records],
            "findings": [asdict(f) for f in self.findings],
        }


def _extract_ngrams(tokens: list[str], n: int) -> set[str]:
    if len(tokens) < n:
        return set()
    return {" ".join(tokens[i : i + n]) for i in range(len(tokens) - n + 1)}


def audit_leakage(
    train_records: list[dict[str, Any]],
    holdout_records: list[dict[str, Any]],
    config: LeakageConfig | None = None,
) -> QuarantineReport:
    """Detect exact, n-gram (e.g. 8-gram / 13-gram), and fuzzy Jaccard train/eval leakage."""
    cfg = config or LeakageConfig()
    sorted_ngrams = sorted(set(cfg.ngram_sizes), reverse=True)

    holdout_exact: dict[str, str] = {}
    holdout_prompt_exact: dict[str, str] = {}
    holdout_ngram_index: dict[int, dict[str, str]] = {n: {} for n in sorted_ngrams}
    holdout_shingles: list[tuple[str, set[str]]] = []

    for idx, hrec in enumerate(holdout_records):
        hid = str(hrec.get("id", f"holdout_{idx:04d}"))
        full_norm = normalize_text(record_prompt_and_target(hrec))
        prompt_norm = normalize_text(str(hrec.get("prompt", "")))

        holdout_exact[sha256_text(full_norm)] = hid
        if prompt_norm:
            holdout_prompt_exact[sha256_text(prompt_norm)] = hid

        tokens = tokenize(full_norm)
        for n in sorted_ngrams:
            for gram in _extract_ngrams(tokens, n):
                holdout_ngram_index[n].setdefault(gram, hid)

        holdout_shingles.append((hid, build_shingles(full_norm, k=cfg.fuzzy_shingle_size)))

    findings: list[QuarantineFinding] = []
    clean_records: list[dict[str, Any]] = []
    quarantined_records: list[dict[str, Any]] = []
    counts_by_type: dict[str, int] = defaultdict(int)

    for idx, trec in enumerate(train_records):
        tid = str(trec.get("id", f"train_{idx:04d}"))
        full_norm = normalize_text(record_prompt_and_target(trec))
        prompt_norm = normalize_text(str(trec.get("prompt", "")))

        finding: QuarantineFinding | None = None

        full_hash = sha256_text(full_norm)
        prompt_hash = sha256_text(prompt_norm) if prompt_norm else ""
        if full_hash in holdout_exact:
            finding = QuarantineFinding(
                train_id=tid,
                holdout_id=holdout_exact[full_hash],
                match_type="exact",
                score=1.0,
                evidence="Exact SHA-256 match on normalized prompt + target",
            )
        elif prompt_hash and prompt_hash in holdout_prompt_exact:
            finding = QuarantineFinding(
                train_id=tid,
                holdout_id=holdout_prompt_exact[prompt_hash],
                match_type="exact",
                score=1.0,
                evidence="Exact SHA-256 match on normalized prompt",
            )

        if finding is None:
            tokens = tokenize(full_norm)
            for n in sorted_ngrams:
                grams = _extract_ngrams(tokens, n)
                overlap = grams.intersection(holdout_ngram_index[n].keys())
                if overlap:
                    sample_gram = sorted(overlap)[0]
                    hid = holdout_ngram_index[n][sample_gram]
                    finding = QuarantineFinding(
                        train_id=tid,
                        holdout_id=hid,
                        match_type=f"ngram_{n}",
                        score=round(len(overlap) / max(len(grams), 1), 4),
                        evidence=f"Matched {len(overlap)} {n}-gram(s), e.g. '{sample_gram}'",
                    )
                    break

        if finding is None:
            t_shingles = build_shingles(full_norm, k=cfg.fuzzy_shingle_size)
            best_hid = ""
            best_sim = 0.0
            for hid, h_shingles in holdout_shingles:
                sim = jaccard_similarity(t_shingles, h_shingles)
                if sim > best_sim:
                    best_sim = sim
                    best_hid = hid
            if best_sim >= cfg.jaccard_threshold:
                finding = QuarantineFinding(
                    train_id=tid,
                    holdout_id=best_hid,
                    match_type="fuzzy_jaccard",
                    score=round(best_sim, 4),
                    evidence=(
                        f"{cfg.fuzzy_shingle_size}-shingle Jaccard similarity "
                        f"{best_sim:.3f} >= {cfg.jaccard_threshold:.2f}"
                    ),
                )

        if finding is not None:
            findings.append(finding)
            quarantined_records.append(trec)
            counts_by_type[finding.match_type] += 1
        else:
            clean_records.append(trec)

    total = len(train_records)
    leakage_rate = len(quarantined_records) / total if total else 0.0
    return QuarantineReport(
        train_records_checked=total,
        holdout_records_indexed=len(holdout_records),
        contaminated_count=len(quarantined_records),
        leakage_rate=leakage_rate,
        counts_by_type=dict(counts_by_type),
        findings=findings,
        clean_records=clean_records,
        quarantined_records=quarantined_records,
    )


# ---------------------------------------------------------------------------
# Hash-Chained Ablation Record / Ledger
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class LedgerEntry:
    """Single immutable experiment record in the hash-chained ablation ledger."""

    entry_id: str
    timestamp_utc: str
    run_mode: str
    dataset_sha256: str
    cleaned_dataset_sha256: str
    holdout_sha256: str
    hyperparameters: dict[str, Any]
    duplicate_rate: float
    leakage_rate: float
    uncleaned_holdout_win_rate: float
    cleaned_holdout_win_rate: float
    win_rate_delta: float
    kl_divergence: float
    best_beta: float
    prev_hash: str
    entry_hash: str = ""

    def payload_without_hash(self) -> dict[str, Any]:
        data = asdict(self)
        data.pop("entry_hash", None)
        return data

    def compute_hash(self) -> str:
        canonical = json.dumps(
            self.payload_without_hash(),
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class AblationLedger:
    """Append-only SHA-256 hash-chained ablation record (in-memory or JSON file backed)."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path is not None else None
        self._memory_entries: list[dict[str, Any]] = []

    def load_entries(self) -> list[dict[str, Any]]:
        if self.path is None:
            return [dict(e) for e in self._memory_entries]
        if not self.path.exists():
            return []
        with self.path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, list):
            raise ValueError(f"Ledger at {self.path} must be a JSON array.")
        return data

    def append_entry(
        self,
        *,
        run_mode: str,
        dataset_sha256: str,
        cleaned_dataset_sha256: str,
        holdout_sha256: str,
        hyperparameters: dict[str, Any],
        duplicate_rate: float,
        leakage_rate: float,
        uncleaned_holdout_win_rate: float,
        cleaned_holdout_win_rate: float,
        win_rate_delta: float,
        kl_divergence: float,
        best_beta: float,
    ) -> LedgerEntry:
        entries = self.load_entries()
        prev_hash = entries[-1]["entry_hash"] if entries else GENESIS_HASH
        entry_num = len(entries) + 1
        entry = LedgerEntry(
            entry_id=f"exp_{entry_num:04d}",
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            run_mode=run_mode,
            dataset_sha256=dataset_sha256,
            cleaned_dataset_sha256=cleaned_dataset_sha256,
            holdout_sha256=holdout_sha256,
            hyperparameters=hyperparameters,
            duplicate_rate=round(duplicate_rate, 6),
            leakage_rate=round(leakage_rate, 6),
            uncleaned_holdout_win_rate=round(uncleaned_holdout_win_rate, 4),
            cleaned_holdout_win_rate=round(cleaned_holdout_win_rate, 4),
            win_rate_delta=round(win_rate_delta, 4),
            kl_divergence=round(kl_divergence, 6),
            best_beta=best_beta,
            prev_hash=prev_hash,
        )
        entry.entry_hash = entry.compute_hash()
        entries.append(asdict(entry))

        if self.path is None:
            self._memory_entries = entries
        else:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("w", encoding="utf-8") as fh:
                json.dump(entries, fh, indent=2, ensure_ascii=False)
                fh.write("\n")
        return entry

    def verify(self) -> tuple[bool, list[str]]:
        """Verify prev_hash linkage and SHA-256 digest of every entry in the ledger."""
        entries = self.load_entries()
        errors: list[str] = []
        expected_prev = GENESIS_HASH

        for idx, raw in enumerate(entries):
            actual_prev = raw.get("prev_hash")
            if actual_prev != expected_prev:
                errors.append(
                    f"Entry {idx} ({raw.get('entry_id', '?')}): prev_hash mismatch "
                    f"(expected {expected_prev[:12]}..., got {str(actual_prev)[:12]}...)"
                )

            payload = {k: v for k, v in raw.items() if k != "entry_hash"}
            canonical = json.dumps(
                payload,
                sort_keys=True,
                ensure_ascii=False,
                separators=(",", ":"),
            )
            recomputed = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            stored = raw.get("entry_hash", "")
            if recomputed != stored:
                errors.append(
                    f"Entry {idx} ({raw.get('entry_id', '?')}): entry_hash tamper detected "
                    f"(recomputed {recomputed[:12]}..., stored {str(stored)[:12]}...)"
                )
            expected_prev = stored

        return (len(errors) == 0), errors


AblationRecord = LedgerEntry
