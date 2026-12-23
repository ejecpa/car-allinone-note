# 카올인원 노트 (기기정보사이트)

차량용 안드로이드 올인원 기기(AI 박스, 교체형 헤드유닛, 무선 어댑터) 호환 판단표와 설정법 글 30편, 정적 사이트.

- 원본 글: `content/posts/NN-*.md` (front matter: title, slug, category, updated, level, summary, sources, related)
- 고정 페이지: `content/pages/compat.md`(호환 판단표), `about.md`(운영 원칙)
- 빌드: `python3 build.py` → `site/` (표준 라이브러리만 사용, 외부 의존성 없음)
- 미리보기: `cd site && python3 -m http.server 8090` 후 http://localhost:8090
- 배포: GitHub Pages (`.github/workflows/pages.yml`, main에 push하면 자동 배포)
- 정정 요청: 이 저장소 Issues
- 글 길이: 본문 2,500자 이상 (2026-12-22 기준 2,521~3,093자, 합계 약 8.2만 자)

## 원칙
- 특정 차종·제품의 동작을 단정하지 않는다. 구조적 조건과 확인 방법만 쓴다.
- 출처는 글마다 `sources`에. 링크는 2026-12-22 모두 응답 200 확인.
- 도로교통법 제49조 예외 범위는 원문 확인을 못 해서 요약하지 않고 원문 링크만 둠.
