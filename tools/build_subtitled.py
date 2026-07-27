#!/usr/bin/env python3
"""자컨 감성 자막 + 캠코더 오버레이를 영상에 하드섭(burn-in)해서 mp4로 뽑는 스크립트.

여러 영상을 프로젝트 단위로 관리한다. 해상도/길이는 영상에서 자동 감지.

사용:
    python tools/build_subtitled.py            # 모든 프로젝트 렌더
    python tools/build_subtitled.py jacontent2 # 특정 프로젝트만 렌더
"""
import re
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONTS_DIR = ASSETS / "fonts"

# ---------------------------------------------------------------------------
# 프로젝트 정의 — 영상별 소스/자막/타이틀
#   cues: (시작초, 끝초, 텍스트)  · \\N 은 줄바꿈
#   bgm : 있으면 원본 오디오와 믹싱 (tools/build_bgm.py 로 생성)
# ---------------------------------------------------------------------------
PROJECTS = {
    "jacontent": {
        "src": ASSETS / "jacontent.mp4",
        "out": ASSETS / "jacontent_subtitled.mp4",
        "bgm": ASSETS / "bgm.wav",
        "title": "🌴 여름 자컨 VLOG",
        "ep": "  EP.01 · 오늘의 하루  ",
        "date": "📷 2026.07.24",
        "cues": [
            (0.0, 2.5, "안녕 얘들아~ 오늘도\\N브이로그 시작! 💼✨"),
            (2.5, 4.7, "잠깐만.. 저기\\N수영장 아니야?! 👀"),
            (4.7, 7.6, "여름이니까~\\N과감하게 고고 🌴"),
            (7.6, 10.5, "물장구 치는 중 ㅋㅋㅋ\\N발 완전 시원해 💦"),
            (10.5, 13.0, "오늘 컨디션 최고!\\N엄지 척 👍😆"),
            (13.0, None, "행복 그 자체..\\N다음편도 봐줘! 💗"),
        ],
    },
    "jacontent2": {
        "src": ASSETS / "jacontent2_src.mov",
        "out": ASSETS / "jacontent2_subtitled.mp4",
        "bgm": ASSETS / "jacontent2_bgm.wav",
        "title": "🩱 수영복 하울",
        "ep": "  EP.02 · 여름 준비 완료  ",
        "date": "📷 2026.07.27",
        "cues": [
            (0.0, 2.6, "다들 안녕~ 오늘은\\N특별한 하울! 🙌✨"),
            (2.6, 5.0, "짜잔~ 수영복 하울\\N가보자고! 🩱"),
            (5.0, 7.8, "첫 번째, 블랙 모노키니 🖤\\N어때어때?"),
            (7.8, 10.5, "두 번째는 상큼 블루 💙\\N(입꼬리 뿌잉)"),
            (10.5, 13.2, "마지막 핑크 프릴 🎀\\N심쿵주의!"),
            (13.2, None, "오늘 하울 끝~\\N다음에 또 봐! 👋💕"),
        ],
    },
}


def cs(t: float) -> str:
    """초 -> ASS 타임스탬프 h:mm:ss.cc"""
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def probe(src: Path) -> tuple[int, int, float]:
    """영상에서 (너비, 높이, 길이초) 를 읽는다. 첫 번째 Video 스트림 기준."""
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    out = subprocess.run(
        [ffmpeg, "-hide_banner", "-i", src.as_posix()],
        capture_output=True, text=True,
    ).stderr
    vline = next(l for l in out.splitlines() if "Video:" in l)
    w, h = (int(x) for x in re.search(r"(\d{2,5})x(\d{2,5})", vline).groups())
    dm = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", out)
    dur = int(dm.group(1)) * 3600 + int(dm.group(2)) * 60 + float(dm.group(3))
    return w, h, dur


def build_ass(cfg: dict, w: int, h: int, dur: float) -> str:
    # 폭 기준으로 폰트 크기 스케일 (768 기준 디자인)
    k = w / 768
    cap_fs, title_fs, pill_fs = round(60 * k), round(80 * k), round(34 * k)
    hud_fs = round(33 * k)
    cx = w // 2

    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Jua,{cap_fs},&H00FFFFFF,&H000000FF,&H00A25FFF,&H96000000,0,0,0,0,100,100,0,0,1,6,3,2,50,50,150,1
Style: Title,Jua,{title_fs},&H00FFFFFF,&H000000FF,&H00A25FFF,&H00000000,0,0,0,0,100,100,0,0,1,7,3,5,0,0,0,1
Style: Pill,Jua,{pill_fs},&H003A2A5A,&H00000000,&H00000000,&H007AF2FF,0,0,0,0,100,100,0,0,3,0,0,5,0,0,0,1
Style: Rec,Jua,{hud_fs},&H003B3BFF,&H00000000,&H64000000,&H64000000,0,0,0,0,100,100,0,0,1,2,2,7,0,0,0,1
Style: Tc,Jua,{hud_fs},&H00FFFFFF,&H00000000,&H64000000,&H64000000,0,0,0,0,100,100,0,0,1,2,2,9,0,0,0,1
Style: Stamp,Jua,{hud_fs},&H007AE2FF,&H00000000,&H82000000,&H82000000,0,0,0,0,100,100,0,0,1,2,2,1,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []

    # 자막 (팝 인 애니메이션 + 페이드)
    for a, b, text in cfg["cues"]:
        end = dur if b is None else b
        eff = "{\\fad(120,120)\\t(0,180,\\fscx108\\fscy108)\\t(180,320,\\fscx100\\fscy100)}"
        lines.append(f"Dialogue: 2,{cs(a)},{cs(end)},Cap,,0,0,0,,{eff}{text}")

    # 인트로 타이틀 카드 (0.2~2.2s)
    ty, py = round(h * 0.40), round(h * 0.48)
    lines.append(
        f"Dialogue: 4,{cs(0.2)},{cs(2.2)},Title,,0,0,0,,"
        f"{{\\an5\\pos({cx},{ty})\\frz3\\fad(300,350)}}{cfg['title']}"
    )
    lines.append(
        f"Dialogue: 4,{cs(0.35)},{cs(2.2)},Pill,,0,0,0,,"
        f"{{\\an5\\pos({cx},{py})\\frz-2\\fad(300,350)}}{cfg['ep']}"
    )

    # 캠코더 REC 점멸 (0.6s on / 0.4s off)
    t = 0.0
    while t < dur:
        lines.append(
            f"Dialogue: 5,{cs(t)},{cs(min(t + 0.6, dur))},Rec,,0,0,0,,"
            f"{{\\pos(30,30)}}● REC"
        )
        t += 1.0

    # 라이브 타임코드 (우상단, 1초 단위)
    sec = 0
    while sec <= int(dur):
        lines.append(
            f"Dialogue: 5,{cs(sec)},{cs(min(sec + 1, dur))},Tc,,0,0,0,,"
            f"{{\\pos({w - 30},34)}}00:{sec:02d}"
        )
        sec += 1

    # 날짜 스탬프 (좌하단)
    lines.append(
        f"Dialogue: 5,{cs(0)},{cs(dur)},Stamp,,0,0,0,,"
        f"{{\\pos(30,{h - 30})}}{cfg['date']}"
    )

    return head + "\n".join(lines) + "\n"


def render(name: str) -> None:
    cfg = PROJECTS[name]
    src, out, bgm = cfg["src"], cfg["out"], cfg["bgm"]
    if not src.exists():
        print(f"SKIP {name}: 소스 없음 {src}")
        return

    FONTS_DIR.mkdir(parents=True, exist_ok=True)
    w, h, dur = probe(src)
    ass_path = ASSETS / f"{name}.ass"
    ass_path.write_text(build_ass(cfg, w, h, dur), encoding="utf-8")

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    vfilter = (
        f"subtitles={ass_path.as_posix()}:fontsdir={FONTS_DIR.as_posix()},"
        "eq=saturation=1.22:contrast=1.05:brightness=0.02,"
        "vignette=PI/5"
    )
    common = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", src.as_posix()]
    venc = [
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-profile:v", "high",
        "-c:a", "aac", "-b:a", "160k",
        "-movflags", "+faststart",
    ]

    if bgm.exists():
        # BGM 믹싱: 원본 목소리는 살리고 BGM은 은은하게
        fc = (
            f"[0:v]{vfilter}[v];"
            "[0:a]volume=0.7[oa];"
            "[1:a]volume=0.32[bg];"
            "[oa][bg]amix=inputs=2:duration=first:normalize=0[a]"
        )
        cmd = common + [
            "-i", bgm.as_posix(),
            "-filter_complex", fc,
            "-map", "[v]", "-map", "[a]",
        ] + venc + [out.as_posix()]
    else:
        cmd = common + [
            "-vf", vfilter,
            "-map", "0:v:0", "-map", "0:a:0?",
        ] + venc + [out.as_posix()]

    subprocess.run(cmd, check=True)
    tag = "자막+BGM" if bgm.exists() else "자막"
    print(f"OK [{name}] ({tag}, {w}x{h}, {dur:.2f}s) -> {out}  "
          f"({out.stat().st_size/1_048_576:.1f} MB)")


def main() -> None:
    names = sys.argv[1:] or list(PROJECTS)
    for name in names:
        if name not in PROJECTS:
            print(f"알 수 없는 프로젝트: {name} (가능: {', '.join(PROJECTS)})")
            continue
        render(name)


if __name__ == "__main__":
    main()
