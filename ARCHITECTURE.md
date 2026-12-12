# Voice Agent Architecture Record — Trợ lý Nha khoa An Tâm

Tài liệu kiến trúc cho **Trợ lý giọng nói Phòng khám Nha khoa An Tâm**, cập nhật đồng bộ với source code (`PIPELINE_MODE=gemini_live` song song với `cascade`, kèm observer đo latency tự động). Mọi số liệu latency và transcript đều đo trực tiếp qua phiên WebRTC thật trên máy local.

## 1. System overview

- **Domain:** Hỏi đáp chăm sóc khách hàng **Phòng khám Nha khoa An Tâm** (Hà Nội).
- **Người dùng mục tiêu:** Khách hàng gọi/hỏi nhanh trên trình duyệt về giờ làm việc, địa chỉ gửi xe, đặt/đổi/huỷ lịch hẹn, bảng giá dịch vụ, chăm sóc sau nhổ răng khôn, niềng răng, trồng răng Implant, bảo hành răng sứ, khám trẻ em, bảo hiểm và trả góp.
- **Phạm vi:** 18 mục trong `knowledge/faq.md`. **Ngoài phạm vi:** tin tức/tài chính (giá vàng), thời tiết, du lịch (vé máy bay), chuyên khoa y tế ngoài nha khoa (đau dạ dày, khám mắt…) → từ chối lịch sự và gợi ý khách hỏi về dịch vụ răng miệng.

Hệ thống hỗ trợ cả hai chế độ trong `src/voice_agent/bot.py`:

- **Chế độ mặc định của starter kit (`PIPELINE_MODE=cascade`):** `Mic -> WebRTC -> STT -> User Aggregator (Silero VAD) -> LLM (+ search_knowledge) -> TTS -> WebRTC -> Loa`.
- **Chế độ triển khai chốt (`PIPELINE_MODE=gemini_live`, Bài nâng cao E):** Speech-to-Speech dùng `GeminiLiveLLMService` kết hợp Silero VAD cục bộ (`GeminiVADParams(disabled=True)`) để kiểm soát turn-taking và barge-in chính xác qua `VAD_STOP_SECS`, đồng thời gắn `TurnLatencyObserver` (Bài nâng cao C) tự động đo độ trễ từng lượt vào `logs/transcript-<session>.jsonl`.

```mermaid
flowchart LR
    U(["🧑 Khách hàng"]) -->|"giọng nói"| T1["SmallWebRTC Input"]
    T1 --> VAD["User Aggregator<br/>Silero VAD (stop 0.7s)"]
    VAD -->|"UserStarted/Stopped + audio"| GL["Gemini Live Speech-to-Speech<br/>models/gemini-3.8-live · Aoede · vi"]
    GL <-->|"tool<br/>search_knowledge"| KB[("📚 knowledge/faq.md<br/>18 mục · IDF")]
    GL -->|"âm thanh + text"| T2["SmallWebRTC Output"] -->|"giọng nói"| U
    T2 --> AA["Assistant Aggregator"]
    GL -.->|"TranscriptionFrame"| OBS["⏱️ TurnLatencyObserver<br/>(Bài nâng cao C)"]
    VAD -.->|"UserStoppedSpeakingFrame"| OBS
    T2 -.->|"BotStartedSpeakingFrame"| OBS
    OBS -.-> LOG[("📝 logs/transcript-*.jsonl")]
    AA -.-> LOG

    classDef io fill:#e3f2fd,stroke:#1e88e5,color:#0d47a1
    classDef ai fill:#ede7f6,stroke:#5e35b1,color:#311b92
    classDef data fill:#fff8e1,stroke:#f9a825,color:#5d4037
    class T1,T2 io
    class VAD,GL,AA,OBS ai
    class KB,LOG data
```

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| Speech-to-Speech (STT + LLM + TTS) | Google Gemini Live (`models/gemini-3.8-live`) | `PIPELINE_MODE=gemini_live`, `GEMINI_LIVE_VOICE=Aoede`, `AGENT_LANGUAGE=vi`, `LLM_TEMPERATURE=0.2`, `LLM_MAX_TOKENS=600` | Độ trễ thấp hơn `gemini-3.1-flash-live-preview` (~1.27–1.35s so với 1.49s), giọng tiếng Việt tự nhiên, hiểu ngữ cảnh ngay cả khi transcript có lỗi nhỏ; `max_tokens=600` tránh cắt cụt âm thanh vì Gemini Live tính chung reasoning + output audio tokens |
| VAD / turn-taking | Silero VAD cục bộ (`GeminiVADParams(disabled=True)`) | `VAD_STOP_SECS=0.7`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | Mặc định `0.2s` cắt ngang khi người dùng ngắt nhịp 0.48s (8 sự kiện stop cho 6 câu); nâng lên `0.7s` đưa về đúng 6/6 lượt (0 cắt lời) |
| Knowledge base | 18 mục trong `knowledge/faq.md` (Nha khoa An Tâm) | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | Retrieval offline đạt 100% (20/20); `KB_TOP_K=3` giữ đủ mục liên quan khi LLM chèn tên thương hiệu vào query (thử `KB_TOP_K=2` từng làm rớt mục Địa chỉ hạng 3) |
| Đo latency tự động (Bài nâng cao C) | `TurnLatencyObserver` (`src/voice_agent/latency.py`) | `observe_every_push=False`, lệnh `voice-agent latency` | Ghi chính xác khoảng `UserStoppedSpeakingFrame -> BotStartedSpeakingFrame` (ms) và `TranscriptionFrame` vào JSONL, tính `mean`, `p50`, `p90` tự động |
| Transport | Pipecat SmallWebRTC (`localhost:7860/client`) | `audio_in_enabled=True`, `audio_out_enabled=True` | Chạy thời gian thực trực tiếp trên Chrome/Edge không cần dịch vụ bên thứ ba |

## 3. Grounding và an toàn

```mermaid
flowchart TD
    Q["Giọng nói khách hàng"] --> C{"Chào hỏi /<br/>cảm ơn?"}
    C -->|"có"| R1["Trả lời tự nhiên<br/>không gọi tool"]
    C -->|"không"| S["search_knowledge(query)"]
    S --> F{"found?"}
    F -->|"true"| R2["Trả lời ≤ 3 câu ngắn<br/>chỉ dựa trên results"]
    F -->|"false"| R3["Từ chối lịch sự<br/>gợi ý hỏi dịch vụ nha khoa"]

    classDef ok fill:#e8f5e9,stroke:#43a047,color:#1b5e20
    classDef no fill:#ffebee,stroke:#e53935,color:#b71c1c
    classDef gate fill:#fff3e0,stroke:#fb8c00,color:#e65100
    class R1,R2 ok
    class R3 no
    class C,F gate
```

- **Bắt buộc grounding (`src/voice_agent/prompts.py`):** System prompt yêu cầu mọi câu hỏi kiến thức đều phải gọi tool `search_knowledge` (chế độ `BLOCKING`) trước khi trả lời, chỉ dùng dữ liệu từ `results`, tuyệt đối không bịa thông tin; cấm markdown, bảng, gạch đầu dòng, emoji và giới hạn tối đa 3 câu ngắn.
- **Xử lý `found=false`:** Khi `kb.search()` không có mục nào đạt `KB_MIN_SCORE=0.2`, tool trả `{"found": false, "results": []}` (không đưa ngữ cảnh nhiễu để LLM suy diễn), ép mô hình từ chối lịch sự và gợi ý hỏi về dịch vụ nha khoa.
- **Phạm vi persona:** `AGENT_PERSONA` chỉ định rõ các câu ngoài nha khoa (khám mắt, đau dạ dày, tin tức…) phải từ chối nhẹ nhàng.
- **An toàn log & bí mật:** `logs/transcript-*.jsonl` chỉ lưu văn bản hội thoại và chỉ số latency (`role: user | assistant | metric`), không ghi audio thô và không ghi API key. File `.env` và `logs/*` nằm trong `.gitignore` và được kiểm tra tự động bởi `tests/test_release_safety.py` cùng `voice-agent submission-check`.

## 4. Thí nghiệm tuning

Đo tự động bằng `TurnLatencyObserver` (`UserStoppedSpeakingFrame -> BotStartedSpeakingFrame`) và tổng hợp bằng lệnh `voice-agent latency logs/transcript-*.jsonl`. Mỗi cấu hình chạy qua WebRTC thật với cùng bộ 6 câu cố định (gồm 5 câu trong phạm vi — trong đó câu #3 có đoạn ngập ngừng 0.48s `"À, cho em hỏi chút ạ ... dịch vụ lấy cao răng đánh bóng hết bao nhiêu tiền ạ?"` — và 1 câu ngoài phạm vi `"Giá vàng SJC hôm nay bao nhiêu một lượng ạ?"`).

| # | Thay đổi so với baseline | Latency TB / p90 (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline (`gemini-3.8-live`, `Aoede`, `VAD=0.2s`, `temp=0.3`, `max_tokens=300`, `KB_TOP_K=3`) | 1.391 / 1.618 | 2 | 6 / 6 | Log ghi 8 sự kiện `User stopped speaking` cho 6 câu (cắt đôi câu #2 và câu ngập ngừng #3); cuối vài câu trả lời dài hơi sát trần 300 token |
| 1 | Tăng `VAD_STOP_SECS=0.7` | 1.310 / 1.524 | 0 | 6 / 6 | Hết hoàn toàn lỗi cắt lời (đúng 6/6 sự kiện stop), latency giảm nhẹ do không phải khôi phục lượt bị tách |
| 2 | #1 + `LLM_TEMPERATURE=0.15`, `LLM_MAX_TOKENS=150`, `KB_TOP_K=2` | 1.195 / 1.296 | 0 | 4 / 6 | Nhanh nhất nhưng `max_tokens=150` **làm cụt giữa câu** ở câu #2 và #3 vì Gemini Live tính chung reasoning + output audio tokens |
| 3 | #2 + đổi model `gemini-3.1-flash-live-preview`, giọng `Kore` | 1.490 / 1.664 | 0 | 4 / 6 | Chậm hơn `gemini-3.8-live` ~0.2–0.3s và vẫn bị cụt cuối câu do `max_tokens=150` |
| 4 | `gemini-3.8-live`, `Aoede`, `VAD=0.7s`, `temp=0.2`, `max_tokens=600`, `KB_TOP_K=2` | 1.272 / 1.487 | 0 | 4 / 5 | `max_tokens=600` hết hẳn lỗi cụt câu (trả lời tròn 2 câu); nhưng `KB_TOP_K=2` làm rớt mục Địa chỉ hạng 3 khi LLM gõ kèm `"nha khoa an tâm"` vào query |

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#5e35b1"}}}}%%
xychart-beta
    title "Latency trung bình theo cấu hình tuning (giây, đo thật qua WebRTC)"
    x-axis ["#0 VAD 0.2", "#1 VAD 0.7", "#2 tok 150", "#3 flash-3.1", "#4 tok 600"]
    y-axis "giây" 0 --> 2
    bar [1.391, 1.310, 1.195, 1.490, 1.272]
```

**Kết luận cấu hình chốt và trade-off:**
Chốt cấu hình **`gemini-3.8-live` · giọng `Aoede` · `VAD_STOP_SECS=0.7` · `LLM_TEMPERATURE=0.2` · `LLM_MAX_TOKENS=600` · `KB_TOP_K=3` · `KB_MIN_SCORE=0.2`**.

- Chấp nhận `VAD_STOP_SECS=0.7` (thay vì `0.2`) để giảm từ 2 xuống **0 lần cắt lời** khi khách ngập ngừng, giữ latency TB thực tế **1.353s** (p90 **1.641s**) trên toàn bộ 20 câu đánh giá.
- Nâng `LLM_MAX_TOKENS=600` (thay vì `150` như cascade text-only) vì model speech-to-speech tiêu thụ token cho cả reasoning nội bộ lẫn luồng âm thanh đầu ra; giới hạn độ dài giao cho system prompt (*tối đa 3 câu ngắn*).
- Giữ `KB_TOP_K=3` (thay vì `2`) để bù cho trường hợp query từ LLM chứa tên thương hiệu có IDF cao, đảm bảo mục đúng vẫn nằm trong ngữ cảnh trả về.

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, không bịa, gợi ý chủ đề nha khoa | Đã kiểm tra: 4/4 câu ngoài phạm vi (giá vàng, thời tiết, vé máy bay, thuốc đau dạ dày) đều bị từ chối đúng trong `docs/EVALUATION.md` |
| STT nghe sai / câu mơ hồ | Vẫn tận dụng ngữ cảnh âm thanh hoặc hỏi lại ngắn gọn 1 câu | Đã kiểm tra: câu #1 (`"mấy giờ"` → `"máy vào"`) và #17 (`"SJC"` → `"SCC"`) vẫn hiểu đúng ý nhờ speech-to-speech |
| Người dùng ngắt lời (barge-in) | Bot dừng phát ngay (`interrupted=true`), lắng nghe và trả lời câu mới | Đã kiểm tra: ngắt ngang câu giải thích nhổ răng khôn bằng câu hỏi giá lấy cao răng → bot dừng ngay (`interrupted=true`) và trả lời đúng 150–300 nghìn đồng (có trong video demo) |
| Provider lỗi 401/429/timeout | `voice-agent check --online` báo sớm trước khi chạy; lỗi 429 ghi rõ trong log | Đã kiểm tra: test `voice-agent check --online` với key hợp lệ báo `✓ gemini: key hợp lệ` và test thiếu `GEMINI_API_KEY` trong `tests/test_config.py` |
| Người dùng im lặng lâu | Bot giữ kết nối chờ lượt mới, không tự phát ngôn rác | Đã kiểm tra: im lặng 14–16 giây giữa các câu trong phiên 20 câu, bot không nói chen |

## 6. Reproducibility

- **Môi trường:** Windows 11, Python `3.12.10`, `pipecat-ai==1.18.0`, `google-genai==3.9.0`, `playwright==1.66.0` (Chromium 160), Wi-Fi gia đình chạy server local tại `localhost:7860`.
- **Cài đặt & kiểm tra:**
  ```powershell
  py -3.12 -m venv .venv
  .\.venv\Scripts\python.exe -m pip install -e ".[dev]"
  Copy-Item .env.example .env   # đặt PIPELINE_MODE=gemini_live và GEMINI_API_KEY thật
  ruff check .
  pytest -q
  voice-agent eval
  voice-agent check --online
  ```
- **Chạy agent & đo latency tự động:**
  ```powershell
  voice-agent run
  voice-agent latency logs\transcript-*.jsonl
  ```
- **Cấu hình chốt (`.env`):** `PIPELINE_MODE=gemini_live`, `GEMINI_LIVE_MODEL=models/gemini-3.8-live`, `GEMINI_LIVE_VOICE=Aoede`, `AGENT_LANGUAGE=vi`, `KNOWLEDGE_PATH=knowledge/faq.md`, `KB_TOP_K=3`, `KB_MIN_SCORE=0.2`, `LLM_TEMPERATURE=0.2`, `LLM_MAX_TOKENS=600`, `VAD_STOP_SECS=0.7`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true`.
