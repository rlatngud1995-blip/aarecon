# 에어컨119

에어컨 실외기 배관 보온재 교체 · 보온 테이핑 · 배관 정리 홈페이지 (정적 사이트, Vercel 배포용)

- 서울·경기·인천·충북·충남 시·군·구 지역 페이지 + 시·도 페이지 5개 + 서비스 3개 + 관리 가이드
- 도메인 변경: `_generator/build.py`의 `SITE_URL` 수정 후 `cd _generator && python3 build.py ..` 실행

## 검색·AI 노출 설정
- 네이버 서치어드바이저: `_generator/build.py`의 `NAVER_VERIFY`에 HTML 태그 content 값 입력 후 다시 생성 → 사이트맵(`/sitemap.xml`)·RSS(`/rss.xml`) 제출
- IndexNow(네이버·빙 즉시 색인 요청): 배포 후 `cd _generator && python3 indexnow.py`
- AI 크롤러용 요약: `/llms.txt`, `/llms-full.txt`
