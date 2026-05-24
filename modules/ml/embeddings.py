"""Универсальный энкодер текста в вектор.

Бэкенды:
- "hash": детерминированный hashing-vectorizer на n-grams. Не требует интернета,
  никаких загрузок, мгновенный. Не ловит семантику ("кофе" != "капучино"),
  но идеально совпадает по точным повторам слов.
- "sbert": sentence-transformers (paraphrase-multilingual-MiniLM-L12-v2).
  Понимает смысл и работает на разных языках. Загружает модель ~500MB при
  первом использовании.

Выбор — через переменную окружения EMBEDDING_BACKEND.
"""
from __future__ import annotations

import hashlib
import re
import threading

import numpy as np

from config import EMBEDDING_BACKEND, EMBEDDING_DIM_HASH, EMBEDDING_MODEL


_TOKEN_RE = re.compile(r"[\wа-яА-ЯёЁ]+", flags=re.UNICODE)


def _tokenize(text: str) -> list[str]:
    return [t.lower() for t in _TOKEN_RE.findall(text)]


def _ngrams(tokens: list[str], n: int = 2) -> list[str]:
    out: list[str] = list(tokens)
    for i in range(len(tokens) - n + 1):
        out.append(" ".join(tokens[i : i + n]))
    return out


def _hash_token(tok: str, dim: int) -> tuple[int, float]:
    h = hashlib.md5(tok.encode("utf-8")).digest()
    idx = int.from_bytes(h[:4], "big") % dim
    sign = 1.0 if (h[4] & 1) else -1.0
    return idx, sign


def _encode_hash(text: str, dim: int = EMBEDDING_DIM_HASH) -> np.ndarray:
    tokens = _tokenize(text)
    vec = np.zeros(dim, dtype=np.float32)
    if not tokens:
        return vec
    for tok in _ngrams(tokens, n=1) + _ngrams(tokens, n=2):
        idx, sign = _hash_token(tok, dim)
        vec[idx] += sign
    norm = float(np.linalg.norm(vec))
    if norm > 0:
        vec /= norm
    return vec


# ---- SBERT ленивая загрузка ----

_sbert_lock = threading.Lock()
_sbert_model = None


def _get_sbert():
    global _sbert_model
    if _sbert_model is not None:
        return _sbert_model
    with _sbert_lock:
        if _sbert_model is None:
            from sentence_transformers import SentenceTransformer

            _sbert_model = SentenceTransformer(EMBEDDING_MODEL)
        return _sbert_model


def _encode_sbert(text: str) -> np.ndarray:
    model = _get_sbert()
    vec = model.encode(text, normalize_embeddings=True)
    return np.asarray(vec, dtype=np.float32)


# ---- Public API ----

def encode_text(text: str | None) -> np.ndarray:
    """Кодируем строку в L2-нормированный вектор float32."""
    text = (text or "").strip()
    if not text:
        return np.zeros(EMBEDDING_DIM_HASH if EMBEDDING_BACKEND == "hash" else 384, dtype=np.float32)
    if EMBEDDING_BACKEND == "sbert":
        return _encode_sbert(text)
    return _encode_hash(text)


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    if a.size == 0 or b.size == 0 or a.shape != b.shape:
        return 0.0
    na = float(np.linalg.norm(a))
    nb = float(np.linalg.norm(b))
    if na == 0 or nb == 0:
        return 0.0
    return float(np.dot(a, b) / (na * nb))


def serialize(vec: np.ndarray) -> bytes:
    return vec.astype(np.float32).tobytes()


def deserialize(blob: bytes | None, dim: int | None) -> np.ndarray | None:
    if not blob or not dim:
        return None
    return np.frombuffer(blob, dtype=np.float32, count=dim)


def post_text(caption: str | None, hashtags: list[str] | None = None) -> str:
    parts: list[str] = []
    if caption:
        parts.append(caption)
    if hashtags:
        parts.append(" ".join(f"#{h}" for h in hashtags))
    return " ".join(parts)
