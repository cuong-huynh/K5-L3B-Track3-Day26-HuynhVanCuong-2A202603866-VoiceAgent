"""Tests cho Bài nâng cao C: observer đo latency tự động và lệnh voice-agent latency."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
from pipecat.frames.frames import (
    BotStartedSpeakingFrame,
    TranscriptionFrame,
    UserStartedSpeakingFrame,
    UserStoppedSpeakingFrame,
)

from voice_agent.cli import main as cli_main
from voice_agent.latency import (
    TURN_LATENCY_EVENT,
    compute_latency_stats,
    extract_latencies,
    make_latency_observer,
)
from voice_agent.transcript import TranscriptLogger, read_transcript


def _push(frame, timestamp_ns: int):
    return SimpleNamespace(frame=frame, timestamp=timestamp_ns, first_push=True)


def test_compute_latency_stats_empty_returns_none():
    assert compute_latency_stats([]) is None


def test_compute_latency_stats_single_and_multiple():
    one = compute_latency_stats([1.25])
    assert one is not None
    assert one.count == 1 and one.mean == 1.25 and one.p90 == 1.25

    stats = compute_latency_stats([1.0, 2.0, 1.5, 3.0, 2.5])
    assert stats is not None
    assert stats.count == 5
    assert stats.mean == 2.0
    assert stats.p50 == 2.0
    assert stats.p90 == pytest.approx(2.8, abs=1e-3)
    assert stats.min == 1.0
    assert stats.max == 3.0


async def test_latency_observer_records_turn_and_ignores_greeting(tmp_path: Path):
    log = TranscriptLogger("sess01", log_dir=tmp_path)
    obs = make_latency_observer(log)

    # Câu chào lúc vừa kết nối (chưa có UserStoppedSpeakingFrame) → không ghi latency.
    await obs.on_push_frame(_push(BotStartedSpeakingFrame(), 1_000_000_000))
    assert not log.path.exists()

    # Lượt 1: người dùng ngừng nói tại 2.0s, bot bắt đầu nói tại 3.45s → 1.45s.
    await obs.on_push_frame(_push(UserStoppedSpeakingFrame(), 2_000_000_000))
    await obs.on_push_frame(_push(BotStartedSpeakingFrame(), 3_450_000_000))

    # Lượt 2: người dùng ngừng tạm tại 5.0s, nói tiếp tại 5.2s, ngừng hẳn tại 6.0s, bot nói 7.2s.
    await obs.on_push_frame(_push(UserStoppedSpeakingFrame(), 5_000_000_000))
    await obs.on_push_frame(_push(UserStartedSpeakingFrame(), 5_200_000_000))
    await obs.on_push_frame(_push(UserStoppedSpeakingFrame(), 6_000_000_000))
    await obs.on_push_frame(_push(BotStartedSpeakingFrame(), 7_200_000_000))

    rows = read_transcript(log.path)
    assert len(rows) == 2
    assert all(r["event"] == TURN_LATENCY_EVENT for r in rows)
    assert [r["turn"] for r in rows] == [1, 2]
    assert extract_latencies(log.path) == [1.45, 1.2]


def test_cli_latency_command_reads_glob(tmp_path: Path, capsys):
    log1 = TranscriptLogger("a1", log_dir=tmp_path)
    log1.write("user", "giờ mở cửa")
    log1.write("metric", "turn_latency=1.200s", event=TURN_LATENCY_EVENT, turn=1, latency_s=1.2)
    log1.write("metric", "turn_latency=1.800s", event=TURN_LATENCY_EVENT, turn=2, latency_s=1.8)

    log2 = TranscriptLogger("a2", log_dir=tmp_path)
    log2.write("metric", "turn_latency=2.400s", event=TURN_LATENCY_EVENT, turn=1, latency_s=2.4)

    code = cli_main(["latency", str(tmp_path / "transcript-*.jsonl")])
    out = capsys.readouterr().out
    assert code == 0
    assert "mean=1.800s" in out
    assert "p90=2.280s" in out


def test_cli_latency_missing_files_returns_error(tmp_path: Path, capsys):
    code = cli_main(["latency", str(tmp_path / "khong-ton-tai-*.jsonl")])
    assert code == 1
    assert "Không tìm thấy" in capsys.readouterr().out


async def test_latency_observer_records_user_transcription_in_realtime_mode(tmp_path: Path):
    log = TranscriptLogger("sess02", log_dir=tmp_path)
    obs = make_latency_observer(log, record_user_transcription=True)
    await obs.on_push_frame(
        _push(TranscriptionFrame(text="Giờ mở cửa Chủ nhật?", user_id="", timestamp=""), 1_000_000)
    )
    rows = read_transcript(log.path)
    assert len(rows) == 1
    assert rows[0]["role"] == "user"
    assert rows[0]["text"] == "Giờ mở cửa Chủ nhật?"
