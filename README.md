# 🎀 아이돌 자컨 VLOG 편집기

아이돌 **자체 콘텐츠(자컨)** 감성으로 영상을 보여주는 Streamlit 앱입니다.
세로 캠코더 프레임, `REC` 오버레이, 타임코드/날짜 스탬프, 귀여운 **자막(자막 편집기 포함)**,
이모지 스티커, 하트 뿅뿅 이펙트, 인트로 타이틀 카드까지 자컨 편집 스타일 그대로 재현했어요.

## 주요 기능

- 📼 **캠코더 UI** — 세로 프레임 + REC 점멸, 프레이밍 코너, 실시간 타임코드/날짜 스탬프
- 💬 **자막 편집기** — 사이드바에서 `시작초 | 내용` 형식으로 자막을 실시간 편집
- 🎀 **테마 컬러** — 핑크 · 민트 · 라벤더 · 코랄 프리셋
- ✨ **영상 필터** — 비비드 / 소프트 / 레트로 캠 / 없음
- 💕 **꾸미기** — 이모지 스티커 & 하트 뿅뿅 이펙트 토글
- 🎬 **인트로 타이틀 카드** — 재생 초반 페이드아웃

## 실행 방법

1. 필요한 패키지 설치

   ```
   $ pip install -r requirements.txt
   ```

2. 앱 실행

   ```
   $ streamlit run streamlit_app.py
   ```

영상 파일은 `assets/jacontent.mp4` 에 있으며, 다른 영상으로 바꾸려면
같은 경로에 mp4 파일을 교체하면 됩니다.

## 자막 박힌 mp4 뽑기 (하드섭)

웹 오버레이가 아니라 **영상에 자막을 직접 구운 mp4**가 필요하면:

```
$ python tools/build_bgm.py                    # (선택) 자컨 BGM + "뿅" 효과음 생성
$ python tools/build_subtitled.py              # 모든 프로젝트 렌더
$ python tools/build_subtitled.py jacontent2   # 특정 프로젝트만 렌더
```

- 영상은 `tools/build_subtitled.py` 의 `PROJECTS` 딕셔너리로 관리합니다.
  프로젝트마다 소스/자막/타이틀을 정의하고, 해상도·길이는 자동 감지됩니다.
- 결과물(예): `assets/jacontent_subtitled.mp4`, `assets/jacontent2_subtitled.mp4`
- 렌더링에 `imageio-ffmpeg`(내장 ffmpeg) 를 사용하고, 자막은
  libass(ASS 자막)로 구워집니다.
- 자막 문구/타이밍은 `tools/build_subtitled.py` 상단의 `CUES` 에서 편집하세요.
- 캡션 폰트는 `assets/fonts/Jua-Regular.ttf`, 이모지는 시스템 폰트로 폴백됩니다.
- **BGM**: `tools/build_bgm.py` 가 저작권 없는 밝은 C장조 팝 루프를
  numpy로 합성해 `assets/bgm.wav` 로 저장합니다. 자막이 바뀌는 지점마다
  "뿅" 효과음이 들어가고, `build_subtitled.py` 가 원본 앰비언스를 낮게
  깔고 그 위에 BGM을 믹싱합니다. `assets/bgm.wav` 가 없으면 자막만 굽습니다.
