#!/usr/bin/env python3
"""자컨 감성 배경음악(BGM) + "뿅" 효과음을 numpy로 합성해 WAV로 저장.

외부 음원(저작권) 없이 밝은 C장조 팝 루프를 직접 만든다.
사용: python tools/build_bgm.py  ->  assets/bgm.wav
"""
from pathlib import Path
import wave

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "bgm.wav"

SR = 44100
DUR = 15.04
BPM = 124.0
BEAT = 60.0 / BPM          # 한 박 길이(초)
BAR = BEAT * 4             # 한 마디

# 자막이 바뀌는 지점 — "뿅" 효과음을 찍을 위치
CUE_TIMES = [0.0, 2.5, 4.7, 7.6, 10.5, 13.0]

N = int(SR * DUR)
t_all = np.arange(N) / SR


def semitone(freq: float, n: int) -> float:
    return freq * (2 ** (n / 12))


# 음이름 -> 주파수 (A4=440)
A4 = 440.0
NOTE = {
    "C4": semitone(A4, -9), "D4": semitone(A4, -7), "E4": semitone(A4, -5),
    "F4": semitone(A4, -4), "G4": semitone(A4, -2), "A4": A4, "B4": semitone(A4, 2),
    "C5": semitone(A4, 3), "D5": semitone(A4, 5), "E5": semitone(A4, 7),
    "F5": semitone(A4, 8), "G5": semitone(A4, 10), "A5": semitone(A4, 12),
    "C6": semitone(A4, 15),
}


def place(buf: np.ndarray, sig: np.ndarray, start_t: float) -> None:
    """buf의 start_t 위치에 sig를 더한다(길이 초과분은 자름)."""
    s = int(start_t * SR)
    e = min(s + len(sig), len(buf))
    if s >= len(buf):
        return
    buf[s:e] += sig[: e - s]


def pluck(freq: float, dur: float, gain: float = 0.5) -> np.ndarray:
    """밝은 플럭(삼각파 + 배음)에 빠른 감쇠 엔벨로프."""
    n = int(SR * dur)
    t = np.arange(n) / SR
    wave_ = (
        0.6 * np.sign(np.sin(2 * np.pi * freq * t))  # 살짝 각진 톤
        * (2 / np.pi) * np.arcsin(np.sin(2 * np.pi * freq * t))  # triangle-ish
        + 0.35 * np.sin(2 * np.pi * freq * t)
        + 0.12 * np.sin(2 * np.pi * 2 * freq * t)
    )
    env = np.exp(-t * 7.0)
    atk = np.minimum(t / 0.004, 1.0)
    return (wave_ * env * atk * gain).astype(np.float32)


def bell(freq: float, dur: float, gain: float = 0.5) -> np.ndarray:
    """멜로디용 벨/마림바 톤."""
    n = int(SR * dur)
    t = np.arange(n) / SR
    wave_ = (
        np.sin(2 * np.pi * freq * t)
        + 0.5 * np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t * 6)
        + 0.25 * np.sin(2 * np.pi * 3 * freq * t) * np.exp(-t * 9)
    )
    env = np.exp(-t * 3.2)
    atk = np.minimum(t / 0.005, 1.0)
    return (wave_ * env * atk * gain).astype(np.float32)


def kick(gain: float = 0.9) -> np.ndarray:
    dur = 0.14
    t = np.arange(int(SR * dur)) / SR
    f = 120 * np.exp(-t * 30) + 48         # 피치 다운
    sig = np.sin(2 * np.pi * f * t) * np.exp(-t * 16)
    return (sig * gain).astype(np.float32)


def hat(gain: float = 0.22) -> np.ndarray:
    dur = 0.035
    t = np.arange(int(SR * dur)) / SR
    noise = np.random.uniform(-1, 1, len(t))
    noise = np.diff(noise, prepend=0)      # 고역 강조(밝은 틱)
    env = np.exp(-t * 120)
    return (noise * env * gain).astype(np.float32)


def pop(start_t: float, gain: float = 0.55) -> np.ndarray:
    """'뿅' 상승 스윕 + 반짝임."""
    dur = 0.16
    t = np.arange(int(SR * dur)) / SR
    f = 520 + (1450 - 520) * (t / dur) ** 0.6
    sweep = np.sin(2 * np.pi * f * t) * np.exp(-t * 12)
    sparkle = 0.4 * np.sin(2 * np.pi * 2100 * t) * np.exp(-t * 22)
    return ((sweep + sparkle) * gain).astype(np.float32)


def build() -> np.ndarray:
    chords_pluck = np.zeros(N, dtype=np.float32)
    melody = np.zeros(N, dtype=np.float32)
    drums = np.zeros(N, dtype=np.float32)
    sfx = np.zeros(N, dtype=np.float32)

    # I–V–vi–IV (C–G–Am–F), 한 마디씩 두 바퀴 = 8마디
    prog = [
        ["C4", "E4", "G4", "C5"],
        ["G4", "B4", "D5", "G5"],
        ["A4", "C5", "E5", "A5"],
        ["F4", "A4", "C5", "F5"],
    ]
    n_bars = int(np.ceil(DUR / BAR))
    for b in range(n_bars):
        chord = prog[b % 4]
        bar_t = b * BAR
        # 8분음표 아르페지오
        for i in range(8):
            note = chord[i % len(chord)]
            place(chords_pluck, pluck(NOTE[note], BEAT * 0.55, 0.34),
                  bar_t + i * (BEAT / 2))
        # 드럼: 킥(1,3박), 하이햇(8분 오프비트)
        place(drums, kick(), bar_t + 0 * BEAT)
        place(drums, kick(), bar_t + 2 * BEAT)
        for i in range(8):
            if i % 2 == 1:
                place(drums, hat(), bar_t + i * (BEAT / 2))

    # 밝은 멜로디 모티프(마디별 시작에 벨 톤)
    motif = [
        ("E5", 0.0, 1.0), ("G5", 1.5, 0.5), ("C6", 2.0, 1.5),
        ("D5", 4.0, 1.0), ("G5", 5.0, 1.0), ("B4", 6.0, 1.0),
        ("C5", 8.0, 1.0), ("E5", 9.0, 1.0), ("A5", 10.0, 1.5),
        ("F5", 12.0, 1.0), ("A5", 13.0, 1.0), ("G5", 14.0, 1.0),
    ]
    for name, beat_pos, beats in motif:
        place(melody, bell(NOTE[name], BEAT * beats * 0.95, 0.4), beat_pos * BEAT)

    # "뿅" 효과음
    for ct in CUE_TIMES:
        place(sfx, pop(ct), ct)

    mix = (
        0.85 * chords_pluck
        + 0.85 * melody
        + 0.9 * drums
        + 0.9 * sfx
    )

    # 부드러운 페이드 인/아웃
    fade = int(0.12 * SR)
    mix[:fade] *= np.linspace(0, 1, fade)
    mix[-fade:] *= np.linspace(1, 0, fade)

    # 소프트 리미터 + 정규화
    peak = np.max(np.abs(mix)) or 1.0
    mix = mix / peak * 0.95
    mix = np.tanh(mix * 1.2) / np.tanh(1.2)   # 살짝 압축
    mix = mix / (np.max(np.abs(mix)) or 1.0) * 0.92
    return mix.astype(np.float32)


def main() -> None:
    mono = build()
    stereo = np.stack([mono, mono], axis=1)   # 간단 스테레오
    pcm = np.clip(stereo, -1, 1)
    pcm16 = (pcm * 32767).astype(np.int16)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm16.tobytes())
    print(f"OK -> {OUT}  ({OUT.stat().st_size/1024:.0f} KB, {DUR:.2f}s)")


if __name__ == "__main__":
    main()
