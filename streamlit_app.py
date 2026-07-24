import base64
import json
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

# ---------------------------------------------------------------------------
# 아이돌 "자컨"(자체 콘텐츠) 스타일 영상 UI + 자막 편집기
# 세로 캠코더 프레임 · REC 오버레이 · 귀여운 자막 · 이모지 스티커 · 인트로 타이틀
# ---------------------------------------------------------------------------

st.set_page_config(page_title="자컨 편집기 🎬", page_icon="🎀", layout="centered")

VIDEO_PATH = Path(__file__).parent / "assets" / "jacontent.mp4"


@st.cache_data(show_spinner=False)
def load_video_data_uri(path: str) -> str:
    """영상을 base64 data URI로 캐싱해서 오버레이 위에 얹을 수 있게 한다."""
    raw = Path(path).read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:video/mp4;base64,{b64}"


# 기본 자막 스크립트 (start초 | 텍스트) — 사이드바에서 자유롭게 편집 가능
DEFAULT_CUES = """0.0 | 오늘도 찾아온 나의 브이로그 🎬
2.6 | 다들 보고 있지..? 🥺💕
5.2 | 헐 이거 진짜 실화냐 ✨
7.6 | 카메라 앞에서 리액션 ㅋㅋㅋ
10.0 | 너무너무 행복한 하루 🌸
12.6 | 구독 좋아요 잊지마 💗 또 봐!"""

THEMES = {
    "핑크핑크 🎀": {"main": "#ff5fa2", "sub": "#ffd6e8", "accent": "#fff27a"},
    "민트뽀짝 🌿": {"main": "#22c1a6", "sub": "#c9fff2", "accent": "#ffe86b"},
    "라벤더 💜": {"main": "#8a6cff", "sub": "#e7deff", "accent": "#ffd166"},
    "코랄선셋 🧡": {"main": "#ff7a5a", "sub": "#ffe0d6", "accent": "#ffe27a"},
}

FILTERS = {
    "쨍한 비비드 ✨": "saturate(1.35) contrast(1.08) brightness(1.05)",
    "뽀짝 소프트 🍑": "saturate(1.1) contrast(0.96) brightness(1.08)",
    "레트로 캠 📼": "saturate(1.2) contrast(1.15) sepia(0.12)",
    "필터 없음": "none",
}

# ---------------------------------------------------------------------------
# 사이드바 — 편집 컨트롤
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("🎬 자컨 편집기")
    st.caption("아이돌 자체 콘텐츠 느낌으로 자막·테마를 편집해봐요.")

    title_text = st.text_input("인트로 타이틀", "OO의 자컨 VLOG")
    subtitle_text = st.text_input("인트로 서브타이틀", "EP.01 · 오늘의 하루")

    theme_name = st.selectbox("테마 컬러", list(THEMES.keys()))
    filter_name = st.selectbox("영상 필터", list(FILTERS.keys()))

    st.divider()
    show_rec = st.toggle("캠코더 REC 오버레이", value=True)
    show_stickers = st.toggle("이모지 스티커", value=True)
    show_hearts = st.toggle("하트 뿅뿅 이펙트", value=True)

    st.divider()
    st.markdown("**자막 편집** `시작초 | 내용`")
    cues_raw = st.text_area("자막 스크립트", DEFAULT_CUES, height=200)


def parse_cues(raw: str):
    cues = []
    for line in raw.splitlines():
        line = line.strip()
        if not line or "|" not in line:
            continue
        t, text = line.split("|", 1)
        try:
            start = float(t.strip())
        except ValueError:
            continue
        cues.append({"t": start, "text": text.strip()})
    cues.sort(key=lambda c: c["t"])
    return cues


theme = THEMES[theme_name]
cfg = {
    "cues": parse_cues(cues_raw),
    "title": title_text,
    "subtitle": subtitle_text,
    "theme": theme,
    "filter": FILTERS[filter_name],
    "showRec": show_rec,
    "showStickers": show_stickers,
    "showHearts": show_hearts,
}

# ---------------------------------------------------------------------------
# 메인 — 영상 플레이어 + 오버레이
# ---------------------------------------------------------------------------
if not VIDEO_PATH.exists():
    st.error(f"영상 파일을 찾을 수 없어요: {VIDEO_PATH}")
    st.stop()

video_uri = load_video_data_uri(str(VIDEO_PATH))

html = """
<!doctype html>
<meta charset="utf-8">
<style>
  @import url('https://fonts.googleapis.com/css2?family=Jua&family=Gaegu:wght@700&display=swap');
  * { box-sizing: border-box; }
  html, body { margin: 0; background: transparent; font-family: 'Jua', system-ui, sans-serif; }

  .wrap {
    display: flex; justify-content: center; padding: 8px 0 4px;
  }
  .phone {
    position: relative;
    width: 340px; aspect-ratio: 768 / 1168;
    border-radius: 30px;
    overflow: hidden;
    background: #000;
    box-shadow: 0 18px 50px rgba(255, 95, 162, .28), 0 4px 14px rgba(0,0,0,.25);
    border: 6px solid #fff;
    outline: 3px solid var(--main);
  }
  video { position:absolute; inset:0; width:100%; height:100%; object-fit: cover;
          filter: var(--filter); }

  /* 상단 그라데이션 + REC */
  .topbar { position:absolute; top:0; left:0; right:0; height:78px; z-index:5;
    background: linear-gradient(180deg, rgba(0,0,0,.35), transparent);
    display:flex; justify-content:space-between; align-items:flex-start;
    padding:12px 14px; color:#fff; font-size:14px; letter-spacing:.5px; }
  .rec { display:flex; align-items:center; gap:6px; font-family:'Gaegu',sans-serif;
    text-shadow:0 1px 3px rgba(0,0,0,.6); }
  .dot { width:11px; height:11px; border-radius:50%; background:#ff3b3b;
    box-shadow:0 0 8px #ff3b3b; animation: blink 1s steps(1) infinite; }
  @keyframes blink { 50% { opacity:.15; } }
  .tc { font-family:'Gaegu',sans-serif; text-shadow:0 1px 3px rgba(0,0,0,.6); text-align:right; }
  .tc small { display:block; font-size:11px; opacity:.85; }

  /* 캠코더 프레이밍 코너 */
  .corner { position:absolute; width:26px; height:26px; border:3px solid rgba(255,255,255,.85); z-index:5; }
  .corner.tl { top:14px; left:14px; border-right:none; border-bottom:none; border-radius:6px 0 0 0;}
  .corner.tr { top:14px; right:14px; border-left:none; border-bottom:none; border-radius:0 6px 0 0;}
  .corner.bl { bottom:14px; left:14px; border-right:none; border-top:none; border-radius:0 0 0 6px;}
  .corner.br { bottom:14px; right:14px; border-left:none; border-top:none; border-radius:0 0 6px 0;}

  /* 인트로 타이틀 카드 */
  .intro { position:absolute; inset:0; z-index:8; display:flex; flex-direction:column;
    justify-content:center; align-items:center; gap:10px; text-align:center;
    background: radial-gradient(circle at 50% 40%, rgba(255,95,162,.18), rgba(0,0,0,.45));
    transition: opacity .6s ease; }
  .intro h1 { margin:0; color:#fff; font-size:32px; line-height:1.15;
    text-shadow: 0 3px 0 var(--main), 0 6px 16px rgba(0,0,0,.5);
    transform: rotate(-3deg); }
  .intro .pill { background:var(--accent); color:#5a2a3a; font-family:'Gaegu',sans-serif;
    padding:5px 14px; border-radius:999px; font-size:15px; transform: rotate(2deg);
    box-shadow:0 3px 0 rgba(0,0,0,.15); }
  .intro .tap { color:#fff; font-family:'Gaegu',sans-serif; font-size:14px; opacity:.85;
    margin-top:8px; }

  /* 자막 */
  .caption { position:absolute; left:50%; bottom:70px; transform:translateX(-50%) scale(.9);
    z-index:7; max-width:88%; text-align:center; opacity:0;
    transition: opacity .18s ease, transform .18s cubic-bezier(.2,1.6,.4,1); }
  .caption.show { opacity:1; transform:translateX(-50%) scale(1); }
  .caption span { display:inline; color:#fff; font-size:22px; line-height:1.35;
    padding:2px 8px; border-radius:10px;
    -webkit-text-stroke: 5px var(--main); paint-order: stroke fill;
    text-shadow: 0 2px 0 rgba(0,0,0,.25); }

  /* 하단 데이트 스탬프 */
  .stamp { position:absolute; left:14px; bottom:16px; z-index:6; color:#ffe27a;
    font-family:'Gaegu',sans-serif; font-size:15px; letter-spacing:1px;
    text-shadow:0 1px 3px rgba(0,0,0,.7); }

  /* 스티커 */
  .sticker { position:absolute; z-index:6; font-size:30px; filter: drop-shadow(0 3px 5px rgba(0,0,0,.25));
    animation: bob 2.4s ease-in-out infinite; }
  @keyframes bob { 0%,100%{ transform: translateY(0) rotate(-6deg);} 50%{ transform: translateY(-9px) rotate(6deg);} }

  /* 하트 뿅뿅 */
  .heart { position:absolute; bottom:60px; z-index:6; font-size:22px; opacity:0;
    animation: floatUp 2.6s ease-in forwards; }
  @keyframes floatUp {
    0% { opacity:0; transform: translateY(0) scale(.6); }
    15% { opacity:1; }
    100% { opacity:0; transform: translateY(-180px) scale(1.1); }
  }

  /* 컨트롤 바 */
  .ctrl { display:flex; justify-content:center; align-items:center; gap:14px; margin-top:12px; }
  .btn { border:none; cursor:pointer; font-family:'Jua',sans-serif; font-size:16px;
    background:var(--main); color:#fff; padding:9px 22px; border-radius:999px;
    box-shadow:0 4px 0 rgba(0,0,0,.15); transition: transform .1s; }
  .btn:active { transform: translateY(2px); box-shadow:0 2px 0 rgba(0,0,0,.15); }
  .btn.ghost { background:#fff; color:var(--main); outline:2px solid var(--main); }
</style>

<div class="wrap">
  <div class="phone" id="phone">
    <video id="v" playsinline muted preload="metadata">
      <source src="__VIDEO__" type="video/mp4">
    </video>

    <div class="topbar" id="topbar">
      <div class="rec"><span class="dot"></span> REC</div>
      <div class="tc"><span id="tc">00:00</span><small id="date"></small></div>
    </div>
    <div class="corner tl"></div><div class="corner tr"></div>
    <div class="corner bl"></div><div class="corner br"></div>

    <div class="stamp" id="stamp"></div>
    <div id="stickers"></div>

    <div class="intro" id="intro">
      <div class="pill" id="introSub"></div>
      <h1 id="introTitle"></h1>
      <div class="tap">▶ 탭하면 재생돼요</div>
    </div>

    <div class="caption" id="cap"><span id="capText"></span></div>
  </div>
</div>

<div class="ctrl">
  <button class="btn" id="play">▶ 재생</button>
  <button class="btn ghost" id="replay">↺ 처음부터</button>
</div>

<script>
const CFG = __CONFIG__;
const root = document.documentElement;
root.style.setProperty('--main', CFG.theme.main);
root.style.setProperty('--sub', CFG.theme.sub);
root.style.setProperty('--accent', CFG.theme.accent);
root.style.setProperty('--filter', CFG.filter);

const v = document.getElementById('v');
const intro = document.getElementById('intro');
const cap = document.getElementById('cap');
const capText = document.getElementById('capText');
const tc = document.getElementById('tc');
const stampEl = document.getElementById('stamp');
const topbar = document.getElementById('topbar');
const playBtn = document.getElementById('play');

document.getElementById('introTitle').textContent = CFG.title;
document.getElementById('introSub').textContent = CFG.subtitle;

if (!CFG.showRec) topbar.style.display = 'none';

// 날짜 스탬프 (레트로 캠코더 느낌)
const d = new Date();
const pad = n => String(n).padStart(2,'0');
const dateStr = `${d.getFullYear()}.${pad(d.getMonth()+1)}.${pad(d.getDate())}`;
document.getElementById('date').textContent = dateStr;
stampEl.textContent = '📷 ' + dateStr;

// 스티커
if (CFG.showStickers) {
  const emojis = ['✨','💕','🌸','⭐','🎀','🫶','💫'];
  const spots = [[8,120],[80,90],[6,64],[78,58],[12,44],[82,32]];
  const box = document.getElementById('stickers');
  spots.forEach((p, i) => {
    const s = document.createElement('div');
    s.className = 'sticker';
    s.textContent = emojis[i % emojis.length];
    s.style.left = p[0] + '%';
    s.style.bottom = p[1] + 'px';
    s.style.animationDelay = (i * .25) + 's';
    s.style.fontSize = (22 + (i%3)*8) + 'px';
    box.appendChild(s);
  });
}

// 자막 표시
let curIdx = -1;
function updateCaption(t) {
  let idx = -1;
  for (let i = 0; i < CFG.cues.length; i++) {
    if (t >= CFG.cues[i].t) idx = i; else break;
  }
  if (idx !== curIdx) {
    curIdx = idx;
    if (idx === -1) { cap.classList.remove('show'); return; }
    capText.textContent = CFG.cues[idx].text;
    cap.classList.remove('show');
    void cap.offsetWidth;      // 리트리거 애니메이션
    cap.classList.add('show');
  }
}

// 하트 뿅뿅
let lastHeart = 0;
function spawnHeart(t) {
  if (!CFG.showHearts) return;
  if (t - lastHeart < 1.1) return;
  lastHeart = t;
  const h = document.createElement('div');
  h.className = 'heart';
  h.textContent = ['💗','💕','🩷','💞'][Math.floor(Math.random()*4)];
  h.style.left = (20 + Math.random()*60) + '%';
  document.getElementById('phone').appendChild(h);
  setTimeout(() => h.remove(), 2700);
}

v.addEventListener('timeupdate', () => {
  const t = v.currentTime;
  tc.textContent = pad(Math.floor(t/60)) + ':' + pad(Math.floor(t%60));
  intro.style.opacity = t > 1.6 ? 0 : 1;
  intro.style.pointerEvents = t > 1.6 ? 'none' : 'auto';
  updateCaption(t);
  spawnHeart(t);
});

function play() {
  v.play();
  playBtn.textContent = '⏸ 일시정지';
}
function toggle() {
  if (v.paused) play();
  else { v.pause(); playBtn.textContent = '▶ 재생'; }
}
playBtn.onclick = toggle;
intro.onclick = play;
document.getElementById('phone').onclick = (e) => { if (e.target.tagName === 'VIDEO') toggle(); };
document.getElementById('replay').onclick = () => { v.currentTime = 0; play(); };
v.addEventListener('ended', () => { playBtn.textContent = '▶ 다시보기'; intro.style.opacity=1; intro.style.pointerEvents='auto'; curIdx=-1; cap.classList.remove('show'); });
</script>
"""

html = html.replace("__VIDEO__", video_uri).replace("__CONFIG__", json.dumps(cfg, ensure_ascii=False))

st.markdown(
    "<h2 style='text-align:center;font-family:Jua,sans-serif;color:#ff5fa2;margin:0'>🎀 아이돌 자컨 VLOG</h2>",
    unsafe_allow_html=True,
)
components.html(html, height=760, scrolling=False)
st.caption("👈 사이드바에서 자막·테마·필터를 실시간으로 편집할 수 있어요.")

# 자막이 박힌 mp4(하드섭) 다운로드 — tools/build_subtitled.py 로 생성한 결과물
BURNED_PATH = Path(__file__).parent / "assets" / "jacontent_subtitled.mp4"
if BURNED_PATH.exists():
    st.divider()
    st.markdown("#### 🎞️ 자막 박힌 영상 (하드섭)")
    st.video(str(BURNED_PATH))
    st.download_button(
        "⬇️ 자막 영상 다운로드 (mp4)",
        data=BURNED_PATH.read_bytes(),
        file_name="jacontent_subtitled.mp4",
        mime="video/mp4",
    )
