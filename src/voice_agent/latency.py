"""Đo latency tự động cho từng lượt hội thoại (Bài nâng cao C).

Ghi thời điểm ``UserStoppedSpeakingFrame`` và ``BotStartedSpeakingFrame`` qua
Pipecat ``BaseObserver``, tính latency (giây) và lưu vào file transcript JSONL.

Các hàm đọc và tính thống kê (``extract_latencies``, ``compute_latency_stats``)
thuần Python, không import Pipecat để lệnh ``voice-agent latency`` chạy nhanh.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from loguru import logger

from .transcript import TranscriptLogger, read_transcript

if TYPE_CHECKING:
    from pipecat.observers.base_observer import BaseObserver

TURN_LATENCY_EVENT = "turn_latency"


@dataclass(frozen=True)
class LatencyStats:
    count: int
    mean: float
    p50: float
    p90: float
    min: float
    max: float


def percentile(sorted_values: list[float], p: float) -> float:
    """Tính phân vị p (0..100) theo nội suy tuyến tính trên danh sách đã sắp xếp."""
    if not sorted_values:
        raise ValueError("Danh sách rỗng")
    if len(sorted_values) == 1:
        return sorted_values[0]
    rank = (p / 100.0) * (len(sorted_values) - 1)
    lo = math.floor(rank)
    hi = math.ceil(rank)
    if lo == hi:
        return sorted_values[lo]
    weight = rank - lo
    return sorted_values[lo] * (1.0 - weight) + sorted_values[hi] * weight


def compute_latency_stats(values: list[float]) -> LatencyStats | None:
    """Trả về thống kê latency (giây), hoặc None nếu chưa có mẫu nào."""
    if not values:
        return None
    ordered = sorted(values)
    return LatencyStats(
        count=len(ordered),
        mean=round(sum(ordered) / len(ordered), 3),
        p50=round(percentile(ordered, 50), 3),
        p90=round(percentile(ordered, 90), 3),
        min=round(ordered[0], 3),
        max=round(ordered[-1], 3),
    )


def extract_latencies(path: Path) -> list[float]:
    """Đọc các giá trị ``latency_s`` đã ghi trong một file transcript JSONL."""
    latencies: list[float] = []
    for row in read_transcript(path):
        val = row.get("latency_s")
        if row.get("event") == TURN_LATENCY_EVENT and isinstance(val, (int, float)):
            latencies.append(float(val))
    return latencies


def make_latency_observer(
    transcript: TranscriptLogger, *, record_user_transcription: bool = False
) -> BaseObserver:
    """Tạo Pipecat observer ghi latency (UserStoppedSpeaking -> BotStartedSpeaking).

    Khi ``record_user_transcription=True`` (chế độ realtime như Gemini Live, nơi
    ``TranscriptionFrame`` về sau ``on_user_turn_stopped``), observer ghi thêm
    nội dung người dùng nói vào transcript JSONL.
    """
    from pipecat.frames.frames import (
        BotStartedSpeakingFrame,
        TranscriptionFrame,
        UserStartedSpeakingFrame,
        UserStoppedSpeakingFrame,
    )
    from pipecat.observers.base_observer import BaseObserver, FramePushed

    class TurnLatencyObserver(BaseObserver):
        def __init__(self, log: TranscriptLogger) -> None:
            super().__init__(observe_every_push=False)
            self._transcript = log
            self._user_stopped_ns: int | None = None
            self._user_stopped_ts: float | None = None
            self._turn = 0
            self.latencies: list[float] = []

        async def on_push_frame(self, data: FramePushed) -> None:
            frame = data.frame
            ts_ns = data.timestamp if data.timestamp > 0 else time.monotonic_ns()

            if record_user_transcription and isinstance(frame, TranscriptionFrame):
                text = (frame.text or "").strip()
                if text:
                    self._transcript.write("user", text)
                return

            if isinstance(frame, UserStartedSpeakingFrame):
                # Người dùng nói tiếp trước khi bot bắt đầu trả lời → đo lại từ lần dừng mới.
                self._user_stopped_ns = None
                self._user_stopped_ts = None
                return

            if isinstance(frame, UserStoppedSpeakingFrame):
                self._user_stopped_ns = ts_ns
                self._user_stopped_ts = round(time.time(), 3)
                return

            if isinstance(frame, BotStartedSpeakingFrame) and self._user_stopped_ns is not None:
                latency_s = max(0.0, round((ts_ns - self._user_stopped_ns) / 1_000_000_000, 3))
                self._turn += 1
                self.latencies.append(latency_s)
                self._transcript.write(
                    "metric",
                    f"turn_latency={latency_s:.3f}s",
                    event=TURN_LATENCY_EVENT,
                    turn=self._turn,
                    user_stopped_ts=self._user_stopped_ts,
                    bot_started_ts=round(time.time(), 3),
                    latency_s=latency_s,
                )
                logger.info(
                    "Turn {} latency (UserStop -> BotStart): {:.3f}s",
                    self._turn,
                    latency_s,
                )
                self._user_stopped_ns = None
                self._user_stopped_ts = None

    return TurnLatencyObserver(transcript)
