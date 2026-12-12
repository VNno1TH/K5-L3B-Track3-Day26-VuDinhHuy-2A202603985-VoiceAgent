# Voice Agent Architecture Record

Team cập nhật tài liệu này cùng source. Ghi quyết định kiểm chứng được (số liệu, file, lệnh),
không ghi API key. `voice-agent submission-check` fail nếu còn chữ `TODO`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`ARCHITECTURE.example.md`](docs/examples/ARCHITECTURE.example.md)

## 1. System overview

Mô tả luồng từ âm thanh người dùng đến âm thanh trả lời, gồm transport, VAD, STT, LLM, tool,
TTS và nơi ghi transcript. Sửa sơ đồ nếu bạn thay đổi pipeline.

```text
Mic ─► WebRTC ─► VAD ─► STT ─► LLM ◄──► search_knowledge (knowledge/faq.md)
                                │
Loa ◄── WebRTC ◄──────── TTS ◄──┘
                                └──► logs/transcript-<session>.jsonl
```

Pipeline nằm trong `src/voice_agent/bot.py`: `transport.input → STT → user aggregator (có VAD)
→ LLM → TTS → transport.output → assistant aggregator`. Transport là SmallWebRTC qua trình
duyệt (`localhost:7860/client`). Transcript ghi khi kết thúc mỗi lượt người dùng/bot.

**Domain:** trợ giảng hỏi đáp về chính lab Voice Agent Day 26: khái niệm voice agent (STT, TTS,
VAD, độ trễ, barge-in, function calling), framework Pipecat và cách tinh chỉnh agent bằng `.env`.
**Người dùng mục tiêu:** học viên làm lab. **Phạm vi:** chỉ các câu có trong
`knowledge/faq.md`; câu ngoài lề (giá cả, thời tiết, tin tức, kiến thức chung) bị từ chối.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | OpenAI `gpt-4o-transcribe` | `AGENT_LANGUAGE=vi`, `STT_PROMPT` liệt kê thuật ngữ (Voice agent, Pipecat, VAD, STT, TTS…) | Chỉ cần một key; `STT_PROMPT` đưa số câu đúng từ 2/4 lên 5/5 vì hết nghe sai thuật ngữ (mục 4) |
| LLM | OpenAI `gpt-4.1-mini` | `LLM_TEMPERATURE=0.3`, `LLM_MAX_TOKENS=300` | Hỗ trợ function calling; nhanh hơn `gpt-4.1` khoảng 0.85 s/lượt mà không kém chính xác trên bộ câu (cấu hình 3) |
| TTS | OpenAI `gpt-realtime-2.1-mini` | `TTS_VOICE=marin`, `TTS_SPEED=1.0`, `TTS_INSTRUCTIONS` đọc tiếng Việt giọng ấm | TTFB âm thanh đầu 0.25–1.0 s, đọc tiếng Việt rõ; giữ mặc định vì không phải khâu chậm |
| VAD / turn-taking | Silero VAD (Pipecat) | `VAD_STOP_SECS=0.6`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | 0.6 s ít cắt lời người ngập ngừng hơn 0.2 s, độ trễ cảm nhận gần như không đổi (cấu hình 2) |
| Knowledge base | 23 mục trong `knowledge/faq.md`, lấy từ README, `docs/01-framework-choice.md`, `docs/02-tuning.md` | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | Tìm kiếm từ khoá bỏ dấu; retrieval offline 96% (27/28), 0 câu ngoài phạm vi lọt qua ngưỡng. Có thêm chế độ `KB_RETRIEVAL=hybrid` (mục 7) |

## 3. Grounding và an toàn

- **System prompt** (`src/voice_agent/prompts.py`): luôn trả lời tiếng Việt; tối đa 3 câu ngắn,
  không markdown/emoji vì câu trả lời được đọc thành tiếng; với mọi câu hỏi kiến thức phải gọi
  `search_knowledge` trước và chỉ dùng thông tin tool trả về; chào hỏi/cảm ơn thì không cần tool;
  câu mơ hồ thì hỏi lại một câu ngắn.
- **`found=false`**: tool chỉ trả `results` có điểm ≥ `KB_MIN_SCORE`, nên khi không khớp thì LLM
  không có dữ liệu để bịa. Prompt bắt nói "Xin lỗi, mình chưa có thông tin này trong tài liệu" rồi
  gợi ý chủ đề khác. Đã thêm quy tắc không hỏi lại chi tiết cho câu ngoài tài liệu, vì ở baseline
  bot hỏi "khu vực nào?" với câu giá vàng thay vì từ chối.
- **Tránh trả lời ngoài tài liệu**: `LLM_TEMPERATURE=0.3`; KB chỉ chứa nội dung của repo. Kết quả
  đo (`docs/EVALUATION.md`): 5/5 câu ngoài phạm vi bị từ chối, 1/23 câu có thêm một ý không có
  trong tài liệu. LLM đôi khi không gọi tool khi mục cần thiết đã có trong context từ lượt trước.
- **Log**: transcript (`src/voice_agent/transcript.py`) chỉ ghi thời điểm, mã phiên, vai trò, văn
  bản và cờ `interrupted`; không ghi âm thanh, không ghi API key. `voice-agent check` che key
  (`sk-p…QlUA`). `.env` và `logs/` nằm trong `.gitignore`.

## 4. Thí nghiệm tuning

Đo latency = từ lúc ngừng nói đến lúc nghe tiếng đầu tiên của bot (bấm giờ hoặc đọc TTFB
trong log). Mỗi cấu hình hỏi cùng ≥ 5 câu.

Cách đo trong bảng: mỗi lượt cộng TTFB của STT + LLM (lần gọi tool) + LLM (lần trả lời) + TTS
đọc từ log `voice-agent run` (`logs/run*.log`, không commit), rồi lấy trung bình. Số này chưa
gồm thời gian VAD chờ im lặng (`VAD_STOP_SECS`). "Đúng / tổng" lấy từ `logs/transcript-*.jsonl`.

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline (`.env.example`, KB mẫu 10 mục) | 3.38 (4 lượt) | 0 | 2 / 4 | STT nghe "Voice agent" → "Voi Asian", "VAD" → "Về AD" nên bot từ chối nhầm; STT TTFB ≈ 1.0–1.2 s là khâu chậm nhất |
| 1 | `STT_PROMPT` gợi ý thuật ngữ + KB 23 mục + prompt từ chối ngay câu ngoài phạm vi | 3.60 (5 lượt) | 0 | 5 / 5 | STT nghe đúng cả 5 câu; STT TTFB tăng nhẹ (1.0–2.1 s); 2 lần người dùng ngắt lời, bot dừng đúng |
| 2 | Cấu hình 1 + `VAD_STOP_SECS` 0.2 → 0.6 | 3.16 (5 lượt) | 0 | 5 / 5 | Câu ngập ngừng "Làm sao… để giảm độ trễ" vẫn được gộp thành một lượt, không bị cắt; cộng thêm 0.4 s chờ VAD thì độ trễ cảm nhận ≈ cấu hình 1; 3 lần ngắt lời, bot dừng đúng |
| 3 | Cấu hình 2 + `LLM_MODEL` gpt-4.1-mini → gpt-4.1 | 4.01 (6 lượt) | 1 | 5 / 6 | Chậm nhất: LLM TTFB 0.7–1.3 s mỗi lần gọi; câu ngập ngừng bị tách thành 2 lượt ("Làm sao?" + "Để giảm độ trễ"); "Pipecat có tác dụng gì?" bị từ chối nhầm do retrieval (lỗi KB, không phải model) |

Kết luận cấu hình chốt và trade-off: chốt **cấu hình 2** (`STT_PROMPT` + `VAD_STOP_SECS=0.6` +
`gpt-4.1-mini`). Thay đổi có tác dụng lớn nhất là `STT_PROMPT`: số câu trả lời đúng tăng từ
2/4 lên 5/5, vì lỗi chính ở baseline là STT nghe sai thuật ngữ tiếng Anh, không phải độ trễ.
`VAD_STOP_SECS=0.6` chờ lâu hơn 0.4 s nhưng không cắt lời khi người dùng ngập ngừng, và tổng
độ trễ cảm nhận gần bằng 0.2. `gpt-4.1` không trả lời đúng hơn trên bộ câu này mà chậm hơn khoảng
0.85 s mỗi lượt (4.01 so với 3.16), nên giữ `gpt-4.1-mini`. Mỗi cấu hình chỉ đo 4–6 lượt nên
chênh lệch dưới khoảng 0.5 s có thể là do dao động mạng. Khâu chậm nhất còn lại là STT
(TTFB 1.0–2.2 s); hướng tiếp theo là thử `STT_PROVIDER=deepgram` (STT streaming).

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | Có: 5/5 câu ngoài phạm vi bị từ chối (`docs/EVALUATION.md` câu 24–28) |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn | Một phần: prompt có quy tắc 6, nhưng trong các phiên đo không gặp câu mơ hồ; 4 lần STT nghe sai nhẹ vẫn được trả lời đúng nhờ retrieval |
| Người dùng ngắt lời | Bot dừng phát ngay và nghe câu mới (`ALLOW_INTERRUPTIONS=true`); transcript ghi `interrupted=true` | Có: 2 lần ở cấu hình 1, 3 lần ở cấu hình 2, bot đều dừng |
| Provider lỗi 401/429/timeout | Phát hiện key sai trước khi chạy bằng `voice-agent check --online`; khi đang chạy, Pipecat ghi lỗi ra log, không có câu xin lỗi riêng cho người dùng | Một phần: đã kiểm tra `check` báo thiếu key và `check --online` báo key hợp lệ; chưa giả lập 429/timeout |
| Người dùng im lặng lâu | Bot im lặng chờ; code chưa có xử lý nhắc người dùng khi im lặng | Chưa: không có handler im lặng trong `bot.py` |

## 6. Reproducibility

- Python 3.14.4, `pipecat-ai` 1.18.0, cài bằng `python -m pip install -e ".[dev]"` trong `.venv`.
- Model: STT `gpt-4o-transcribe`, LLM `gpt-4.1-mini`, TTS `gpt-realtime-2.1-mini` (voice `marin`).
- Cấu hình chốt: `.env.example` + `STT_PROMPT` (đã có trong `.env.example`) + `VAD_STOP_SECS=0.6`
  + `AGENT_NAME/AGENT_GREETING/AGENT_PERSONA` cho trợ giảng lab.
- Lệnh: `voice-agent check --online`, `voice-agent run 2>&1 | tee logs/run.log`, mở
  `http://localhost:7860/client`; offline: `voice-agent eval`.
- Phần cứng khi đo: laptop Intel Core i5-1135G7 (8 luồng), RAM 7 GB cấp cho WSL2 (Linux 6.18 trên
  Windows), trình duyệt chạy trên cùng máy, gọi API OpenAI qua Internet (không đo băng thông). Đo ngày
  2026-12-12; mỗi cấu hình 4–6 lượt, phiên đánh giá 30 lượt.

## 7. Bài nâng cao A: retrieval bằng embedding

**Vấn đề:** tìm kiếm từ khoá trượt khi người dùng dùng từ đồng nghĩa. Ví dụ "Pipecat có tác dụng
gì?" bị từ chối nhầm trong phiên đo cấu hình 3 (`docs/EVALUATION.md` mục 4).

**Thiết kế** (`src/voice_agent/knowledge_embed.py`):

```text
câu hỏi ─┬─► KnowledgeBase.search (từ khoá, bỏ dấu) ──► điểm kw ∈ [0,1] ─┐
         └─► OpenAI embeddings (text-embedding-3-large) ─► cosine ──────┴─► (kw + cos) / 2 ─► top_k ≥ KB_MIN_SCORE
                     ▲
       vector các mục (heading + câu trả lời) cache tại .cache/embeddings-<model>.json
```

- `KB_RETRIEVAL=keyword|embedding|hybrid`, mặc định `keyword`: không đổi hành vi cũ, CI không cần key.
- `EmbeddingKnowledgeBase` và `HybridKnowledgeBase` kế thừa `KnowledgeBase`, giữ nguyên
  `search(query, top_k, min_score) -> list[Hit]`, nên `tools.py` và `evaluation.py` dùng được ngay.
  `cli.py` và `bot.py` tạo KB qua `load_knowledge_base(cfg)`.
- Vector cache theo sha256(model + văn bản): chỉ gọi API cho mục hoặc câu hỏi mới.
- Tool handler chạy `search_knowledge` bằng `asyncio.to_thread`, nên lời gọi API embedding không
  chặn event loop của pipeline.
- Ngưỡng mặc định theo chế độ (keyword 0.2, embedding 0.3, hybrid 0.25), vì cosine và điểm từ khoá
  có thang đo khác nhau.
- Test: `tests/test_knowledge_embed.py` (13 test, embedder giả, không gọi mạng).

**Kết quả** (chi tiết ở `docs/EVALUATION.md` mục 5): hybrid giữ 27/28 trên `eval/questions.json`
và tăng từ 9/18 lên 15/18 trên `eval/synonyms.json`. Embedding thuần kém hơn từ khoá trên bộ câu
chính (25/28), nên không dùng một mình. Đổi lại, mỗi lần gọi tool chậm thêm khoảng 0.35 s (trung vị
347 ms, tối đa 615 ms) do phải gọi API embedding cho câu hỏi.

**Quyết định:** cấu hình chốt ở mục 2 vẫn dùng `keyword`, vì 28 câu đánh giá bằng giọng nói đều
được tìm đúng và hybrid làm tăng độ trễ. Nên bật `hybrid` khi người dùng thật hỏi nhiều kiểu
diễn đạt khác heading.

