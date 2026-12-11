"""Hybrid RAG engine: SQLite FTS5 BM25 + dense RRF retrieval, span-level citation verifier, and calibrated abstention.

Extracted and adapted to Python 3 stdlib from:
- vericite-rag/src/vericite_rag/models.py
- vericite-rag/src/vericite_rag/chunker.py
- vericite-rag/src/vericite_rag/embeddings.py
- vericite-rag/src/vericite_rag/index.py
- vericite-rag/src/vericite_rag/verifier.py
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import re
import sqlite3
import struct
import time
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ABSTAINED_TEXT = "ABSTAINED: insufficient grounded evidence"

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
_SENTENCE_BOUNDARY_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9`\"'(\[])")
_FTS_TOKEN_RE = re.compile(r"[A-Za-z0-9_]+")
_QUOTED_PHRASE_RE = re.compile(r'"([^"]{2,80})"')
_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9_.-]*[a-z0-9]|[a-z0-9]")
_CITATION_TAG_RE = re.compile(r"\s*\[\d+\]\s*")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9`\"'])")
_MARKDOWN_HEADING_LINE_RE = re.compile(r"^\s*#{1,6}\s+.*$")
_BULLET_PREFIX_RE = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+")
_NUM_CODE_RE = re.compile(r"\b(?:[a-z]*\d+[a-z0-9._-]*|\d+(?:\.\d+)?%?)\b", re.IGNORECASE)

STOPWORDS: frozenset[str] = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "been", "being", "by",
        "can", "could", "did", "do", "does", "for", "from", "had", "has",
        "have", "how", "if", "in", "into", "is", "it", "its", "may", "might",
        "more", "most", "no", "not", "of", "on", "or", "other", "our", "out",
        "over", "should", "so", "such", "than", "that", "the", "their", "them",
        "then", "there", "these", "they", "this", "those", "through", "to",
        "under", "up", "use", "used", "using", "was", "we", "were", "what",
        "when", "where", "which", "while", "who", "why", "will", "with",
        "within", "without", "would",
    }
)

_CONCEPT_MAP: dict[str, tuple[str, ...]] = {
    "hallucination": ("misinformation", "fabricat", "grounded", "abstention"),
    "hallucinate": ("misinformation", "fabricat", "grounded"),
    "fragmentation": ("waste", "contiguous", "pagedattention", "paging"),
    "waste": ("fragmentation", "memory", "kv"),
    "replay": ("idempotent", "0-rtt", "early", "anti-replay"),
    "throttling": ("cpu", "cfs", "limit", "quota"),
    "oom": ("oomkill", "oomkilled", "137", "memory", "limit"),
    "oomkilled": ("oom", "137", "memory", "limit"),
    "wraparound": ("xid", "datfrozenxid", "freeze", "autovacuum"),
    "durability": ("wal", "write-ahead", "fsync", "checkpoint"),
    "caching": ("etag", "if-none-match", "304", "conditional"),
    "interception": ("pkce", "code_verifier", "code_challenge", "s256"),
    "sampling": ("head-based", "tail-based", "trace", "collector"),
    "sram": ("hbm", "tiling", "flashattention", "io-aware"),
    "bandwidth": ("decode", "memory-bandwidth-bound", "hbm", "gqa"),
    "abstain": ("abstention", "unanswerable", "insufficient", "grounded"),
    "poisoning": ("llm04", "backdoor", "provenance", "corpus"),
    "injection": ("llm01", "untrusted", "indirect", "prompt"),
    "pfs": ("forward", "secrecy", "ecdhe", "ephemeral"),
    "rrf": ("reciprocal", "rank", "fusion", "60"),
    "negative": ("bm25", "fts5", "rank", "sign"),
}


def compute_sha256(text: str) -> str:
    """Return the lowercase hex SHA-256 digest of UTF-8 encoded text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def simple_stem(token: str) -> str:
    """Lightweight deterministic suffix stemmer."""
    if len(token) <= 4:
        return token
    for suffix in (
        "ation", "ition", "ments", "ment", "ness", "ings", "ing",
        "ies", "ied", "ers", "ed", "es", "s",
    ):
        if token.endswith(suffix) and len(token) - len(suffix) >= 3:
            if suffix in ("ies", "ied"):
                return token[:-3] + "y"
            return token[: -len(suffix)]
    return token


def tokenize(text: str, drop_stopwords: bool = True) -> list[str]:
    """Extract normalized alphanumeric tokens."""
    raw = _TOKEN_RE.findall(text.lower())
    if drop_stopwords:
        return [t for t in raw if t not in STOPWORDS and len(t) > 1]
    return [t for t in raw if len(t) > 1]


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def _l2_normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vec))
    if norm > 1e-12:
        inv = 1.0 / norm
        return [x * inv for x in vec]
    return vec


def _pack_floats(vec: list[float]) -> bytes:
    return struct.pack(f"<{len(vec)}f", *vec)


def _unpack_floats(blob: bytes) -> list[float]:
    count = len(blob) // 4
    return list(struct.unpack(f"<{count}f", blob))


# ---------------------------------------------------------------------------
# Data models (stdlib dataclasses)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SpanProvenance:
    """Exact byte/character provenance for a text span inside a source document."""

    doc_id: str
    section: str
    start_char: int
    end_char: int
    sha256: str


@dataclass(frozen=True)
class Chunk:
    """A single indexed chunk with exact character offsets and SHA-256 checksum."""

    chunk_id: str
    doc_id: str
    title: str
    section: str
    start_char: int
    end_char: int
    sha256: str
    text: str

    def provenance(self) -> SpanProvenance:
        return SpanProvenance(
            doc_id=self.doc_id,
            section=self.section,
            start_char=self.start_char,
            end_char=self.end_char,
            sha256=self.sha256,
        )


@dataclass
class RetrievedChunk:
    """A retrieved chunk annotated with lexical, dense, RRF, and rerank scores."""

    chunk: Chunk
    lexical_rank: int | None = None
    dense_rank: int | None = None
    bm25_score: float = 0.0
    dense_score: float = 0.0
    rrf_score: float = 0.0
    rerank_score: float = 0.0
    query_coverage: float = 0.0


@dataclass
class ClaimVerification:
    """Verification result aligning one atomic answer claim to a verified source span."""

    claim: str
    supported: bool
    support_score: float
    citation_index: int | None = None
    chunk_id: str | None = None
    provenance: SpanProvenance | None = None
    evidence_excerpt: str = ""
    lexical_overlap: float = 0.0
    semantic_score: float = 0.0


@dataclass
class QueryResponse:
    """Grounded RAG response containing answer, abstention status, provenance, and trace."""

    query: str
    answer: str
    abstained: bool
    abstention_reason: str | None = None
    confidence: float = 0.0
    citation_precision: float = 0.0
    claims: list[ClaimVerification] = field(default_factory=list)
    retrieved: list[RetrievedChunk] = field(default_factory=list)
    latency_ms: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# Heading-aware chunker
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class _SectionSpan:
    section: str
    start_char: int
    end_char: int


class HeadingChunker:
    """Splits markdown documents along heading hierarchy with exact character offsets."""

    def __init__(self, max_chars: int = 800, overlap_chars: int = 120) -> None:
        if max_chars < 120:
            raise ValueError("max_chars must be >= 120")
        if overlap_chars < 0 or overlap_chars >= max_chars:
            raise ValueError("overlap_chars must satisfy 0 <= overlap_chars < max_chars")
        self.max_chars = max_chars
        self.overlap_chars = overlap_chars

    def extract_title(self, content: str, fallback: str) -> str:
        for line in content.splitlines():
            match = _HEADING_RE.match(line)
            if match and len(match.group(1)) == 1:
                return match.group(2).strip()
        return fallback

    def _parse_sections(self, content: str, default_section: str) -> list[_SectionSpan]:
        lines = content.splitlines(keepends=True)
        heading_stack: list[tuple[int, str]] = []
        sections: list[_SectionSpan] = []

        cursor = 0
        current_start: int | None = None
        current_section = default_section

        for line in lines:
            line_len = len(line)
            stripped = line.rstrip("\r\n")
            match = _HEADING_RE.match(stripped)
            if match:
                if current_start is not None and cursor > current_start:
                    sections.append(_SectionSpan(current_section, current_start, cursor))
                level = len(match.group(1))
                heading_text = match.group(2).strip()
                while heading_stack and heading_stack[-1][0] >= level:
                    heading_stack.pop()
                heading_stack.append((level, heading_text))
                current_section = " > ".join(h for _, h in heading_stack)
                current_start = cursor
            else:
                if current_start is None and stripped.strip():
                    current_start = cursor
            cursor += line_len

        if current_start is not None and cursor > current_start:
            sections.append(_SectionSpan(current_section, current_start, cursor))

        if not sections and content.strip():
            sections.append(_SectionSpan(default_section, 0, len(content)))

        return sections

    def _trim_span(self, content: str, start: int, end: int) -> tuple[int, int]:
        while start < end and content[start].isspace():
            start += 1
        while end > start and content[end - 1].isspace():
            end -= 1
        return start, end

    def _split_section_windows(
        self, content: str, sec_start: int, sec_end: int
    ) -> list[tuple[int, int]]:
        s, e = self._trim_span(content, sec_start, sec_end)
        if s >= e:
            return []
        if e - s <= self.max_chars:
            return [(s, e)]

        sub = content[s:e]
        para_breaks = [s + m.start() for m in re.finditer(r"\n\s*\n", sub)]
        sent_breaks = [s + m.start() for m in _SENTENCE_BOUNDARY_RE.finditer(sub)]
        candidates = sorted(set(para_breaks + sent_breaks + [e]))

        windows: list[tuple[int, int]] = []
        win_start = s
        while win_start < e:
            target_end = min(win_start + self.max_chars, e)
            if target_end >= e:
                ws, we = self._trim_span(content, win_start, e)
                if ws < we:
                    windows.append((ws, we))
                break

            best_split = None
            for cand in candidates:
                if win_start + (self.max_chars // 3) <= cand <= target_end:
                    best_split = cand
            if best_split is None:
                space_idx = content.rfind(" ", win_start + (self.max_chars // 3), target_end)
                best_split = space_idx if space_idx != -1 else target_end

            ws, we = self._trim_span(content, win_start, best_split)
            if ws < we:
                windows.append((ws, we))

            if best_split >= e:
                break

            next_start = max(ws + 1, we - self.overlap_chars)
            if next_start < e and not content[next_start - 1].isspace():
                ws_pos = content.find(" ", next_start, min(next_start + 40, e))
                if ws_pos != -1:
                    next_start = ws_pos + 1
            if next_start <= win_start:
                next_start = best_split
            win_start = next_start

        return windows

    def chunk_document(
        self,
        doc_id: str,
        content: str,
        title: str | None = None,
    ) -> list[Chunk]:
        resolved_title = title or self.extract_title(content, fallback=doc_id)
        sections = self._parse_sections(content, default_section=resolved_title)

        chunks: list[Chunk] = []
        seq = 0
        for sec in sections:
            windows = self._split_section_windows(content, sec.start_char, sec.end_char)
            for start_char, end_char in windows:
                chunk_text = content[start_char:end_char]
                lines = [ln.strip() for ln in chunk_text.splitlines() if ln.strip()]
                if len(lines) == 1 and _HEADING_RE.match(lines[0]):
                    continue
                digest = compute_sha256(chunk_text)
                chunk_id = f"{doc_id}::c{seq:03d}::{digest[:8]}"
                chunks.append(
                    Chunk(
                        chunk_id=chunk_id,
                        doc_id=doc_id,
                        title=resolved_title,
                        section=sec.section,
                        start_char=start_char,
                        end_char=end_char,
                        sha256=digest,
                        text=chunk_text,
                    )
                )
                seq += 1

        if not chunks and content.strip():
            s, e = self._trim_span(content, 0, len(content))
            chunk_text = content[s:e]
            digest = compute_sha256(chunk_text)
            chunks.append(
                Chunk(
                    chunk_id=f"{doc_id}::c000::{digest[:8]}",
                    doc_id=doc_id,
                    title=resolved_title,
                    section=resolved_title,
                    start_char=s,
                    end_char=e,
                    sha256=digest,
                    text=chunk_text,
                )
            )

        return chunks


# ---------------------------------------------------------------------------
# Pure-stdlib Dense Hybrid Embedder (Signed Feature Hashing + TF-IDF Power SVD)
# ---------------------------------------------------------------------------


def _sparse_power_svd(
    rows: list[dict[int, float]],
    num_cols: int,
    k: int,
    *,
    iters: int = 10,
    seed: int = 42,
) -> list[list[float]]:
    """Deterministic pure-Python top-k right singular vectors via deflated power iteration."""
    if not rows or num_cols == 0 or k <= 0:
        return []
    rng = random.Random(seed)
    target_k = min(k, len(rows), num_cols)
    components: list[list[float]] = []

    for _ in range(target_k):
        v = [rng.gauss(0.0, 1.0) for _ in range(num_cols)]
        # Orthogonalize against prior components
        for comp in components:
            proj = _dot(v, comp)
            if proj != 0.0:
                v = [vi - proj * ci for vi, ci in zip(v, comp)]
        v = _l2_normalize(v)
        if math.sqrt(sum(x * x for x in v)) <= 1e-12:
            break

        for _ in range(iters):
            # u = M @ v
            u = [sum(val * v[col] for col, val in row.items()) for row in rows]
            # v_next = M^T @ u
            v_next = [0.0] * num_cols
            for u_i, row in zip(u, rows):
                if u_i == 0.0:
                    continue
                for col, val in row.items():
                    v_next[col] += u_i * val
            # Orthogonalize against prior components (deflation)
            for comp in components:
                proj = _dot(v_next, comp)
                if proj != 0.0:
                    v_next = [vi - proj * ci for vi, ci in zip(v_next, comp)]
            norm = math.sqrt(sum(x * x for x in v_next))
            if norm <= 1e-12:
                v = []
                break
            inv = 1.0 / norm
            v = [x * inv for x in v_next]

        if not v:
            break
        components.append(v)

    return components


class LocalHybridEmbedder:
    """Zero-dependency dense embedder combining signed feature hashing + corpus TF-IDF/SVD."""

    def __init__(self, hash_dim: int = 256, svd_dim: int = 32) -> None:
        self.hash_dim = hash_dim
        self.svd_dim = svd_dim
        self.vocab: dict[str, int] = {}
        self.idf: list[float] = []
        self.svd_components: list[list[float]] = []
        self.name = f"local-stdlib-tfidf-svd-hash-{hash_dim}+{svd_dim}"

    @property
    def dim(self) -> int:
        return self.hash_dim + len(self.svd_components)

    def _extract_features(self, text: str) -> Counter[str]:
        tokens = tokenize(text, drop_stopwords=True)
        stems = [simple_stem(t) for t in tokens]
        feats: Counter[str] = Counter()

        for tok, st in zip(tokens, stems):
            feats[f"w:{tok}"] += 1.0
            if st != tok:
                feats[f"s:{st}"] += 0.85
            if tok in _CONCEPT_MAP:
                for syn in _CONCEPT_MAP[tok]:
                    feats[f"c:{syn}"] += 0.55
            if st in _CONCEPT_MAP:
                for syn in _CONCEPT_MAP[st]:
                    feats[f"c:{syn}"] += 0.45

        for i in range(len(stems) - 1):
            feats[f"bg:{stems[i]}_{stems[i + 1]}"] += 0.7

        compact = " ".join(tokens)
        if len(compact) >= 4:
            for i in range(0, min(len(compact) - 3, 600), 2):
                gram = compact[i : i + 4]
                if " " not in gram:
                    feats[f"g4:{gram}"] += 0.25

        return feats

    def _hash_vector(self, feats: Counter[str]) -> list[float]:
        vec = [0.0] * self.hash_dim
        for feat, count in feats.items():
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            val = int.from_bytes(digest, "little")
            bucket = val % self.hash_dim
            sign = 1.0 if ((val >> 8) & 1) == 0 else -1.0
            weight = 1.0 + math.log1p(count)
            vec[bucket] += sign * weight
        return _l2_normalize(vec)

    def _tfidf_sparse(self, text: str) -> dict[int, float]:
        if not self.vocab:
            return {}
        tokens = tokenize(text, drop_stopwords=True)
        stems = [simple_stem(t) for t in tokens]
        counts: Counter[str] = Counter(stems)
        for t in tokens:
            if t in _CONCEPT_MAP:
                for syn in _CONCEPT_MAP[t]:
                    counts[simple_stem(syn)] += 0.35

        weights: dict[int, float] = {}
        sq_sum = 0.0
        for term, cnt in counts.items():
            idx = self.vocab.get(term)
            if idx is not None and cnt > 0:
                w = (1.0 + math.log(cnt)) * self.idf[idx]
                weights[idx] = w
                sq_sum += w * w
        if sq_sum > 1e-24:
            inv = 1.0 / math.sqrt(sq_sum)
            for idx in weights:
                weights[idx] *= inv
        return weights

    def fit(self, texts: list[str]) -> None:
        if not texts:
            self.vocab = {}
            self.idf = []
            self.svd_components = []
            return

        doc_freq: Counter[str] = Counter()
        doc_terms: list[Counter[str]] = []
        for text in texts:
            tokens = tokenize(text, drop_stopwords=True)
            stems = [simple_stem(t) for t in tokens]
            counts = Counter(stems)
            doc_terms.append(counts)
            for term in counts:
                doc_freq[term] += 1

        n_docs = len(texts)
        sorted_terms = sorted(doc_freq.items(), key=lambda kv: (-kv[1], kv[0]))[:1024]
        self.vocab = {term: idx for idx, (term, _) in enumerate(sorted_terms)}
        self.idf = [
            math.log((1.0 + n_docs) / (1.0 + doc_freq[term])) + 1.0
            for term, _ in sorted_terms
        ]

        if len(self.vocab) >= 2 and n_docs >= 2:
            sparse_rows: list[dict[int, float]] = []
            for counts in doc_terms:
                row: dict[int, float] = {}
                sq = 0.0
                for term, cnt in counts.items():
                    col = self.vocab.get(term)
                    if col is not None and cnt > 0:
                        val = (1.0 + math.log(cnt)) * self.idf[col]
                        row[col] = val
                        sq += val * val
                if sq > 1e-24:
                    inv = 1.0 / math.sqrt(sq)
                    for col in row:
                        row[col] *= inv
                sparse_rows.append(row)
            self.svd_components = _sparse_power_svd(
                sparse_rows, len(self.vocab), self.svd_dim
            )
        else:
            self.svd_components = []

    def _embed_one(self, text: str) -> list[float]:
        h_vec = self._hash_vector(self._extract_features(text))
        if self.svd_components and self.vocab:
            tfidf = self._tfidf_sparse(text)
            svd_vec = [
                sum(comp[col] * val for col, val in tfidf.items())
                for comp in self.svd_components
            ]
            svd_vec = _l2_normalize(svd_vec)
            combined = [0.65 * x for x in h_vec] + [0.76 * x for x in svd_vec]
        else:
            combined = h_vec
        return _l2_normalize(combined)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed_one(text)

    def to_state(self) -> dict[str, Any]:
        return {
            "type": "local",
            "hash_dim": self.hash_dim,
            "svd_dim": self.svd_dim,
            "vocab": self.vocab,
            "idf": self.idf,
            "svd_data": self.svd_components,
        }

    @classmethod
    def from_state(cls, state: dict[str, Any]) -> LocalHybridEmbedder:
        inst = cls(
            hash_dim=int(state.get("hash_dim", 256)),
            svd_dim=int(state.get("svd_dim", 32)),
        )
        inst.vocab = {str(k): int(v) for k, v in state.get("vocab", {}).items()}
        inst.idf = [float(x) for x in state.get("idf", [])]
        inst.svd_components = [[float(x) for x in row] for row in state.get("svd_data", [])]
        return inst


# ---------------------------------------------------------------------------
# SQLite FTS5 BM25 + Dense Cosine + RRF Hybrid Index
# ---------------------------------------------------------------------------


def sanitize_fts5_query(query: str) -> str:
    """Convert raw user query text into a safe SQLite FTS5 MATCH expression."""
    phrases = [m.group(1).strip() for m in _QUOTED_PHRASE_RE.finditer(query)]
    tokens = tokenize(query, drop_stopwords=True)
    if not tokens:
        tokens = [t.lower() for t in _FTS_TOKEN_RE.findall(query) if len(t) > 1]

    terms: list[str] = []
    seen: set[str] = set()
    for phrase in phrases:
        clean_words = _FTS_TOKEN_RE.findall(phrase)
        if clean_words:
            expr = '"' + " ".join(clean_words) + '"'
            if expr not in seen:
                terms.append(expr)
                seen.add(expr)

    for tok in tokens:
        parts = _FTS_TOKEN_RE.findall(tok)
        if len(parts) > 1:
            phrase_expr = '"' + " ".join(parts) + '"'
            if phrase_expr not in seen:
                terms.append(phrase_expr)
                seen.add(phrase_expr)
        for part in parts:
            if len(part) >= 2:
                qpart = f'"{part}"'
                if qpart not in seen:
                    terms.append(qpart)
                    seen.add(qpart)

    return " OR ".join(terms[:24])


class HybridIndex:
    """SQLite-backed Hybrid RAG index with FTS5 BM25, dense vectors, RRF, and reranking."""

    def __init__(
        self,
        db_path: str | Path = ":memory:",
        max_chars: int = 800,
        overlap_chars: int = 120,
    ) -> None:
        self.db_path = str(db_path)
        self.chunker = HeadingChunker(max_chars=max_chars, overlap_chars=overlap_chars)
        self.embedder = LocalHybridEmbedder()

        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

        self._chunk_ids: list[str] = []
        self._chunks_by_id: dict[str, Chunk] = {}
        self._vectors: list[list[float]] = []
        self._load_state_from_db()

    def close(self) -> None:
        self.conn.close()

    def _init_schema(self) -> None:
        cur = self.conn.cursor()
        cur.executescript(
            """
            PRAGMA journal_mode = WAL;
            PRAGMA synchronous = NORMAL;

            CREATE TABLE IF NOT EXISTS documents (
                doc_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                sha256 TEXT NOT NULL,
                content TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS chunks (
                chunk_id TEXT PRIMARY KEY,
                doc_id TEXT NOT NULL,
                title TEXT NOT NULL,
                section TEXT NOT NULL,
                start_char INTEGER NOT NULL,
                end_char INTEGER NOT NULL,
                sha256 TEXT NOT NULL,
                text TEXT NOT NULL,
                vector_blob BLOB,
                FOREIGN KEY (doc_id) REFERENCES documents(doc_id) ON DELETE CASCADE
            );

            CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
                chunk_id UNINDEXED,
                doc_id UNINDEXED,
                title,
                section,
                text,
                tokenize = 'porter unicode61'
            );

            CREATE TABLE IF NOT EXISTS index_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )
        self.conn.commit()

    def _load_state_from_db(self) -> None:
        row = self.conn.execute(
            "SELECT value FROM index_meta WHERE key = 'embedder_state'"
        ).fetchone()
        if row is not None:
            state = json.loads(row["value"])
            if state.get("type") == "local":
                self.embedder = LocalHybridEmbedder.from_state(state)

        rows = self.conn.execute(
            "SELECT chunk_id, doc_id, title, section, start_char, end_char, sha256, text, vector_blob "
            "FROM chunks ORDER BY doc_id, start_char"
        ).fetchall()

        self._chunk_ids = []
        self._chunks_by_id = {}
        vectors: list[list[float]] = []
        for r in rows:
            chunk = Chunk(
                chunk_id=r["chunk_id"],
                doc_id=r["doc_id"],
                title=r["title"],
                section=r["section"],
                start_char=int(r["start_char"]),
                end_char=int(r["end_char"]),
                sha256=r["sha256"],
                text=r["text"],
            )
            self._chunk_ids.append(chunk.chunk_id)
            self._chunks_by_id[chunk.chunk_id] = chunk
            if r["vector_blob"] is not None:
                vectors.append(_unpack_floats(r["vector_blob"]))

        self._vectors = vectors if len(vectors) == len(self._chunk_ids) else []

    def _save_embedder_and_vectors(self) -> None:
        rows = self.conn.execute(
            "SELECT chunk_id, doc_id, title, section, start_char, end_char, sha256, text "
            "FROM chunks ORDER BY doc_id, start_char"
        ).fetchall()

        if not rows:
            self._chunk_ids = []
            self._chunks_by_id = {}
            self._vectors = []
            return

        texts = [f"{r['title']}\n{r['section']}\n{r['text']}" for r in rows]
        self.embedder.fit(texts)
        mat = self.embedder.embed_documents(texts)

        cur = self.conn.cursor()
        for idx, r in enumerate(rows):
            cur.execute(
                "UPDATE chunks SET vector_blob = ? WHERE chunk_id = ?",
                (_pack_floats(mat[idx]), r["chunk_id"]),
            )

        cur.execute(
            "INSERT OR REPLACE INTO index_meta (key, value) VALUES ('embedder_state', ?)",
            (json.dumps(self.embedder.to_state()),),
        )
        self.conn.commit()
        self._load_state_from_db()

    def stats(self) -> dict[str, Any]:
        doc_count = int(self.conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0])
        chunk_count = int(self.conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0])
        fts_count = int(self.conn.execute("SELECT COUNT(*) FROM chunks_fts").fetchone()[0])
        return {
            "documents": doc_count,
            "chunks": chunk_count,
            "fts5_ready": fts_count == chunk_count,
            "embedder": self.embedder.name,
            "db_path": self.db_path,
        }

    def ingest_document(
        self,
        doc_id: str,
        content: str,
        title: str | None = None,
        rebuild_vectors: bool = True,
    ) -> tuple[str, list[Chunk], str]:
        """Chunk and index a document into SQLite + FTS5 + dense vector store."""
        resolved_title = title or self.chunker.extract_title(content, fallback=doc_id)
        doc_sha = compute_sha256(content)
        chunks = self.chunker.chunk_document(doc_id=doc_id, content=content, title=resolved_title)
        now = datetime.now(timezone.utc).isoformat()

        cur = self.conn.cursor()
        cur.execute("DELETE FROM chunks_fts WHERE doc_id = ?", (doc_id,))
        cur.execute("DELETE FROM chunks WHERE doc_id = ?", (doc_id,))
        cur.execute(
            "INSERT OR REPLACE INTO documents (doc_id, title, sha256, content, updated_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (doc_id, resolved_title, doc_sha, content, now),
        )

        for chunk in chunks:
            cur.execute(
                "INSERT INTO chunks (chunk_id, doc_id, title, section, start_char, end_char, sha256, text) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    chunk.chunk_id,
                    chunk.doc_id,
                    chunk.title,
                    chunk.section,
                    chunk.start_char,
                    chunk.end_char,
                    chunk.sha256,
                    chunk.text,
                ),
            )
            cur.execute(
                "INSERT INTO chunks_fts (chunk_id, doc_id, title, section, text) VALUES (?, ?, ?, ?, ?)",
                (chunk.chunk_id, chunk.doc_id, chunk.title, chunk.section, chunk.text),
            )

        self.conn.commit()
        if rebuild_vectors:
            self._save_embedder_and_vectors()
        return resolved_title, chunks, doc_sha

    def search_lexical(self, query: str, top_k: int = 15) -> list[tuple[str, float]]:
        """Run SQLite FTS5 BM25 lexical search. Returns (chunk_id, positive_bm25_score)."""
        fts_expr = sanitize_fts5_query(query)
        if not fts_expr:
            return []
        try:
            rows = self.conn.execute(
                "SELECT chunk_id, bm25(chunks_fts, 1.5, 2.0, 1.0) AS raw_bm25 "
                "FROM chunks_fts WHERE chunks_fts MATCH ? "
                "ORDER BY raw_bm25 ASC LIMIT ?",
                (fts_expr, top_k),
            ).fetchall()
        except sqlite3.OperationalError:
            return []

        return [(str(r["chunk_id"]), max(0.0, -float(r["raw_bm25"]))) for r in rows]

    def search_dense(self, query: str, top_k: int = 15) -> list[tuple[str, float]]:
        """Run dense cosine similarity search over L2-normalized chunk vectors."""
        if not self._vectors or not self._chunk_ids:
            return []
        q_vec = self.embedder.embed_query(query)
        if len(q_vec) != len(self._vectors[0]):
            return []
        scored = [
            (_dot(vec, q_vec), self._chunk_ids[idx])
            for idx, vec in enumerate(self._vectors)
        ]
        scored.sort(key=lambda item: (-item[0], item[1]))
        return [(cid, float(score)) for score, cid in scored[:top_k]]

    def _compute_cross_features(self, query: str, chunk: Chunk) -> tuple[float, float, float]:
        q_tokens = tokenize(query, drop_stopwords=True)
        if not q_tokens:
            return 0.0, 0.0, 0.0

        q_stems = {simple_stem(t) for t in q_tokens}
        full_text = f"{chunk.title} {chunk.section} {chunk.text}"
        c_tokens = tokenize(full_text, drop_stopwords=True)
        c_stems = {simple_stem(t) for t in c_tokens}

        exact_hits = sum(1 for t in set(q_tokens) if t in set(c_tokens))
        stem_hits = len(q_stems & c_stems)
        coverage = min(1.0, (0.6 * stem_hits + 0.4 * exact_hits) / max(1, len(q_stems)))

        q_lower = query.lower()
        c_lower = full_text.lower()
        phrase_hits = 0
        if len(q_tokens) >= 2:
            for i in range(len(q_tokens) - 1):
                bg = f"{q_tokens[i]} {q_tokens[i + 1]}"
                if bg in c_lower:
                    phrase_hits += 1
        phrase_bonus = min(1.0, phrase_hits / max(1, len(q_tokens) - 1))

        head_stems = {
            simple_stem(t)
            for t in tokenize(f"{chunk.title} {chunk.section}", drop_stopwords=True)
        }
        heading_align = len(q_stems & head_stems) / max(1, len(q_stems))

        for m in _QUOTED_PHRASE_RE.finditer(q_lower):
            if m.group(1) in c_lower:
                phrase_bonus = min(1.0, phrase_bonus + 0.5)

        return coverage, phrase_bonus, heading_align

    def search(self, query: str, top_k: int = 5, rrf_k: int = 60) -> list[RetrievedChunk]:
        """Hybrid search: FTS5 BM25 + dense cosine -> Reciprocal Rank Fusion -> cross-feature reranker."""
        candidate_k = max(20, top_k * 4)
        lex_hits = self.search_lexical(query, top_k=candidate_k)
        dense_hits = self.search_dense(query, top_k=candidate_k)

        lex_map: dict[str, tuple[int, float]] = {
            cid: (rank + 1, score) for rank, (cid, score) in enumerate(lex_hits)
        }
        dense_map: dict[str, tuple[int, float]] = {
            cid: (rank + 1, score) for rank, (cid, score) in enumerate(dense_hits)
        }

        all_ids = set(lex_map) | set(dense_map)
        if not all_ids:
            return []

        max_bm25 = max((s for _, s in lex_hits), default=1.0) or 1.0
        max_rrf = 2.0 / (rrf_k + 1)

        scored: list[RetrievedChunk] = []
        for cid in all_ids:
            chunk = self._chunks_by_id.get(cid)
            if chunk is None:
                continue

            l_rank, bm25 = lex_map.get(cid, (None, 0.0))
            d_rank, d_score = dense_map.get(cid, (None, 0.0))

            rrf = 0.0
            if l_rank is not None:
                rrf += 1.0 / (rrf_k + l_rank)
            if d_rank is not None:
                rrf += 1.0 / (rrf_k + d_rank)

            norm_rrf = rrf / max_rrf
            norm_bm25 = math.log1p(bm25) / math.log1p(max_bm25) if bm25 > 0 else 0.0
            norm_dense = max(0.0, min(1.0, d_score))

            coverage, phrase_bonus, heading_align = self._compute_cross_features(query, chunk)

            rerank = (
                0.30 * norm_rrf
                + 0.22 * norm_dense
                + 0.16 * norm_bm25
                + 0.18 * coverage
                + 0.08 * phrase_bonus
                + 0.06 * heading_align
            )

            scored.append(
                RetrievedChunk(
                    chunk=chunk,
                    lexical_rank=l_rank,
                    dense_rank=d_rank,
                    bm25_score=round(bm25, 4),
                    dense_score=round(d_score, 4),
                    rrf_score=round(rrf, 5),
                    rerank_score=round(rerank, 4),
                    query_coverage=round(coverage, 4),
                )
            )

        scored.sort(key=lambda r: (-r.rerank_score, -r.rrf_score, r.chunk.chunk_id))
        return scored[:top_k]


# ---------------------------------------------------------------------------
# Span-level Citation Verifier & Calibrated Abstention Gate
# ---------------------------------------------------------------------------


def extract_claims(text: str) -> list[str]:
    """Split an answer into atomic declarative claims, stripping inline citation markers."""
    cleaned = _CITATION_TAG_RE.sub(" ", text).strip()
    if not cleaned:
        return []
    raw_parts: list[str] = []
    for block in cleaned.splitlines():
        block = block.strip()
        if not block or _MARKDOWN_HEADING_LINE_RE.match(block):
            continue
        block = _BULLET_PREFIX_RE.sub("", block)
        raw_parts.extend(_SENTENCE_SPLIT_RE.split(block))

    claims = [p.strip() for p in raw_parts if len(p.strip()) >= 12]
    if not claims and cleaned:
        claims = [cleaned]
    return claims


def _split_chunk_sentences(chunk_text: str) -> list[tuple[str, int, int]]:
    """Return (sentence_text, rel_start, rel_end) spans inside a chunk, skipping heading lines."""
    spans: list[tuple[str, int, int]] = []
    cursor = 0
    for line in chunk_text.splitlines(keepends=True):
        stripped = line.strip()
        if stripped and not _MARKDOWN_HEADING_LINE_RE.match(stripped):
            line_offset = line.find(stripped)
            base = cursor + max(0, line_offset)
            pos = 0
            for m in _SENTENCE_SPLIT_RE.finditer(stripped):
                seg = stripped[pos : m.start()].strip()
                if len(seg) >= 20:
                    seg_rel = stripped.find(seg, pos)
                    spans.append((seg, base + seg_rel, base + seg_rel + len(seg)))
                pos = m.end()
            tail = stripped[pos:].strip()
            if len(tail) >= 20:
                seg_rel = stripped.find(tail, pos)
                spans.append((tail, base + seg_rel, base + seg_rel + len(tail)))
        cursor += len(line)
    return spans


class CitationVerifier:
    """Aligns answer claims to exact source character spans and enforces calibrated abstention."""

    def __init__(self, index: HybridIndex) -> None:
        self.index = index

    def _cosine(self, a: str, b: str) -> float:
        va = self.index.embedder.embed_query(a)
        vb = self.index.embedder.embed_query(b)
        if len(va) != len(vb) or not va:
            return 0.0
        return float(max(0.0, min(1.0, _dot(va, vb))))

    def _lexical_support(self, claim: str, span_text: str) -> float:
        c_tokens = tokenize(claim, drop_stopwords=True)
        if not c_tokens:
            return 0.0
        c_stems = {simple_stem(t) for t in c_tokens}
        s_tokens = tokenize(span_text, drop_stopwords=True)
        s_stems = {simple_stem(t) for t in s_tokens}

        stem_recall = len(c_stems & s_stems) / max(1, len(c_stems))

        c_nums = set(_NUM_CODE_RE.findall(claim.lower()))
        s_nums = set(_NUM_CODE_RE.findall(span_text.lower()))
        num_penalty = 1.0
        if c_nums and len(c_nums & s_nums) == 0:
            num_penalty = 0.65

        return max(0.0, min(1.0, stem_recall * num_penalty))

    def verify_claim(
        self,
        claim: str,
        retrieved: list[RetrievedChunk],
        min_support: float = 0.32,
    ) -> ClaimVerification:
        """Align a single atomic claim to the best supporting span across retrieved chunks."""
        best_score = -1.0
        best_lex = 0.0
        best_sem = 0.0
        best_idx: int | None = None
        best_chunk_id: str | None = None
        best_prov: SpanProvenance | None = None
        best_excerpt = ""

        for idx, rc in enumerate(retrieved, start=1):
            chunk = rc.chunk
            chunk_lex = self._lexical_support(claim, chunk.text)
            chunk_sem = self._cosine(claim, chunk.text)
            chunk_score = 0.65 * chunk_lex + 0.35 * chunk_sem

            sent_spans = _split_chunk_sentences(chunk.text)
            local_best_score = chunk_score
            local_best_lex = chunk_lex
            local_best_sem = chunk_sem
            local_start = chunk.start_char
            local_end = chunk.end_char
            local_text = chunk.text

            for sent_text, rel_s, rel_e in sent_spans:
                s_lex = self._lexical_support(claim, sent_text)
                s_sem = self._cosine(claim, sent_text)
                s_score = 0.65 * s_lex + 0.35 * s_sem
                if s_score >= local_best_score - 0.02:
                    local_best_score = max(local_best_score, s_score)
                    local_best_lex = s_lex
                    local_best_sem = s_sem
                    local_start = chunk.start_char + rel_s
                    local_end = chunk.start_char + rel_e
                    local_text = sent_text

            if local_best_score > best_score:
                best_score = local_best_score
                best_lex = local_best_lex
                best_sem = local_best_sem
                best_idx = idx
                best_chunk_id = chunk.chunk_id
                best_excerpt = local_text[:280]
                best_prov = SpanProvenance(
                    doc_id=chunk.doc_id,
                    section=chunk.section,
                    start_char=local_start,
                    end_char=local_end,
                    sha256=compute_sha256(local_text),
                )

        clamped = max(0.0, min(1.0, best_score if best_score > 0 else 0.0))
        supported = clamped >= min_support and best_prov is not None
        return ClaimVerification(
            claim=claim,
            supported=supported,
            support_score=round(clamped, 4),
            citation_index=best_idx if supported else None,
            chunk_id=best_chunk_id if supported else None,
            provenance=best_prov if supported else None,
            evidence_excerpt=best_excerpt if supported else "",
            lexical_overlap=round(best_lex, 4),
            semantic_score=round(best_sem, 4),
        )

    def _retrieval_grounding_confidence(
        self, query: str, retrieved: list[RetrievedChunk]
    ) -> tuple[float, str | None]:
        """Calibrate whether the retrieved evidence is sufficient to answer the query."""
        if not retrieved:
            return 0.0, "no candidate chunks retrieved"

        q_tokens = tokenize(query, drop_stopwords=True)
        q_stems = {simple_stem(t) for t in q_tokens}
        top3 = retrieved[:3]

        union_stems: set[str] = set()
        for rc in top3:
            union_stems.update(
                simple_stem(t)
                for t in tokenize(
                    f"{rc.chunk.title} {rc.chunk.section} {rc.chunk.text}",
                    drop_stopwords=True,
                )
            )
        union_coverage = len(q_stems & union_stems) / max(1, len(q_stems))

        top_dense = max(rc.dense_score for rc in top3)
        top_bm25 = max(rc.bm25_score for rc in top3)
        top1_cov = retrieved[0].query_coverage
        bm25_strength = min(1.0, top_bm25 / 12.0)

        confidence = max(
            0.0,
            min(
                1.0,
                0.40 * union_coverage
                + 0.25 * top1_cov
                + 0.20 * bm25_strength
                + 0.15 * max(0.0, top_dense),
            ),
        )

        if union_coverage < 0.30 and top1_cov < 0.20:
            return round(confidence, 4), (
                f"insufficient query-term grounding in corpus "
                f"(union_coverage={union_coverage:.2f}, top1_coverage={top1_cov:.2f})"
            )
        if top_bm25 == 0.0 and top_dense < 0.35:
            return round(confidence, 4), (
                f"no lexical match and weak semantic similarity (dense={top_dense:.2f})"
            )
        return round(confidence, 4), None

    def _synthesize_local_answer(
        self, query: str, retrieved: list[RetrievedChunk], max_sentences: int = 3
    ) -> str:
        """Select complementary, high-relevance evidence sentences across top retrieved chunks."""
        q_tokens = tokenize(query, drop_stopwords=True)
        q_stems = {simple_stem(t) for t in q_tokens}

        candidates: list[tuple[float, int, str, set[str]]] = []
        for idx, rc in enumerate(retrieved[:4], start=1):
            for sent, _, _ in _split_chunk_sentences(rc.chunk.text):
                clean_sent = _BULLET_PREFIX_RE.sub("", sent).strip()
                if len(clean_sent) < 24:
                    continue
                s_stems = {simple_stem(t) for t in tokenize(clean_sent, drop_stopwords=True)}
                overlap = len(q_stems & s_stems) / max(1, len(q_stems))
                sem = self._cosine(query, clean_sent)
                score = 0.50 * overlap + 0.30 * sem + 0.20 * rc.rerank_score
                candidates.append((score, idx, clean_sent, s_stems))

        if not candidates:
            top_chunk = retrieved[0].chunk
            snippet = top_chunk.text.strip().splitlines()[-1][:240]
            return f"{snippet} [1]"

        candidates.sort(key=lambda item: -item[0])

        selected: list[tuple[int, str]] = []
        covered_stems: set[str] = set()
        used_texts: set[str] = set()
        used_chunk_indices: set[int] = set()

        while len(selected) < max_sentences and candidates:
            best_pos = -1
            best_gain = -1.0
            for i, (base_score, idx, text, s_stems) in enumerate(candidates):
                if text in used_texts:
                    continue
                new_q_terms = len((q_stems - covered_stems) & s_stems) / max(1, len(q_stems))
                diversity_bonus = 0.08 if idx not in used_chunk_indices else 0.0
                gain = base_score + 0.45 * new_q_terms + diversity_bonus
                if gain > best_gain:
                    best_gain = gain
                    best_pos = i

            if best_pos == -1:
                break
            base_score, idx, text, s_stems = candidates.pop(best_pos)
            if selected and base_score < 0.26 and len((q_stems - covered_stems) & s_stems) == 0:
                break
            used_texts.add(text)
            used_chunk_indices.add(idx)
            covered_stems.update(s_stems)
            if text[-1] not in ".!?":
                text = text + "."
            selected.append((idx, text))

        return " ".join(f"{sent} [{idx}]" for idx, sent in selected)

    def answer_and_verify(
        self,
        query: str,
        top_k: int = 5,
        abstention_threshold: float = 0.32,
        draft_answer: str | None = None,
    ) -> QueryResponse:
        """Full RAG pipeline: hybrid search -> abstention gate -> claim-to-span verification."""
        t0 = time.perf_counter()
        retrieved = self.index.search(query, top_k=top_k)
        retrieval_conf, guardrail_reason = self._retrieval_grounding_confidence(query, retrieved)

        if guardrail_reason is not None or retrieval_conf < abstention_threshold:
            latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return QueryResponse(
                query=query,
                answer=ABSTAINED_TEXT,
                abstained=True,
                abstention_reason=guardrail_reason
                or f"retrieval confidence {retrieval_conf:.2f} < threshold {abstention_threshold:.2f}",
                confidence=retrieval_conf,
                citation_precision=1.0,
                claims=[],
                retrieved=retrieved,
                latency_ms=latency_ms,
            )

        answer = (
            draft_answer
            if draft_answer is not None
            else self._synthesize_local_answer(query, retrieved)
        )
        claims = extract_claims(answer)
        verifications = [
            self.verify_claim(c, retrieved, min_support=abstention_threshold) for c in claims
        ]

        supported_count = sum(1 for v in verifications if v.supported)
        citation_precision = (
            supported_count / len(verifications) if verifications else 0.0
        )
        mean_support = (
            sum(v.support_score for v in verifications) / len(verifications)
            if verifications
            else 0.0
        )
        overall_conf = round(0.55 * retrieval_conf + 0.45 * mean_support, 4)

        if supported_count == 0 or citation_precision < 0.5:
            latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return QueryResponse(
                query=query,
                answer=ABSTAINED_TEXT,
                abstained=True,
                abstention_reason=(
                    f"claim verification failed ({supported_count}/{len(verifications)} claims supported)"
                ),
                confidence=overall_conf,
                citation_precision=round(citation_precision, 4),
                claims=verifications,
                retrieved=retrieved,
                latency_ms=latency_ms,
            )

        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return QueryResponse(
            query=query,
            answer=answer,
            abstained=False,
            abstention_reason=None,
            confidence=overall_conf,
            citation_precision=round(citation_precision, 4),
            claims=verifications,
            retrieved=retrieved,
            latency_ms=latency_ms,
        )
