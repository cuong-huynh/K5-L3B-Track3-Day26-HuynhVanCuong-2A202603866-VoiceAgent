# Báo cáo nộp bài

## Người nộp

- Họ tên và MSSV (hoặc tên nhóm): Huỳnh Văn Cường — 2A202603866 (Cá nhân)
- Lớp (L3A / L3B): L3B
- Domain đã chọn: Phòng khám Nha khoa An Tâm (18 mục hỏi đáp, 20 câu eval)

## Video demo

Dài 1–2 phút, có đủ: một câu trả lời đúng, một câu ngoài phạm vi bị từ chối, một lần ngắt lời bot.
Đặt quyền *Bất kỳ ai có đường liên kết đều xem được*.

Link video: https://drive.google.com/file/d/1j_oJ9jKg1ff2aEy3y1iHl-oj5H3nCaq4/view?usp=drive_link

## Khai báo sử dụng AI

| Công cụ | Dùng cho phần nào |
| --- | --- |
| Antigravity (Gemini) | Hỗ trợ soạn nháp `knowledge/faq.md` và `eval/questions.json`, cài đặt Bài nâng cao C (`latency.py`, lệnh `voice-agent latency`, tests) và Bài nâng cao E (tích hợp `GeminiLiveLLMService`), viết script Playwright chạy kiểm thử WebRTC và tổng hợp tài liệu từ số liệu đo thật trong `logs/transcript-*.jsonl`. Mọi số liệu latency, transcript và video demo đều được chạy và đo thực tế trên hệ thống. |
