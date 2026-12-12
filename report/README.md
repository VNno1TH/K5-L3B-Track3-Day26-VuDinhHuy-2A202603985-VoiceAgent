# Báo cáo nộp bài

## Người nộp

- Họ tên và MSSV (hoặc tên nhóm): Vũ Đình Huy — 2A202603985
- Lớp (L3A / L3B): L3B
- Domain đã chọn: Trợ giảng hỏi đáp về lab Voice Agent Day 26 (khái niệm voice agent, Pipecat,
  tinh chỉnh độ trễ và giọng nói bằng `.env`)

## Video demo

Dài 1–2 phút, có đủ: một câu trả lời đúng, một câu ngoài phạm vi bị từ chối, một lần ngắt lời bot.
Đặt quyền *Bất kỳ ai có đường liên kết đều xem được*.

Link video: https://drive.google.com/file/d/1GtZbftFlSy6F5uc4pX8N1JE6Bqm-6vzx/view?usp=sharing

## Khai báo sử dụng AI

| Công cụ | Dùng cho phần nào |
| --- | --- |
| Claude Code (Anthropic) | Cài đặt môi trường và chạy server; viết `knowledge/faq.md` từ tài liệu trong repo và `eval/questions.json`; thêm biến `STT_PROMPT` + test và sửa quy tắc từ chối trong system prompt; đọc log TTFB và transcript để tính số liệu; soạn `ARCHITECTURE.md`, `docs/EVALUATION.md` |
| Tự làm | Chọn domain; hỏi bot bằng giọng nói ở mọi lần đo (baseline, 3 cấu hình tuning, 28 câu đánh giá); quay video demo |
