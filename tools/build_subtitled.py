#!/usr/bin/env python3
"""자컨 감성 자막 + 캠코더 오버레이를 영상에 하드섭(burn-in)해서 mp4로 뽑는 스크립트.

사용: python tools/build_subtitled.py
결과: assets/jacontent_subtitled.mp4
"""
import subprocess
from pathlib import Path

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets" / "jacontent.mp4"
OUT = ROOT / "assets" / "jacontent_subtitled.mp4"
ASS = ROOT / "assets" / "jacontent.ass"
FONTS_DIR = ROOT / "assets" / "fonts"
BGM = ROOT / "assets" / "bgm.wav"   # 있으면 원본 오디오와 믹싱 (tools/build_bgm.py)

W, H = 768, 1168
DUR = 15.04

# 장면 흐름에 맞춘 자컨 자막 (시작, 끝, 텍스트)
CUES = [
    (0.0, 2.5, "안녕 얘들아~ 오늘도\\N브이로그 시작! 💼✨"),
    (2.5, 4.7, "잠깐만.. 저기\\N수영장 아니야?! 👀"),
    (4.7, 7.6, "여름이니까~\\N과감하게 고고 🌴"),
    (7.6, 10.5, "물장구 치는 중 ㅋㅋㅋ\\N발 완전 시원해 💦"),
    (10.5, 13.0, "오늘 컨디션 최고!\\N엄지 척 👍😆"),
    (13.0, DUR, "행복 그 자체..\\N다음편도 봐줘! 💗"),
]

TITLE = "🌴 여름 자컨 VLOG"
EP = "  EP.01 · 오늘의 하루  "
DATE = "📷 2026.07.24"


def cs(t: float) -> str:
    """초 -> ASS 타임스탬프 h:mm:ss.cc"""
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def build_ass() -> str:
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Jua,60,&H00FFFFFF,&H000000FF,&H00A25FFF,&H96000000,0,0,0,0,100,100,0,0,1,6,3,2,50,50,150,1
Style: Title,Jua,80,&H00FFFFFF,&H000000FF,&H00A25FFF,&H00000000,0,0,0,0,100,100,0,0,1,7,3,5,0,0,0,1
Style: Pill,Jua,34,&H003A2A5A,&H00000000,&H00000000,&H007AF2FF,0,0,0,0,100,100,0,0,3,0,0,5,0,0,0,1
Style: Rec,Jua,34,&H003B3BFF,&H00000000,&H64000000,&H64000000,0,0,0,0,100,100,0,0,1,2,2,7,0,0,0,1
Style: Tc,Jua,32,&H00FFFFFF,&H00000000,&H64000000,&H64000000,0,0,0,0,100,100,0,0,1,2,2,9,0,0,0,1
Style: Stamp,Jua,34,&H007AE2FF,&H00000000,&H82000000,&H82000000,0,0,0,0,100,100,0,0,1,2,2,1,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []

    # 자막 (팝 인 애니메이션 + 페이드)
    for a, b, text in CUES:
        eff = "{\\fad(120,120)\\t(0,180,\\fscx108\\fscy108)\\t(180,320,\\fscx100\\fscy100)}"
        lines.append(f"Dialogue: 2,{cs(a)},{cs(b)},Cap,,0,0,0,,{eff}{text}")

    # 인트로 타이틀 카드 (0.2~2.2s, 살짝 기울임)
    lines.append(
        f"Dialogue: 4,{cs(0.2)},{cs(2.2)},Title,,0,0,0,,"
        f"{{\\an5\\pos({W//2},470)\\frz3\\fad(300,350)}}{TITLE}"
    )
    lines.append(
        f"Dialogue: 4,{cs(0.35)},{cs(2.2)},Pill,,0,0,0,,"
        f"{{\\an5\\pos({W//2},560)\\frz-2\\fad(300,350)}}{EP}"
    )

    # 캠코더 REC 점멸 (0.6s on / 0.4s off)
    t = 0.0
    while t < DUR:
        on_end = min(t + 0.6, DUR)
        lines.append(
            f"Dialogue: 5,{cs(t)},{cs(on_end)},Rec,,0,0,0,,"
            f"{{\\pos(30,30)}}● REC"
        )
        t += 1.0

    # 라이브 타임코드 (우상단, 1초 단위) + 날짜
    sec = 0
    while sec <= int(DUR):
        a = sec
        b = min(sec + 1, DUR)
        lines.append(
            f"Dialogue: 5,{cs(a)},{cs(b)},Tc,,0,0,0,,"
            f"{{\\pos({W-30},34)}}00:{sec:02d}"
        )
        sec += 1

    # 날짜 스탬프 (좌하단, 전체 구간)
    lines.append(
        f"Dialogue: 5,{cs(0)},{cs(DUR)},Stamp,,0,0,0,,"
        f"{{\\pos(30,{H-30})}}{DATE}"
    )

    return head + "\n".join(lines) + "\n"


def main() -> None:
    FONTS_DIR.mkdir(parents=True, exist_ok=True)
    ASS.write_text(build_ass(), encoding="utf-8")
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    # 자막 하드섭 + 살짝 비비드 필터(자컨 톤)
    vfilter = (
        f"subtitles={ASS.as_posix()}:fontsdir={FONTS_DIR.as_posix()},"
        "eq=saturation=1.22:contrast=1.05:brightness=0.02,"
        "vignette=PI/5"
    )

    common = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-i", SRC.as_posix(),
    ]
    venc = [
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-profile:v", "high",
        "-c:a", "aac", "-b:a", "160k",
        "-movflags", "+faststart",
    ]

    if BGM.exists():
        # BGM 믹싱: 원본 앰비언스는 낮게, 합성 BGM을 메인으로
        fc = (
            f"[0:v]{vfilter}[v];"
            "[0:a]volume=0.7[oa];"
            "[1:a]volume=0.32[bg];"
            "[oa][bg]amix=inputs=2:duration=first:normalize=0[a]"
        )
        cmd = common + [
            "-i", BGM.as_posix(),
            "-filter_complex", fc,
            "-map", "[v]", "-map", "[a]",
        ] + venc + [OUT.as_posix()]
    else:
        cmd = common + [
            "-vf", vfilter,
            "-map", "0:v:0", "-map", "0:a:0?",
        ] + venc + [OUT.as_posix()]

    subprocess.run(cmd, check=True)
    tag = "자막+BGM" if BGM.exists() else "자막"
    print(f"OK ({tag}) -> {OUT}  ({OUT.stat().st_size/1_048_576:.1f} MB)")


if __name__ == "__main__":
    main()
