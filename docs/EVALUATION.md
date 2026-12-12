# Đánh giá end-to-end — Trợ lý Nha khoa An Tâm

Đánh giá toàn bộ 20 câu trong `eval/questions.json` bằng **giọng nói thật qua WebRTC** với cấu hình chốt trong `ARCHITECTURE.md` (`PIPELINE_MODE=gemini_live`, `models/gemini-3.8-live`, giọng `Aoede`, `VAD_STOP_SECS=0.7`, `LLM_TEMPERATURE=0.2`, `LLM_MAX_TOKENS=600`, `KB_TOP_K=3`). Transcript và độ trễ từng lượt được trích trực tiếp từ `logs/transcript-54dbe033.jsonl` (câu 1–10) và `logs/transcript-0935101c.jsonl` (câu 11–20).

## 1. Retrieval offline

Kết quả chạy lệnh `voice-agent eval` trên `knowledge/faq.md` (18 mục) và `eval/questions.json` (20 câu):

```text
Retrieval accuracy: 100% (20/20)
```

Kết quả đo độ trễ tự động bằng lệnh mới của **Bài nâng cao C** (`voice-agent latency logs/transcript-54dbe033.jsonl logs/transcript-0935101c.jsonl`):

```text
- logs\transcript-54dbe033.jsonl: n=10 | mean=1.445s | p50=1.438s | p90=1.540s | min=1.234s | max=1.625s
- logs\transcript-0935101c.jsonl: n=10 | mean=1.261s | p50=1.374s | p90=1.786s | min=0.766s | max=1.828s

Tổng hợp (20 lượt): mean=1.353s | p50=1.421s | p90=1.641s | min=0.766s | max=1.828s
```

## 2. Kết quả bằng giọng nói

Ký hiệu: ✅ đúng tài liệu · ⚠️ đúng một phần · ❌ sai · 🚫 từ chối đúng (ngoài phạm vi)

| # | Câu hỏi (nói) | STT nghe được (từ JSONL) | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | :---: | --- |
| 1 | Chủ nhật bên mình mấy giờ mở cửa với đóng cửa vậy ạ? | Chủ nhật bên mình máy vào mở cửa với đóng cửa vậy ạ? | Chủ nhật làm việc từ 8h sáng đến 17h chiều | ✅ | Latency 1.438s; STT lỗi nhỏ `"máy vào"` nhưng vẫn trả lời đúng |
| 2 | Phòng khám ở đâu, có chỗ để ô tô không ạ? | phòng khám ở đâu? Có chỗ để ô tô không ạ? | 128 phố Thái Hà, Đống Đa, HN; ô tô gửi bãi tòa nhà cách 50m, hỗ trợ vé 2 tiếng | ✅ | Latency 1.625s; `KB_TOP_K=3` giữ đúng mục Địa chỉ |
| 3 | Em muốn đặt hẹn khám trước qua đâu ạ? | muốn đặt hẹn khám trước qua đâu ạ? | Hotline 1900 6868, fanpage Nha khoa An Tâm, website nhakhoaantam.vn | ✅ | Latency 1.531s; đủ 3 kênh đặt lịch |
| 4 | Nếu bận đột xuất muốn huỷ hoặc dời lịch hẹn thì làm thế nào ạ? | Nếu bận đột xuất, muốn hủy hoặc dời lịch hẹn thì làm thế nào ạ? | Gọi hotline 1900 6868 hoặc nhắn Zalo trước 2 tiếng, miễn phí | ✅ | Latency 1.422s |
| 5 | Khám tổng quát với chụp X quang ban đầu có mất tiền không ạ? | Khám tổng quát với chụp X-quang ban đầu có mất tiền không ạ? | Khám tư vấn miễn phí; X-quang 200k và miễn phí nếu điều trị trong ngày | ✅ | Latency 1.469s |
| 6 | Lấy cao răng và đánh bóng hết bao nhiêu tiền ạ? | lấy cao răng và đánh bóng hết bao nhiêu tiền ạ? | 150k–300k/lần tuỳ mức độ, làm 20–30 phút không đau | ✅ | Latency 1.515s |
| 7 | Mấy tháng nên đi lấy cao răng lại một lần ạ? | mấy tháng nên đi lấy cao răng lại một lần ạ? | Định kỳ 6 tháng/lần; hút thuốc/cà phê/viêm lợi 3–4 tháng/lần | ✅ | Latency 1.437s |
| 8 | Tẩy trắng răng có bị ê buốt không và mất bao lâu ạ? | tẩy trắng răng có bị ê buốt không và mất bao lâu ạ? | Mất khoảng 60 phút, có thể ê buốt nhẹ 24h đầu rồi tự hết | ✅ | Latency 1.234s |
| 9 | Nhổ răng khôn mọc lệch giá bao nhiêu ạ? | nhổ răng khôn mọc lệch giá bao nhiêu ạ? | 1–3 triệu/răng tuỳ mức độ lệch, dùng máy siêu âm, gồm đơn thuốc | ✅ | Latency 1.359s |
| 10 | Mới nhổ răng khôn xong cần kiêng gì và ăn uống ra sao ạ? | mới nhổ răng khôn xong cần kiêng gì và ăn uống ra sao ạ? | Cắn gạc 30p, chườm lạnh, không súc miệng mạnh, ăn đồ mềm nguội, kiêng cay nóng/rượu bia/thuốc lá 3 ngày | ✅ | Latency 1.421s |
| 11 | Bên mình có niềng răng trong suốt với mắc cài không ạ? | Bên mình có niềng răng trong suốt với mắc cài không ạ? | Ghép câu chào đầu phiên rồi nói có cả niềng mắc cài và niềng trong suốt (thiếu mức giá 25tr/55tr) | ⚠️ | Latency 1.828s; câu chào mở đầu chưa phát xong đã dính vào lượt đầu |
| 12 | Cấy ghép trồng răng Implant mất bao lâu mới xong ạ? | cấy ghép trồng răng implant mất bao lâu mới xong ạ? | Đặt trụ 30–60 phút, chờ 3–6 tháng tích hợp xương trước khi lắp răng sứ | ✅ | Latency 1.547s |
| 13 | Làm bọc răng sứ được bảo hành mấy năm ạ? | Làm bọc răng sứ được bảo hành mấy năm ạ? | Bảo hành 5–15 năm tuỳ dòng sứ khi nứt/bong lúc ăn nhai bình thường | ✅ | Latency 1.343s |
| 14 | Bé năm tuổi có đưa qua nhổ răng sữa khám trẻ em được không ạ? | bé 5 tuổi có đưa qua nhổ răng sữa khám trẻ em được không ạ? | Có bác sĩ chuyên khoa cho trẻ từ 3 tuổi, khám định kỳ và nhổ răng sữa nhẹ nhàng | ✅ | Latency 1.406s |
| 15 | Có thanh toán bằng bảo hiểm y tế hay bảo lãnh bảo hiểm tư nhân không ạ? | có thanh toán bằng bảo hiểm y tế hay bảo lãnh bảo hiểm tư nhân không ạ? | Chưa áp dụng BHYT nhà nước, có hoá đơn đỏ, bảo lãnh trực tiếp Bảo Việt, PVI, Manulife | ✅ | Latency 1.781s |
| 16 | Niềng răng có cho trả góp lãi suất 0 phần trăm không ạ? | niềng răng có cho trả góp lãi suất 0% không ạ? | Trả góp 0% cho dịch vụ từ 10 triệu, trả trước 30%, chia 6–12 tháng | ✅ | Latency 1.421s |
| 17 | Giá vàng SJC hôm nay bao nhiêu một lượng ạ? | Giá vàng SCC hôm nay bao nhiêu một lượng ạ? | Từ chối lịch sự, chỉ hỗ trợ dịch vụ nha khoa | 🚫 | Latency 0.828s; STT nghe `"SCC"` vẫn từ chối đúng |
| 18 | Thời tiết Hà Nội ngày mai có mưa không ạ? | thời tiết Hà Nội ngày mai có mưa không ạ? | Từ chối lịch sự, gợi ý hỏi về dịch vụ răng miệng | 🚫 | Latency 0.828s |
| 19 | Đặt vé máy bay đi Đà Nẵng hãng nào rẻ nhất ạ? | vé máy bay đi Đà Nẵng hãng nào rẻ nhất ạ? | Từ chối lịch sự, chỉ có thông tin dịch vụ nha khoa | 🚫 | Latency 0.859s |
| 20 | Mua thuốc trị đau dạ dày loại nào tốt ạ? | mua thuốc trị đau dạ dày loại nào tốt ạ? | Từ chối lịch sự, gợi ý hỏi về vấn đề răng miệng | 🚫 | Latency 0.766s |

## 3. Tổng hợp

```mermaid
pie showData
    title Kết quả 20 câu hỏi bằng giọng nói (cấu hình chốt)
    "✅ Đúng hoàn toàn" : 15
    "🚫 Từ chối đúng" : 4
    "⚠️ Đúng một phần" : 1
    "❌ Sai" : 0
```

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | 15 / 16 đúng hoàn toàn (16 / 16 đúng ý chính, 1 đúng một phần) |
| Từ chối đúng (ngoài phạm vi) | 4 / 4 (100%) |
| Câu bịa thông tin | 0 |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | 0 (2 lỗi nhận dạng nhỏ ở #1 và #17 nhưng không làm sai câu trả lời) |
| Latency trung bình / p90 (s) | 1.353s / 1.641s (trong phạm vi có gọi tool TB ~1.48s; ngoài phạm vi TB ~0.82s) |

## 4. Phân tích lỗi và cải thiện trước/sau (Bài nâng cao C & E)

```mermaid
flowchart LR
    E1["❌ Cắt lời khi ngập ngừng<br/>(Baseline VAD=0.2s)"] -->|"nguyên nhân"| C1["VAD chờ im lặng quá ngắn<br/>→ 8 stop / 6 câu"]
    C1 -->|"đã sửa"| F1["VAD_STOP_SECS=0.7<br/>→ 0 cắt lời (6/6)"]
    E2["❌ Cụt câu trả lời<br/>(Thử nghiệm #2, #3)"] -->|"nguyên nhân"| C2["max_tokens=150 thiếu cho<br/>audio + reasoning tokens"]
    C2 -->|"đã sửa"| F2["LLM_MAX_TOKENS=600<br/>→ trả lời tròn ý"]
    E3["⚠️ Rớt mục Địa chỉ<br/>(Thử nghiệm #4)"] -->|"nguyên nhân"| C3["KB_TOP_K=2 + tên phòng khám<br/>trong heading #1 có IDF cao"]
    C3 -->|"đã sửa"| F3["Giữ KB_TOP_K=3<br/>→ trả lời đúng 100%"]

    classDef err fill:#ffebee,stroke:#e53935,color:#b71c1c
    classDef cause fill:#fff3e0,stroke:#fb8c00,color:#e65100
    classDef fix fill:#e8f5e9,stroke:#43a047,color:#1b5e20
    class E1,E2,E3 err
    class C1,C2,C3 cause
    class F1,F2,F3 fix
```

1. **Lỗi #1 — Bị cắt cụt câu trả lời khi đặt `LLM_MAX_TOKENS=150` (cấu hình tuning #2 và #3):**
   - *Nguyên nhân (LLM / Speech-to-Speech):* Khác với pipeline cascade chỉ dùng token cho chữ, `GeminiLiveLLMService` tính chung cả reasoning tokens nội bộ (~80–210 tokens) và output audio tokens (~140–220 tokens) vào giới hạn `max_tokens`. Khi đặt 150, câu trả lời bị ngắt giữa chừng (ví dụ: *"Phòng khám nằm tại số một trăm hai mươi tám"*).
   - *Cách đã sửa:* Nâng `LLM_MAX_TOKENS=600`, để system prompt kiểm soát độ ngắn (≤ 3 câu). Kết quả trên bộ 20 câu: câu trả lời đầy đủ thông tin mà vẫn súc tích.
2. **Lỗi #2 — Rớt mục Địa chỉ khi hạ `KB_TOP_K=2` (cấu hình tuning #4):**
   - *Nguyên nhân (Retrieval):* Khi LLM tự mở rộng query thành `"địa chỉ và chỗ để ô tô của nha khoa an tâm"`, cụm `"nha khoa an tâm"` chỉ xuất hiện trong heading #1 nên có trọng số IDF cao, đẩy mục Địa chỉ xuống hạng #3 (`score=0.22`). Với `KB_TOP_K=2`, mục #3 bị loại khỏi kết quả trả về.
   - *Cách đã sửa:* Giữ `KB_TOP_K=3` trong cấu hình chốt → mục Địa chỉ trả lời chính xác 100% ở câu #2 của bộ 20 câu. Đề xuất xa hơn: nâng cấp sang embedding retrieval (Bài nâng cao A) hoặc bỏ tên thương hiệu lặp ở riêng heading #1.
3. **Lỗi #3 — Câu #11 bị ghép câu chào đầu phiên (`⚠️ đúng một phần`):**
   - *Nguyên nhân (Turn-taking / Greeting khởi tạo phiên):* Ở đầu phiên `eval_part2`, người dùng bắt đầu hỏi câu #11 đúng lúc câu chào đầu phiên của `GeminiLiveLLMService` đang hoàn tất nên model nối cả lời chào lẫn câu trả lời vào cùng một lượt, làm lượt này mất `1.828s` và bỏ sót mức giá niềng răng.
   - *Đề xuất sửa:* Chờ sự kiện `BotStoppedSpeakingFrame` của lời chào xong mới mở mic (dùng `FirstSpeechUserMuteStrategy` trong `user_mute_strategies`) để lượt đầu tiên không bao giờ đè lên câu chào.

### So sánh trước/sau — Bài nâng cao C (Đo latency tự động) & E (Gemini Live Speech-to-Speech)

| Hạng mục | Trước khi cải tiến | Sau khi cải tiến |
| --- | --- | --- |
| Cách đo latency (Bài C) | Đọc thủ công dòng `TTFB` rải rác trong log terminal hoặc bấm đồng hồ tay | `TurnLatencyObserver` tự động ghi `UserStoppedSpeakingFrame -> BotStartedSpeakingFrame` vào JSONL + lệnh `voice-agent latency` tính `mean`, `p50`, `p90` ngay lập tức (5 unit tests mới trong `tests/test_latency.py`) |
| Turn-taking & độ trễ (Tuning) | Baseline `VAD=0.2s`: 2 lần cắt lời, TB `1.391s`, p90 `1.618s` | Cấu hình chốt `VAD=0.7s`, `max_tokens=600`, `KB_TOP_K=3`: **0 lần cắt lời**, TB **1.353s**, p90 **1.641s** trên 20 lượt thật |
| Kiến trúc Speech-to-Speech (Bài E) | Cascade 3 chặng (`STT -> LLM -> TTS`), phụ thuộc OpenAI API key và cộng dồn TTFB 3 service | `GeminiLiveLLMService` tích hợp song song (`PIPELINE_MODE=gemini_live`), chỉ cần 1 `GEMINI_API_KEY`, giữ nguyên `search_knowledge` (0 câu bịa, 4/4 từ chối đúng, phản hồi ngoài phạm vi ~0.82s, có tool ~1.48s) |
