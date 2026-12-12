"""Retrieval bằng embedding (bài nâng cao A).

Giữ nguyên interface ``KnowledgeBase.search(query, top_k, min_score) -> list[Hit]`` nên
``tools.py`` và ``evaluation.py`` không phải đổi. Điểm là cosine similarity giữa vector câu hỏi
và vector của mục (heading + câu trả lời), nên tìm được cả câu dùng từ đồng nghĩa
("bot phản hồi chậm" ↔ "độ trễ") mà tìm kiếm từ khoá bỏ sót.

Chế độ ``hybrid`` lấy trung bình điểm từ khoá và cosine: embedding một mình xếp hạng kém với
tiếng Việt (bộ câu ``eval/questions.json``: 25/28 so với 27/28 của từ khoá), còn hybrid giữ được
độ chính xác của từ khoá và thêm khả năng hiểu từ đồng nghĩa (``eval/synonyms.json``).

Vector được cache ra file JSON theo sha256 của văn bản: chạy lại chỉ gọi API cho văn bản mới.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Callable, Sequence
from pathlib import Path

from .config import PROJECT_ROOT, AgentConfig
from .knowledge import Entry, Hit, KnowledgeBase, parse_markdown

Embedder = Callable[[list[str]], list[list[float]]]

CACHE_DIR = PROJECT_ROOT / ".cache"


def entry_text(entry: Entry) -> str:
    return f"{entry.question}\n{entry.answer}"


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


class EmbeddingCache:
    """Map sha256(model + văn bản) -> vector, lưu ra một file JSON."""

    def __init__(self, path: Path | None, model: str):
        self.path = path
        self.model = model
        self._data: dict[str, list[float]] = {}
        if path is not None and path.is_file():
            self._data = json.loads(path.read_text(encoding="utf-8"))

    def key(self, text: str) -> str:
        return hashlib.sha256(f"{self.model}\n{text}".encode()).hexdigest()

    def get_many(self, texts: list[str], embed: Embedder) -> list[list[float]]:
        missing = list(dict.fromkeys(t for t in texts if self.key(t) not in self._data))
        if missing:
            for text, vector in zip(missing, embed(missing), strict=True):
                self._data[self.key(text)] = vector
            self._save()
        return [self._data[self.key(t)] for t in texts]

    def _save(self) -> None:
        if self.path is None:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self._data), encoding="utf-8")


class EmbeddingKnowledgeBase(KnowledgeBase):
    def __init__(self, entries: list[Entry], embed: Embedder, cache: EmbeddingCache):
        super().__init__(entries)
        self._embed = embed
        self._cache = cache
        self._vectors = cache.get_many([entry_text(e) for e in entries], embed)

    def embedding_scores(self, query: str) -> list[float]:
        [q_vec] = self._cache.get_many([query], self._embed)
        return [cosine(q_vec, vec) for vec in self._vectors]

    def scores(self, query: str) -> list[float]:
        return self.embedding_scores(query)

    def search(self, query: str, top_k: int = 3, min_score: float = 0.0) -> list[Hit]:
        query = query.strip()
        if not query:
            return []
        pairs = zip(self.entries, self.scores(query), strict=True)
        ranked = sorted((Hit(e, s) for e, s in pairs), key=lambda h: h.score, reverse=True)
        return [h for h in ranked if h.score > 0 and h.score >= min_score][:top_k]


class HybridKnowledgeBase(EmbeddingKnowledgeBase):
    """Điểm = (điểm từ khoá + cosine embedding) / 2, vẫn nằm trong [0, 1]."""

    def scores(self, query: str) -> list[float]:
        keyword_hits = KnowledgeBase.search(self, query, top_k=len(self.entries))
        keyword = {h.entry.question: h.score for h in keyword_hits}
        return [
            (keyword.get(entry.question, 0.0) + emb) / 2
            for entry, emb in zip(self.entries, self.embedding_scores(query), strict=True)
        ]


def openai_embedder(api_key: str, model: str) -> Embedder:
    from openai import OpenAI

    client = OpenAI(api_key=api_key)

    def embed(texts: list[str]) -> list[list[float]]:
        response = client.embeddings.create(model=model, input=texts)
        return [item.embedding for item in sorted(response.data, key=lambda d: d.index)]

    return embed


def load_knowledge_base(
    cfg: AgentConfig, embed: Embedder | None = None, cache_dir: Path = CACHE_DIR
) -> KnowledgeBase:
    """KnowledgeBase theo ``KB_RETRIEVAL``: ``keyword`` (mặc định), ``embedding``, ``hybrid``."""
    if cfg.kb_retrieval not in ("embedding", "hybrid"):
        return KnowledgeBase.from_file(cfg.knowledge_path)
    entries = parse_markdown(cfg.knowledge_path.read_text(encoding="utf-8"))
    if embed is None:
        embed = openai_embedder(cfg.api_key("openai"), cfg.kb_embed_model)
    cache = EmbeddingCache(cache_dir / f"embeddings-{cfg.kb_embed_model}.json", cfg.kb_embed_model)
    cls = HybridKnowledgeBase if cfg.kb_retrieval == "hybrid" else EmbeddingKnowledgeBase
    return cls(entries, embed, cache)
