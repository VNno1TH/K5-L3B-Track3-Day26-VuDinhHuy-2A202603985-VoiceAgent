"""Test retrieval embedding (bài nâng cao A) bằng embedder giả: không gọi mạng, không cần key."""

from __future__ import annotations

import pytest

from voice_agent.config import ConfigError, load_config
from voice_agent.evaluation import EvalCase, run_eval
from voice_agent.knowledge import KnowledgeBase, normalize, parse_markdown
from voice_agent.knowledge_embed import (
    EmbeddingCache,
    EmbeddingKnowledgeBase,
    HybridKnowledgeBase,
    cosine,
    load_knowledge_base,
)
from voice_agent.tools import search_knowledge

KB_TEXT = """## Độ trễ là gì?
Thời gian từ lúc người dùng ngừng nói đến lúc bot phát âm thanh đầu tiên.

## Giọng đọc của bot chỉnh thế nào?
Đổi TTS VOICE và TTS SPEED trong file env.
"""

# Embedder giả: mỗi "khái niệm" là một chiều; từ đồng nghĩa map vào cùng chiều. Nhờ vậy test
# được đúng điều embedding mang lại so với từ khoá: "phản hồi chậm" gần "độ trễ".
CONCEPTS = {
    "latency": ("do tre", "cham", "nhanh"),
    "voice": ("giong", "tts"),
    "weather": ("thoi tiet",),
}


def fake_embed(texts: list[str]) -> list[list[float]]:
    vectors = []
    for text in texts:
        norm = normalize(text)
        vec = [float(sum(norm.count(w) for w in words)) for words in CONCEPTS.values()]
        vectors.append([*vec, 0.1])  # chiều nền nhỏ để không có vector 0
    return vectors


class CountingEmbed:
    def __init__(self):
        self.calls: list[list[str]] = []

    def __call__(self, texts: list[str]) -> list[list[float]]:
        self.calls.append(texts)
        return fake_embed(texts)


def make_kb(tmp_path, embed=fake_embed) -> EmbeddingKnowledgeBase:
    cache = EmbeddingCache(tmp_path / "cache.json", "fake")
    return EmbeddingKnowledgeBase(parse_markdown(KB_TEXT), embed, cache)


def test_cosine():
    assert cosine([1, 0], [1, 0]) == pytest.approx(1.0)
    assert cosine([1, 0], [0, 1]) == pytest.approx(0.0)
    assert cosine([0, 0], [1, 1]) == 0.0


def test_embedding_finds_synonym_that_keyword_misses(tmp_path):
    query = "bot phản hồi chậm quá"
    keyword = KnowledgeBase(parse_markdown(KB_TEXT)).search(query, min_score=0.2)
    assert not keyword  # từ khoá không có từ nào chung với "Độ trễ là gì?"
    hits = make_kb(tmp_path).search(query, top_k=1, min_score=0.5)
    assert hits[0].entry.question == "Độ trễ là gì?"


def test_min_score_rejects_out_of_scope(tmp_path):
    assert make_kb(tmp_path).search("thời tiết ngày mai", min_score=0.5) == []


def test_top_k_and_sorted(tmp_path):
    hits = make_kb(tmp_path).search("giọng đọc chậm", top_k=2)
    assert len(hits) == 2
    assert hits[0].score >= hits[1].score


def test_empty_query(tmp_path):
    assert make_kb(tmp_path).search("   ") == []


def test_cache_avoids_reembedding(tmp_path):
    first = CountingEmbed()
    make_kb(tmp_path, first).search("độ trễ")
    assert sum(len(c) for c in first.calls) == 3  # 2 mục + 1 câu hỏi
    second = CountingEmbed()
    make_kb(tmp_path, second).search("độ trễ")
    assert second.calls == []  # đọc lại hoàn toàn từ file cache


def test_interface_unchanged_for_tool_and_eval(tmp_path, base_env):
    cfg = load_config({**base_env, "KB_RETRIEVAL": "embedding"})
    kb = make_kb(tmp_path)
    result = search_knowledge(kb, cfg, "bot trả lời chậm")
    assert result["found"] is True
    assert result["results"][0]["question"] == "Độ trễ là gì?"
    [res] = run_eval(kb, cfg, [EvalCase("thời tiết mai", None)])
    assert res.passed


def test_config_embedding_defaults(base_env):
    keyword = load_config(base_env)
    assert keyword.kb_retrieval == "keyword"
    assert keyword.kb_min_score == 0.2
    cfg = load_config({**base_env, "KB_RETRIEVAL": "embedding"})
    assert cfg.kb_min_score == 0.3  # cosine dùng thang khác điểm từ khoá
    assert cfg.kb_embed_model == "text-embedding-3-large"
    assert load_config({**base_env, "KB_RETRIEVAL": "hybrid"}).kb_min_score == 0.25
    explicit = load_config({**base_env, "KB_RETRIEVAL": "embedding", "KB_MIN_SCORE": "0.5"})
    assert explicit.kb_min_score == 0.5


def test_embedding_requires_openai_key(base_env):
    env = {
        **base_env,
        "OPENAI_API_KEY": "",
        "LLM_PROVIDER": "anthropic",
        "ANTHROPIC_API_KEY": "sk-ant-test",
        "STT_PROVIDER": "deepgram",
        "DEEPGRAM_API_KEY": "dg",
        "STT_MODEL": "",
        "TTS_PROVIDER": "cartesia",
        "CARTESIA_API_KEY": "ck",
        "TTS_MODEL": "",
        "TTS_VOICE": "71a7ad14-091c-4e8e-a314-022ece01c121",
    }
    load_config(env).validate()  # keyword: không cần OpenAI
    with pytest.raises(ConfigError, match="OPENAI_API_KEY"):
        load_config({**env, "KB_RETRIEVAL": "embedding"}).validate()


def test_invalid_retrieval_rejected(base_env):
    with pytest.raises(ConfigError, match="KB_RETRIEVAL"):
        load_config({**base_env, "KB_RETRIEVAL": "bm25"}).validate()


def test_factory_picks_class(tmp_path, base_env):
    kb_file = tmp_path / "kb.md"
    kb_file.write_text(KB_TEXT, encoding="utf-8")
    env = {**base_env, "KNOWLEDGE_PATH": str(kb_file)}
    assert type(load_knowledge_base(load_config(env))) is KnowledgeBase
    kb = load_knowledge_base(
        load_config({**env, "KB_RETRIEVAL": "embedding"}), embed=fake_embed, cache_dir=tmp_path
    )
    assert isinstance(kb, EmbeddingKnowledgeBase)
    assert (tmp_path / "embeddings-text-embedding-3-large.json").is_file()
    hybrid = load_knowledge_base(
        load_config({**env, "KB_RETRIEVAL": "hybrid"}), embed=fake_embed, cache_dir=tmp_path
    )
    assert isinstance(hybrid, HybridKnowledgeBase)


def test_hybrid_averages_keyword_and_embedding(tmp_path):
    cache = EmbeddingCache(tmp_path / "cache.json", "fake")
    entries = parse_markdown(KB_TEXT)
    hybrid = HybridKnowledgeBase(entries, fake_embed, cache)
    emb = EmbeddingKnowledgeBase(entries, fake_embed, cache)
    keyword = KnowledgeBase(entries)
    query = "độ trễ của bot"
    kw_score = keyword.search(query, top_k=1)[0].score
    emb_score = emb.search(query, top_k=1)[0].score
    [hit] = hybrid.search(query, top_k=1)
    assert hit.entry.question == "Độ trễ là gì?"
    assert hit.score == pytest.approx((kw_score + emb_score) / 2)
    assert 0 <= hit.score <= 1


def test_hybrid_keeps_synonym_match(tmp_path):
    cache = EmbeddingCache(tmp_path / "cache.json", "fake")
    hybrid = HybridKnowledgeBase(parse_markdown(KB_TEXT), fake_embed, cache)
    # Từ khoá cho 0 điểm, nửa điểm embedding vẫn đủ vượt ngưỡng hybrid.
    [hit] = hybrid.search("bot phản hồi chậm quá", top_k=1, min_score=0.25)
    assert hit.entry.question == "Độ trễ là gì?"
