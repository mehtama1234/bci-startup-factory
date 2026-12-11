"""Grounded citation verification engine (zero-dependency Python 3 stdlib).

Inspired by vericite-rag: provides a dual BM25 + TF-IDF passage index
(`EvidenceIndex`), sentence-level claim verification (`verify_claims`), and
fail-closed groundedness gating (`is_grounded`).
"""

from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from typing import Any

_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9_.-]*[a-z0-9]|[a-z0-9]")
_CITATION_TAG_RE = re.compile(r"\s*\[[A-Za-z0-9_-]{1,24}\]\s*")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9`\"'(\[])")
_MARKDOWN_HEADING_RE = re.compile(r"^\s*#{1,6}\s+.*$")
_BULLET_PREFIX_RE = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+")
_NUM_CODE_RE = re.compile(r"\b(?:[a-z]*\d+[a-z0-9._-]*|\d+(?:\.\d+)?%?)\b", re.IGNORECASE)

_STOPWORDS: frozenset[str] = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "been", "being", "by",
        "can", "could", "did", "do", "does", "for", "from", "had", "has",
        "have", "how", "if", "in", "into", "is", "it", "its", "may", "might",
        "more", "most", "of", "on", "or", "other", "our", "out", "over",
        "should", "so", "such", "than", "that", "the", "their", "them",
        "then", "there", "these", "they", "this", "those", "through", "to",
        "under", "up", "use", "used", "using", "was", "we", "were", "what",
        "when", "where", "which", "while", "who", "why", "will", "with",
        "within", "without", "would",
    }
)

_NEGATION_TOKENS: frozenset[str] = frozenset(
    {
        "no", "not", "never", "neither", "nor", "none", "nothing",
        "nowhere", "cannot", "cant", "can't", "wont", "won't", "dont",
        "don't", "doesnt", "doesn't", "isnt", "isn't", "arent", "aren't",
        "without", "disabled", "prohibited", "forbidden", "unable",
    }
)


def _simple_stem(token: str) -> str:
    """Deterministic suffix stemmer for lightweight lexical matching."""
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


def _tokenize(text: str, *, drop_stopwords: bool = True, stem: bool = True) -> list[str]:
    """Extract normalized tokens with optional stopword removal and stemming."""
    raw = _TOKEN_RE.findall(text.lower())
    out: list[str] = []
    for tok in raw:
        if len(tok) <= 1 and not tok.isdigit():
            continue
        if drop_stopwords and tok in _STOPWORDS:
            continue
        out.append(_simple_stem(tok) if stem else tok)
    return out


def _extract_claims(answer_text: str) -> list[str]:
    """Split an answer into atomic declarative sentences, stripping citation markers."""
    cleaned = _CITATION_TAG_RE.sub(" ", answer_text).strip()
    if not cleaned:
        return []
    raw_parts: list[str] = []
    for line in cleaned.splitlines():
        line = line.strip()
        if not line or _MARKDOWN_HEADING_RE.match(line):
            continue
        line = _BULLET_PREFIX_RE.sub("", line).strip()
        if not line:
            continue
        raw_parts.extend(_SENTENCE_SPLIT_RE.split(line))

    claims = [p.strip() for p in raw_parts if len(p.strip()) >= 8]
    if not claims and len(cleaned) >= 8:
        claims = [cleaned]
    return claims


def _split_passage_sentences(text: str) -> list[tuple[str, int, int]]:
    """Split passage into (sentence_text, start_char, end_char) preserving exact offsets."""
    spans: list[tuple[str, int, int]] = []
    cursor = 0
    for line in text.splitlines(keepends=True):
        stripped = line.strip()
        if stripped and not _MARKDOWN_HEADING_RE.match(stripped):
            line_offset = line.find(stripped)
            base = cursor + max(0, line_offset)
            pos = 0
            for match in _SENTENCE_SPLIT_RE.finditer(stripped):
                seg = stripped[pos : match.start()].strip()
                if len(seg) >= 12:
                    rel = stripped.find(seg, pos)
                    spans.append((seg, base + rel, base + rel + len(seg)))
                pos = match.end()
            tail = stripped[pos:].strip()
            if len(tail) >= 12:
                rel = stripped.find(tail, pos)
                spans.append((tail, base + rel, base + rel + len(tail)))
        cursor += len(line)
    if not spans and text.strip():
        s = text.strip()
        idx = text.find(s)
        spans.append((s, max(0, idx), max(0, idx) + len(s)))
    return spans


@dataclass(frozen=True)
class Passage:
    """A single indexed source passage."""

    source_id: str
    text: str
    title: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.text.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class SearchHit:
    """Ranked passage hit from EvidenceIndex combining BM25 and TF-IDF cosine."""

    source_id: str
    text: str
    bm25_score: float
    tfidf_cosine: float
    score: float
    passage: Passage


@dataclass(frozen=True)
class ClaimCitation:
    """Verification outcome for a single sentence-level claim."""

    claim: str
    supported: bool
    support_score: float
    source_id: str | None
    quote_snippet: str
    lexical_overlap: float = 0.0
    tfidf_cosine: float = 0.0
    bm25_score: float = 0.0
    start_char: int = 0
    end_char: int = 0


@dataclass(frozen=True)
class VerificationReport:
    """Aggregate citation verification report with fail-closed groundedness gate."""

    answer_text: str
    groundedness_score: float
    cited_claims: list[ClaimCitation] = field(default_factory=list)
    unsupported_claims: list[ClaimCitation] = field(default_factory=list)
    claims: list[ClaimCitation] = field(default_factory=list)
    mean_support_score: float = 0.0
    abstained: bool = False
    reason: str | None = None

    def is_grounded(self, min_score: float = 0.80) -> bool:
        """Fail-closed check: returns True only if claims exist and meet min_score."""
        if not self.claims or self.abstained:
            return False
        return self.groundedness_score >= min_score

    def to_dict(self) -> dict[str, Any]:
        return {
            "answer_text": self.answer_text,
            "groundedness_score": self.groundedness_score,
            "mean_support_score": self.mean_support_score,
            "abstained": self.abstained,
            "reason": self.reason,
            "cited_claims": [asdict(c) for c in self.cited_claims],
            "unsupported_claims": [asdict(c) for c in self.unsupported_claims],
            "claims": [asdict(c) for c in self.claims],
        }


class EvidenceIndex:
    """In-memory BM25 + TF-IDF passage index using Python 3 stdlib only."""

    def __init__(
        self,
        passages: Any = None,
        *,
        k1: float = 1.5,
        b: float = 0.75,
    ) -> None:
        self.k1 = k1
        self.b = b
        self._passages: list[Passage] = []
        self._doc_tokens: list[list[str]] = []
        self._doc_tf: list[Counter[str]] = []
        self._df: Counter[str] = Counter()
        self._avgdl: float = 0.0
        self._tfidf_vecs: list[dict[str, float]] = []
        self._dirty: bool = False
        if passages is not None:
            self.add_passages(passages)

    def __len__(self) -> int:
        return len(self._passages)

    @property
    def passages(self) -> list[Passage]:
        return list(self._passages)

    def add(
        self,
        source_id: str,
        text: str,
        *,
        title: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> Passage:
        """Index a single passage."""
        passage = Passage(
            source_id=str(source_id),
            text=str(text),
            title=str(title),
            metadata=dict(metadata or {}),
        )
        full_text = f"{passage.title} {passage.text}".strip()
        tokens = _tokenize(full_text, drop_stopwords=True, stem=True)
        tf = Counter(tokens)
        self._passages.append(passage)
        self._doc_tokens.append(tokens)
        self._doc_tf.append(tf)
        for term in tf:
            self._df[term] += 1
        self._dirty = True
        return passage

    def add_passages(self, passages: Any) -> int:
        """Bulk-ingest passages from dicts, tuples, strings, mappings, or Passage objects."""
        added = 0
        for item in _coerce_passages(passages):
            self.add(
                item.source_id,
                item.text,
                title=item.title,
                metadata=item.metadata,
            )
            added += 1
        return added

    def _rebuild_stats(self) -> None:
        if not self._dirty:
            return
        n = len(self._passages)
        if n == 0:
            self._avgdl = 0.0
            self._tfidf_vecs = []
            self._dirty = False
            return

        total_len = sum(len(t) for t in self._doc_tokens)
        self._avgdl = total_len / max(1, n)

        vecs: list[dict[str, float]] = []
        for tf in self._doc_tf:
            vec: dict[str, float] = {}
            norm_sq = 0.0
            for term, count in tf.items():
                idf = math.log((n + 1.0) / (self._df[term] + 1.0)) + 1.0
                w = (1.0 + math.log(count)) * idf
                vec[term] = w
                norm_sq += w * w
            if norm_sq > 1e-12:
                inv_norm = 1.0 / math.sqrt(norm_sq)
                vec = {k: v * inv_norm for k, v in vec.items()}
            vecs.append(vec)
        self._tfidf_vecs = vecs
        self._dirty = False

    def _tfidf_vector(self, text: str) -> dict[str, float]:
        self._rebuild_stats()
        tokens = _tokenize(text, drop_stopwords=True, stem=True)
        if not tokens:
            return {}
        n = max(1, len(self._passages))
        tf = Counter(tokens)
        vec: dict[str, float] = {}
        norm_sq = 0.0
        for term, count in tf.items():
            df = self._df.get(term, 0)
            idf = math.log((n + 1.0) / (df + 1.0)) + 1.0
            w = (1.0 + math.log(count)) * idf
            vec[term] = w
            norm_sq += w * w
        if norm_sq > 1e-12:
            inv_norm = 1.0 / math.sqrt(norm_sq)
            vec = {k: v * inv_norm for k, v in vec.items()}
        return vec

    @staticmethod
    def _cosine_sparse(a: dict[str, float], b: dict[str, float]) -> float:
        if not a or not b:
            return 0.0
        if len(a) > len(b):
            a, b = b, a
        return max(0.0, min(1.0, sum(val * b[k] for k, val in a.items() if k in b)))

    def tfidf_cosine(self, text_a: str, text_b: str) -> float:
        """Compute corpus-IDF-weighted TF-IDF cosine similarity between two strings."""
        va = self._tfidf_vector(text_a)
        vb = self._tfidf_vector(text_b)
        return self._cosine_sparse(va, vb)

    def _bm25_scores(self, query_tokens: list[str]) -> list[float]:
        self._rebuild_stats()
        n = len(self._passages)
        if n == 0 or not query_tokens:
            return [0.0] * n
        avgdl = self._avgdl if self._avgdl > 0.0 else 1.0
        scores = [0.0] * n
        q_terms = set(query_tokens)
        for term in q_terms:
            df = self._df.get(term, 0)
            if df == 0:
                continue
            idf = math.log((n - df + 0.5) / (df + 0.5) + 1.0)
            for idx, tf in enumerate(self._doc_tf):
                freq = tf.get(term, 0)
                if freq == 0:
                    continue
                dl = len(self._doc_tokens[idx])
                denom = freq + self.k1 * (1.0 - self.b + self.b * (dl / avgdl))
                scores[idx] += idf * (freq * (self.k1 + 1.0)) / max(denom, 1e-12)
        return scores

    def search(self, query: str, top_k: int = 5) -> list[SearchHit]:
        """Rank passages using combined BM25 and TF-IDF cosine similarity."""
        self._rebuild_stats()
        if not self._passages or top_k <= 0:
            return []

        q_tokens = _tokenize(query, drop_stopwords=True, stem=True)
        q_vec = self._tfidf_vector(query)
        bm25_raw = self._bm25_scores(q_tokens)
        max_bm25 = max(bm25_raw) if bm25_raw else 0.0

        hits: list[SearchHit] = []
        for idx, passage in enumerate(self._passages):
            bm25 = bm25_raw[idx]
            bm25_norm = (bm25 / max_bm25) if max_bm25 > 1e-12 else 0.0
            cos = self._cosine_sparse(q_vec, self._tfidf_vecs[idx])
            if bm25 <= 0.0 and cos <= 0.0:
                continue
            combined = 0.55 * bm25_norm + 0.45 * cos
            hits.append(
                SearchHit(
                    source_id=passage.source_id,
                    text=passage.text,
                    bm25_score=round(bm25, 4),
                    tfidf_cosine=round(cos, 4),
                    score=round(combined, 4),
                    passage=passage,
                )
            )

        hits.sort(key=lambda h: (-h.score, -h.bm25_score, -h.tfidf_cosine, h.source_id))
        return hits[:top_k]


def _coerce_passages(passages: Any) -> list[Passage]:
    """Normalize diverse passage containers into a list of Passage objects."""
    if passages is None:
        return []
    if isinstance(passages, EvidenceIndex):
        return passages.passages
    if isinstance(passages, Mapping):
        return [
            Passage(source_id=str(k), text=str(v))
            for k, v in passages.items()
            if str(v).strip()
        ]
    if not isinstance(passages, Iterable) or isinstance(passages, (str, bytes)):
        return []

    out: list[Passage] = []
    for idx, item in enumerate(passages):
        if isinstance(item, Passage):
            if item.text.strip():
                out.append(item)
        elif isinstance(item, Mapping):
            sid = str(
                item.get("source_id")
                or item.get("doc_id")
                or item.get("id")
                or item.get("chunk_id")
                or f"source_{idx}"
            )
            txt = str(item.get("text") or item.get("content") or item.get("passage") or "")
            title = str(item.get("title") or "")
            meta = {
                k: v
                for k, v in item.items()
                if k not in {"source_id", "doc_id", "id", "chunk_id", "text", "content", "passage", "title"}
            }
            if txt.strip():
                out.append(Passage(source_id=sid, text=txt, title=title, metadata=meta))
        elif isinstance(item, (tuple, list)) and len(item) >= 2:
            sid = str(item[0])
            txt = str(item[1])
            if txt.strip():
                out.append(Passage(source_id=sid, text=txt))
        elif isinstance(item, str) and item.strip():
            out.append(Passage(source_id=f"source_{idx}", text=item))
    return out


def _score_claim_against_span(
    claim: str,
    span_text: str,
    index: EvidenceIndex,
    bm25_norm: float,
) -> tuple[float, float, float]:
    """Compute (combined_support, lexical_overlap, tfidf_cosine) for a claim vs span."""
    c_tokens = _tokenize(claim, drop_stopwords=True, stem=True)
    if not c_tokens:
        return 0.0, 0.0, 0.0
    c_set = set(c_tokens)
    s_tokens = _tokenize(span_text, drop_stopwords=True, stem=True)
    s_set = set(s_tokens)

    stem_recall = len(c_set & s_set) / max(1, len(c_set))

    # Bigram overlap bonus for phrase fidelity
    c_bg = {(c_tokens[i], c_tokens[i + 1]) for i in range(len(c_tokens) - 1)}
    s_bg = {(s_tokens[i], s_tokens[i + 1]) for i in range(len(s_tokens) - 1)}
    bg_recall = (len(c_bg & s_bg) / len(c_bg)) if c_bg else stem_recall

    lexical = 0.75 * stem_recall + 0.25 * bg_recall
    cos = index.tfidf_cosine(claim, span_text)

    # Numeric/code hallucination penalty: mismatched numbers or codes heavily penalize support
    c_nums = {m.lower() for m in _NUM_CODE_RE.findall(claim)}
    s_nums = {m.lower() for m in _NUM_CODE_RE.findall(span_text)}
    num_factor = 1.0
    if c_nums:
        matched = len(c_nums & s_nums)
        if matched == 0:
            num_factor = 0.25
        elif matched < len(c_nums):
            num_factor = 0.55 + 0.45 * (matched / len(c_nums))

    # Negation polarity check: penalize opposite polarity statements
    c_raw = set(_TOKEN_RE.findall(claim.lower()))
    s_raw = set(_TOKEN_RE.findall(span_text.lower()))
    c_neg = bool(c_raw & _NEGATION_TOKENS)
    s_neg = bool(s_raw & _NEGATION_TOKENS)
    neg_factor = 0.55 if (c_neg != s_neg) else 1.0

    raw_score = 0.50 * lexical + 0.35 * cos + 0.15 * bm25_norm
    support = max(0.0, min(1.0, raw_score * num_factor * neg_factor))
    return support, lexical, cos


def verify_claims(
    answer_text: str,
    passages: Any,
    *,
    min_support: float = 0.35,
    top_k: int = 5,
) -> VerificationReport:
    """Verify each sentence-level claim in answer_text against source passages."""
    index = passages if isinstance(passages, EvidenceIndex) else EvidenceIndex(passages)
    claims = _extract_claims(answer_text)

    if not claims or len(index) == 0:
        reason = "empty answer or no claims extracted" if not claims else "no evidence passages indexed"
        return VerificationReport(
            answer_text=answer_text,
            groundedness_score=0.0,
            cited_claims=[],
            unsupported_claims=[],
            claims=[],
            mean_support_score=0.0,
            abstained=True,
            reason=reason,
        )

    cited: list[ClaimCitation] = []
    unsupported: list[ClaimCitation] = []
    all_claims: list[ClaimCitation] = []

    for claim in claims:
        hits = index.search(claim, top_k=max(top_k, 5))
        max_bm25 = max((h.bm25_score for h in hits), default=0.0)

        best_score = -1.0
        best_lex = 0.0
        best_cos = 0.0
        best_bm25 = 0.0
        best_source_id: str | None = None
        best_snippet = ""
        best_start = 0
        best_end = 0

        candidate_passages = [h.passage for h in hits]
        hit_bm25_map = {h.source_id: h.bm25_score for h in hits}
        if not candidate_passages and len(index) <= 20:
            candidate_passages = index.passages

        for passage in candidate_passages:
            bm25_val = hit_bm25_map.get(passage.source_id, 0.0)
            bm25_norm = (bm25_val / max_bm25) if max_bm25 > 1e-12 else 0.0

            p_score, p_lex, p_cos = _score_claim_against_span(claim, passage.text, index, bm25_norm)
            local_score = p_score
            local_lex = p_lex
            local_cos = p_cos
            local_snippet = passage.text.strip()[:280]
            local_start = 0
            local_end = min(len(passage.text), 280)

            for sent_text, s_start, s_end in _split_passage_sentences(passage.text):
                s_score, s_lex, s_cos = _score_claim_against_span(claim, sent_text, index, bm25_norm)
                if s_score >= local_score - 0.03 and s_score > 0.0:
                    if s_score > local_score or len(sent_text) < len(local_snippet):
                        local_score = max(local_score, s_score)
                        local_lex = s_lex
                        local_cos = s_cos
                        local_snippet = sent_text[:280]
                        local_start = s_start
                        local_end = s_end

            if local_score > best_score:
                best_score = local_score
                best_lex = local_lex
                best_cos = local_cos
                best_bm25 = bm25_val
                best_source_id = passage.source_id
                best_snippet = local_snippet
                best_start = local_start
                best_end = local_end

        clamped = max(0.0, min(1.0, best_score if best_score > 0.0 else 0.0))
        supported = clamped >= min_support and best_source_id is not None

        cit = ClaimCitation(
            claim=claim,
            supported=supported,
            support_score=round(clamped, 4),
            source_id=best_source_id if supported else None,
            quote_snippet=best_snippet if supported else "",
            lexical_overlap=round(best_lex, 4),
            tfidf_cosine=round(best_cos, 4),
            bm25_score=round(best_bm25, 4),
            start_char=best_start if supported else 0,
            end_char=best_end if supported else 0,
        )
        all_claims.append(cit)
        if supported:
            cited.append(cit)
        else:
            unsupported.append(cit)

    groundedness = round(len(cited) / len(all_claims), 4)
    mean_support = round(sum(c.support_score for c in all_claims) / len(all_claims), 4)
    return VerificationReport(
        answer_text=answer_text,
        groundedness_score=groundedness,
        cited_claims=cited,
        unsupported_claims=unsupported,
        claims=all_claims,
        mean_support_score=mean_support,
        abstained=False,
        reason=None,
    )


def is_grounded(
    report_or_answer: VerificationReport | str,
    passages: Any = None,
    min_score: float = 0.80,
) -> bool:
    """Fail-closed groundedness gate over a VerificationReport or (answer_text, passages)."""
    if isinstance(report_or_answer, VerificationReport):
        return report_or_answer.is_grounded(min_score=min_score)
    if isinstance(report_or_answer, str):
        if passages is None:
            return False
        return verify_claims(report_or_answer, passages).is_grounded(min_score=min_score)
    return False
