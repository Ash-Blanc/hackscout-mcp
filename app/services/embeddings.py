from __future__ import annotations

import math
import re
from hashlib import blake2b
from collections import Counter


_TOKEN_RE = re.compile(r"[a-z0-9+#.]{2,}")


def tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def embed_text(text: str, dims: int = 64) -> list[float]:
    """Lightweight hashing embedding — no external model required for MVP."""
    vec = [0.0] * dims
    tokens = tokenize(text)
    if not tokens:
        return vec
    counts = Counter(tokens)
    for token, count in counts.items():
        # Python's hash is randomized per process and can accidentally cancel every
        # feature in a small vector. A stable digest keeps ranking reproducible.
        digest = blake2b(token.encode("utf-8"), digest_size=8).digest()
        value = int.from_bytes(digest, "big")
        idx = value % dims
        sign = 1.0 if (value >> 8) & 1 else -1.0
        vec[idx] += sign * float(count)
    return _l2_normalize(vec)


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return max(0.0, min(1.0, dot / (na * nb)))


def jaccard_overlap(a: list[str] | set[str], b: list[str] | set[str]) -> float:
    sa = {x.lower() for x in a}
    sb = {x.lower() for x in b}
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def keyword_coverage(needles: list[str], haystack: str) -> float:
    if not needles:
        return 0.0
    text = haystack.lower()
    hits = sum(1 for n in needles if n.lower() in text)
    return hits / len(needles)


def _l2_normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vec))
    if norm == 0:
        return vec
    return [x / norm for x in vec]
