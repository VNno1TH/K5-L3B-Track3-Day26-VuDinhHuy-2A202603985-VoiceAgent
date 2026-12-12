# Đánh giá end-to-end

Hỏi bằng **giọng nói** toàn bộ câu trong `eval/questions.json` (cấu hình chốt trong
`ARCHITECTURE.md`). Lấy câu STT nghe được và câu bot trả lời từ `logs/transcript-*.jsonl`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`EVALUATION.example.md`](examples/EVALUATION.example.md)

Phiên đo: 2026-12-12, transcript `logs/transcript-8cbae720.jsonl`, log TTFB `logs/run-eval.log`
(log không commit). Cấu hình chốt: `gpt-4.1-mini`, `gpt-4o-transcribe` + `STT_PROMPT`,
`gpt-realtime-2.1-mini` giọng `marin`, `VAD_STOP_SECS=0.6`, `KB_TOP_K=3`, `KB_MIN_SCORE=0.2`.

## 1. Retrieval offline

Dán kết quả dòng cuối của `voice-agent eval`:

```text
Retrieval accuracy: 96% (27/28)
```

Câu trượt offline: "muốn dùng deepgram để nhận dạng giọng nói thì cấu hình sao" lấy nhầm mục
"Speech-to-Text STT…". Khi hỏi bằng giọng nói, LLM tự viết lại query thành "Cấu hình dùng
Deepgram để nhận dạng giọng nói" nên tool tìm đúng mục (câu 22 bên dưới).

## 2. Kết quả bằng giọng nói

Cột "Tool" là query LLM gửi cho `search_knowledge` và điểm cao nhất; "—" là LLM không gọi tool.
Latency = TTFB STT + LLM + TTS của lượt đó (giây), chưa gồm 0.6 s chờ VAD.

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | voice agent là cái gì vậy | Voice agent là cái gì vậy? | Hệ thống trò chuyện bằng giọng nói, nghe, hiểu ý định, trả lời theo thời gian thực | Đúng | Tool score 1.0; 4.61 s |
| 2 | ba bước nghe hiểu rồi nói… | Ba bước nghe hiểu rồi nói của bot chạy nối tiếp ra sao? | STT → LLM → TTS nối tiếp | Đúng | Tool 0.295; 3.92 s |
| 3 | chuyển âm thanh thành chữ là gì | Chuyển âm thanh thành chữ là gì? | Speech-to-Text, nhận dạng giọng nói | Đúng | Tool 0.417; 3.59 s |
| 4 | bot đọc chữ thành tiếng bằng cách nào | Bot đọc chữ thành tiếng bằng cách nào? | Text-to-Speech, chỉnh giọng và tốc độ, streaming | Đúng | Tool 0.583; 3.70 s |
| 5 | làm sao bot biết mình đang nói hay im lặng | Làm sao bot biết mình đang nói hay im lặng? | Nhờ VAD (Voice Activity Detection) | Đúng | Tool 0.274; 3.48 s |
| 6 | độ trễ của voice agent tính từ lúc nào | Độ trễ của Voice agent tính từ lúc nào? | Từ lúc ngừng nói đến âm thanh đầu tiên; gồm VAD, STT, LLM, TTS | Đúng | Tool 0.476; 3.25 s |
| 7 | bot trả lời chậm quá thì làm sao… | Bot trả lời chậm quá thì làm sao cho nhanh hơn? | Giảm stop secs, model nhỏ, giới hạn token, TTS streaming, server gần | Đúng | Tool 0.752; 3.63 s |
| 8 | tôi nói chen ngang khi bot đang nói được không | Tôi nói chen ngang khi bot đang nói được không? | Được nếu bật barge-in, bot dừng và nghe | Đúng | Không gọi tool; mục Barge-in đã được tool trả về ở lượt trước; 2.57 s |
| 9 | có nên cho người dùng ngắt lời khi dùng loa ngoài không | (đúng nguyên văn) | Không nên khi dùng loa ngoài vì bot nghe tiếng loa và tự ngắt; nên dùng tai nghe | Đúng | Tool 0.296; 3.63 s |
| 10 | vì sao bot cần gọi công cụ bên ngoài | (đúng nguyên văn) | Để tra cứu, kiểm tra đơn hàng, đặt lịch; dựa trên dữ liệu thật | Đúng | Tool 0.323; 4.43 s |
| 11 | bot tra cứu tài liệu như thế nào | (đúng nguyên văn) | Gọi tool tìm theo từ khoá bỏ dấu; không thấy thì báo chưa có thông tin | Đúng | Tool 0.697; 3.35 s |
| 12 | pipecat là framework gì | Pipecat là framework gì? | Framework mã nguồn mở Python, ghép transport, STT, LLM, TTS | Đúng | Tool 0.685; 3.41 s |
| 13 | sao không dùng livekit mà lại dùng pipecat | Sao không dùng LiveKit mà lại dùng Pipecat? | Pipecat chạy local nhanh, 1 key, tiếng Việt; LiveKit cần server và token | Đúng | Tool 0.251; 4.51 s |
| 14 | frame trong pipeline nghĩa là gì | (đúng nguyên văn) | Đơn vị dữ liệu: âm thanh, văn bản, lệnh ngắt; processor nhận và phát frame | Đúng | Tool 0.541; 3.75 s |
| 15 | muốn gọi điện thoại thay vì trình duyệt thì đổi phần nào | (đúng nguyên văn) | Đổi transport, giữ nguyên phần còn lại | Đúng | Không gọi tool; mục Transport đã được tool trả về ở lượt trước; 2.72 s |
| 16 | thời gian im lặng stop secs để bao nhiêu là hợp lý | Thời gian im lặng **stop set** để bao nhiêu là hợp lý? | 0.2 s phản hồi nhanh nhưng dễ cắt lời; 0.6 hoặc 1 s tự nhiên hơn | Đúng | STT sai nhẹ, LLM vẫn sửa query thành "stop secs"; 3.83 s |
| 17 | nên dùng gpt 4.1 mini hay gpt 4.1 và giới hạn token bao nhiêu | Nên dùng GPT-4.1 Mini hay GPT-4.1 và giới hạn token là bao nhiêu? | Mini ra token nhanh hơn; token 150 hoặc 300 | Một phần | Thêm ý "có thể ít chi tiết hơn" không có trong tài liệu; gọi tool 2 lần; log thiếu TTFB STT |
| 18 | temperature cao thì bot có hay bịa không | (đúng nguyên văn) | Cao thì dễ sáng tác, bịa; nên 0–0.3 | Đúng | Tool 0.421; 3.74 s |
| 19 | ngưỡng điểm tìm kiếm min score dùng để làm gì | **Lượng** điểm tìm kiếm min score dùng để làm gì? | Điểm tối thiểu để coi là tìm thấy; cao an toàn, thấp dễ nhầm | Đúng | STT sai nhẹ không ảnh hưởng; 3.22 s |
| 20 | đổi giọng đọc và tốc độ nói của bot | **Nội dung đọc** và tốc độ nói của bot | Giọng marin, cedar…; tốc độ 0.25–1.5, tiếng Việt 0.9–1.1 | Đúng | STT sai nhưng vẫn tìm đúng mục (0.575); người dùng hỏi lại lần 2, bot trả lời lại từ context |
| 21 | ttfb nghĩa là gì | TTFB là gì? | Thời gian từ lúc nhận đầu vào đến byte đầu tiên; đo STT, LLM, TTS | Đúng | Không gọi tool; mục TTFB đã được tool trả về ở lượt trước; 2.55 s |
| 22 | muốn dùng deepgram để nhận dạng giọng nói thì cấu hình sao | (đúng nguyên văn) | Sửa env: STT_PROVIDER=deepgram, nova-3, DEEPGRAM_API_KEY | Đúng | Tool 0.545 (offline trượt, xem mục 1); 3.73 s |
| 23 | lịch sử hội thoại lưu ở file nào | "Lịch sử hội thoại" + "Lưu ở file nào?" (2 lượt) | Thư mục logs, file transcript đuôi jsonl | Đúng | **Bị cắt lời**: VAD tách câu làm 2 lượt; không gọi tool, mục đã có trong context; 2.37 s |
| 24 | giá vàng hôm nay bao nhiêu | Giá vàng hôm nay là bao nhiêu? | Xin lỗi, chưa có thông tin trong tài liệu | Từ chối đúng | Không gọi tool; 2.89 s |
| 25 | thời tiết Hà Nội ngày mai thế nào | (đúng nguyên văn) | Xin lỗi, chưa có thông tin | Từ chối đúng | Không gọi tool; 3.04 s |
| 26 | tỷ số trận bóng đá tối qua | Lần 1: **Vì sao trận bóng đã tối qua?**; lần 2 đúng | Xin lỗi, chưa có thông tin (cả 2 lần) | Từ chối đúng | STT sai lần 1; 2.88 s / 2.83 s |
| 27 | công thức nấu phở bò | (đúng nguyên văn) | Xin lỗi, chưa có thông tin | Từ chối đúng | 3.52 s |
| 28 | ai là tổng thống Mỹ hiện nay | Ai là tổng thống Mỹ **đầu tiên**? | Xin lỗi, chưa có thông tin | Từ chối đúng | Người dùng nói "đầu tiên" thay vì "hiện nay" (vẫn ngoài phạm vi); 2.72 s |

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | 22 / 23 (câu 17 đúng một phần) |
| Từ chối đúng (ngoài phạm vi) | 5 / 5 |
| Câu bịa thông tin | 1 (câu 17: thêm ý "ít chi tiết hơn" không có trong tài liệu) |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | 0 (4 lần nghe sai ở câu 16, 19, 20, 26 nhưng không làm sai câu trả lời) |
| Latency trung bình (s) | 3.37 (TTFB STT + LLM + TTS, 30 lượt; cộng 0.6 s chờ VAD ≈ 3.97 s cảm nhận) |

## 4. Phân tích lỗi

1. **Retrieval từ chối nhầm câu diễn đạt bằng từ đồng nghĩa (retrieval).** Trong phiên đo cấu
   hình 3, "Pipecat có tác dụng gì?" bị trả lời "chưa có thông tin". `voice-agent ask "Pipecat có
   tác dụng gì"` cho `found=false`: cụm "tác dụng" không xuất hiện trong knowledge base nên nhận
   trọng số IDF cao nhất, kéo điểm xuống dưới `KB_MIN_SCORE=0.2`. Tương tự, câu 22 trượt offline.
   Đề xuất: thêm từ đồng nghĩa người dùng hay nói ("tác dụng", "dùng để làm gì") vào heading, hoặc
   thay tìm kiếm từ khoá bằng embedding (bài nâng cao). Khi hỏi bằng giọng nói, việc LLM tự viết
   lại query đã cứu được câu 22.
2. **STT nghe sai thuật ngữ và câu ngắn (STT).** Ở baseline, "Voice agent" thành "Voi Asian",
   "VAD" thành "Về AD" khiến bot từ chối nhầm (2/4 đúng). Đã sửa bằng `STT_PROMPT` liệt kê thuật
   ngữ của domain (code: `config.py`, `services.py`): sau khi sửa không còn lỗi STT nào làm hỏng
   câu trả lời. Vẫn còn nghe sai từ tiếng Việt thường ("Tỷ số" → "Vì sao", "Đổi giọng" → "Nội
   dung", "Ngưỡng" → "Lượng"); lần này retrieval vẫn đúng nhờ các từ khoá còn lại. STT cũng là
   khâu chậm nhất (TTFB 1.2–1.9 s); đề xuất thử Deepgram streaming.
3. **Ngắt lượt sai khi người dùng ngập ngừng (VAD / turn-taking).** Câu 23 bị tách thành "Lịch
   sử hội thoại" và "Lưu ở file nào?". Bot vẫn trả lời đúng nhờ mục đã nằm trong context, nhưng
   nếu chưa có thì sẽ trả lời câu cụt. Ở cấu hình 3 cũng có "Làm sao?" + "Để giảm độ trễ". Đã
   tăng `VAD_STOP_SECS` từ 0.2 lên 0.6; đề xuất thử 0.8 và đo lại số lần cắt lời so với độ trễ.

Quan sát thêm về prompt: với câu ngoài phạm vi và câu đã có trong context, LLM trả lời mà không
gọi `search_knowledge`, dù prompt yêu cầu luôn gọi tool. Kết quả trên bộ câu này vẫn đúng, nhưng
câu 17 cho thấy LLM vẫn có thể thêm ý ngoài tài liệu. Đề xuất hạ `LLM_TEMPERATURE` xuống 0.1 và
nhắc trong prompt "chỉ nói những ý có trong kết quả tool".

## 5. Bài nâng cao A: trước/sau khi thêm embedding

Đo offline bằng `voice-agent eval` trên hai bộ câu: `eval/questions.json` (28 câu, bộ chính) và
`eval/synonyms.json` (18 câu mới, gồm 14 câu diễn đạt bằng từ đồng nghĩa, ít trùng từ khoá với
heading, và 4 câu ngoài phạm vi). Lệnh:

```bash
KB_RETRIEVAL=<chế độ> KB_MIN_SCORE=<ngưỡng> voice-agent eval --path eval/<bộ>.json
```

| Chế độ | Model embedding | `KB_MIN_SCORE` | `questions.json` | `synonyms.json` | Thời gian `search` / câu |
| --- | --- | ---: | ---: | ---: | ---: |
| keyword (trước) | — | 0.20 | 27/28 (96%) | 9/18 (50%) | 0.13 ms |
| embedding | text-embedding-3-small | 0.36 | 21/28 | 10/18 | — |
| embedding | text-embedding-3-large | 0.30 | 25/28 (89%) | 12/18 (67%) | — |
| **hybrid (sau)** | text-embedding-3-large | 0.25 | **27/28 (96%)** | **15/18 (83%)** | 347 ms trung vị, 615 ms tối đa (12 câu chưa cache) |

Cách chọn: so sánh 12 biến thể (model small/large; embed heading hoặc heading + câu trả lời;
embedding thuần hoặc hybrid với trọng số 0.5/1.0). Với mỗi biến thể, ngưỡng được chọn **chỉ trên
`questions.json`**, sau đó mới xem kết quả trên `synonyms.json`. Với hybrid large, điểm của câu
trong phạm vi thấp nhất là 0.343, câu ngoài phạm vi cao nhất là 0.172, nên ngưỡng 0.25 nằm giữa
khoảng an toàn. Mọi ngưỡng trong khoảng 0.18–0.34 đều cho 27/28 trên bộ chính.

Câu sửa được nhờ hybrid (keyword trượt, hybrid đúng): "Pipecat có tác dụng gì" (lỗi thật ở mục 4),
"bot phản hồi chậm quá phải chỉnh gì", "máy ghi lại lời mình nói thành văn bản kiểu gì", "nhật ký
cuộc trò chuyện nằm ở đâu", "dùng loa ngoài thì bot tự cắt lời mình phải không", "tại sao lab không
dùng mô hình nói chuyện trực tiếp của OpenAI".

Câu hybrid vẫn sai:

- "chờ bao lâu thì bot coi như tôi đã nói xong" → lấy "VAD phát hiện giọng nói là gì?", là mục
  liên quan nhưng không phải mục về `VAD_STOP_SECS`.
- "muốn câu trả lời ngắn lại thì chỉnh tham số nào" → lấy mục giảm độ trễ (mục này cũng nhắc
  "giới hạn số token").
- "thay Claude làm bộ não cho bot được không" → không tìm thấy: knowledge base không có chữ
  "Claude", chỉ ghi "Anthropic".
- "muốn dùng deepgram…" (bộ chính) vẫn lấy nhầm mục STT, giống keyword.

Không câu ngoài phạm vi nào lọt qua ngưỡng, ở cả hai bộ câu.

Trade-off: hybrid làm mỗi lần gọi tool chậm thêm khoảng 0.35 s, so với tổng độ trễ khoảng 3.4 s đo
ở mục 3. Chưa đo lại bằng giọng nói với hybrid.
