#!/usr/bin/env python3
"""에어컨119 정적 사이트 생성기. 사용법: cd _generator && python3 build.py .."""
import sys, os, hashlib, random, json, html, shutil, datetime
from regions import SIDO
import content as C
import guides as G

# ───────── 설정 (도메인이 정해지면 SITE_URL만 바꾸고 다시 생성) ─────────
SITE_URL = "https://www.119aircon.com"
BRAND = "에어컨119"
PHONE = "010-9413-4686"
PHONE_RAW = "01094134686"
NAVER_VERIFY = "ca3494ae7bb227e51a0299206b350e8b854f4b92"   # 네이버 서치어드바이저 HTML 태그 content 값
GOOGLE_VERIFY = ""
INDEXNOW_KEY = "a7c4e19b2d8f4c6e9b1a3d5f7e2c8b40"   # IndexNow(네이버·빙) 키 — 사이트 루트에 같은 이름의 .txt 파일로 올라감
AREA_TEXT = "서울 · 경기 · 인천 · 충북 · 충남"
# 공식 채널(네이버 블로그·플레이스·인스타 등) 주소가 생기면 넣으세요 → 스키마 sameAs에 들어가 업체 신뢰도(E-E-A-T)가 올라갑니다
SAME_AS = []
# 사업자 정보 — 채우면 업체 소개 페이지·푸터·스키마에 자동 표시 (비워 두면 표시 안 함)
BIZ = {"owner": "", "reg_no": "", "address": ""}
TODAY = datetime.date.today().isoformat()

OUT = sys.argv[1] if len(sys.argv) > 1 else "site"

# ───────── 한글 → 로마자 (URL용) ─────────
CHO = ["g","kk","n","d","tt","r","m","b","pp","s","ss","","j","jj","ch","k","t","p","h"]
JUNG = ["a","ae","ya","yae","eo","e","yeo","ye","o","wa","wae","oe","yo","u","wo","we","wi","yu","eu","ui","i"]
JONG = ["","k","k","k","n","n","n","t","l","k","m","l","l","l","p","l","m","p","p","t","t","ng","t","t","k","t","p","t"]

def roman(word):
    out, prev_jong = "", 0
    for ch in word:
        c = ord(ch) - 0xAC00
        if not (0 <= c < 11172):
            out += ch; prev_jong = 0; continue
        cho, jung, jong = c // 588, (c % 588) // 28, c % 28
        ini = CHO[cho]
        if cho == 5 and (prev_jong == 8 or out == ""):
            ini = "l" if prev_jong == 8 else "r"
        if cho == 5 and prev_jong not in (0, 8):
            ini = "n"
        out += ini + JUNG[jung] + JONG[jong]
        prev_jong = jong
    return out

def slugify(name):
    parts = []
    for w in name.split():
        if len(w) > 1 and w[-1] in "시군구":
            parts.append(roman(w[:-1]) + "-" + {"시":"si","군":"gun","구":"gu"}[w[-1]])
        else:
            parts.append(roman(w))
    return "-".join(parts)

# ───────── 지역 목록 ─────────
REGIONS, SIDO_INFO = [], {}
for s_slug, s_full, s_short, items in SIDO:
    lst = []
    for it in items:
        if isinstance(it, list):
            city = it[0]
            for gu in it[1:]:
                nm = f"{city} {gu}"
                lst.append({"name": nm, "slug": slugify(nm), "kind": "gu", "parent": city})
        else:
            kind = {"시": "si", "군": "gun", "구": "gu"}[it[-1]]
            lst.append({"name": it, "slug": slugify(it), "kind": kind, "parent": None})
    for r in lst:
        r.update(sido_slug=s_slug, sido_full=s_full, sido_short=s_short)
        r["label"] = f"{s_short} {r['name']}"
        r["short"] = r["name"].split()[-1]
        r["url"] = f"/area/{s_slug}/{r['slug']}/"
    SIDO_INFO[s_slug] = {"full": s_full, "short": s_short, "regions": lst}
    REGIONS.extend(lst)
slugs = [(r["sido_slug"], r["slug"]) for r in REGIONS]
assert len(slugs) == len(set(slugs)), "중복 슬러그"

def rng_for(key):
    return random.Random(int(hashlib.md5(key.encode()).hexdigest(), 16))

esc = html.escape
GEO_CODE = {"seoul": "KR-11", "incheon": "KR-28", "gyeonggi": "KR-41", "chungbuk": "KR-43", "chungnam": "KR-44"}

# ───────── 서비스 ─────────
SERVICES = [
    {"slug": "insulation", "name": "배관 보온재 교체", "short": "보온재 교체", "icon": "ins",
     "desc": "햇빛에 삭아 부서진 실외기 배관 보온재를 모두 걷어내고 새 보온재로 동관을 빈틈없이 감쌉니다."},
    {"slug": "taping", "name": "보온 테이핑 재시공", "short": "테이핑", "icon": "tape",
     "desc": "풀리고 바랜 마감 테이프를 걷어내고 아래에서 위로 반씩 겹쳐 감아 빗물이 스미지 않게 마감합니다."},
    {"slug": "pipe", "name": "배관 정리·고정", "short": "배관 정리", "icon": "pipe",
     "desc": "처진 배관을 새들로 고정하고 드레인 호스·벽 관통부까지 정리해 실외기 주변을 말끔하게 만듭니다."},
]
ICONS = {
 "ins": '<svg viewBox="0 0 64 64" aria-hidden="true"><rect x="6" y="22" width="52" height="20" rx="10" fill="#0d2b52"/><rect x="6" y="28" width="52" height="8" fill="#c77a3a"/><rect x="6" y="22" width="22" height="20" rx="10" fill="#3d8bfd"/><path d="M28 22v20" stroke="#fff" stroke-width="2"/></svg>',
 "tape": '<svg viewBox="0 0 64 64" aria-hidden="true"><rect x="22" y="4" width="20" height="56" rx="10" fill="#e9eef5"/><g stroke="#0d2b52" stroke-width="5"><path d="M22 54l20-8M22 44l20-8M22 34l20-8M22 24l20-8M22 14l20-8"/></g><circle cx="50" cy="50" r="10" fill="#ff5a1f"/><circle cx="50" cy="50" r="4" fill="#fff"/></svg>',
 "pipe": '<svg viewBox="0 0 64 64" aria-hidden="true"><rect x="4" y="4" width="10" height="56" rx="2" fill="#c9d3df"/><path d="M40 6v52" stroke="#0d2b52" stroke-width="10" stroke-linecap="round"/><g fill="#ff5a1f"><rect x="14" y="14" width="34" height="6" rx="3"/><rect x="14" y="44" width="34" height="6" rx="3"/></g></svg>',
}

# ───────── 시공사례 사진 (_generator/cases/) ─────────
# (파일, 구분, 제목, 설명)
CASES = [
    ("case-01.jpg", "before", "상가 앞 실외기 배관", "보온재가 햇빛에 삭아 겉 테이프가 찢어지고 검은 속살이 드러난 상태입니다."),
    ("case-02.jpg", "after", "상가 앞 실외기 배관", "삭은 보온재를 걷어내고 새 보온재를 씌운 뒤 테이프를 아래에서 위로 감아 마감했습니다."),
    ("case-05.jpg", "before", "다용도실 벽 배관", "보온재가 새까맣게 변색되고 벽 구멍 아래로 물자국이 흘러내린 상태입니다."),
    ("case-06.jpg", "after", "다용도실 벽 배관", "변색된 보온재를 새 보온재로 교체해 벽면까지 깔끔하게 정리했습니다."),
    ("case-07.jpg", "before", "보일러 옆 에어컨 배관", "오래된 보온재가 검게 삭아 보일러 배관 옆에서 눈에 띄던 현장입니다."),
    ("case-08.jpg", "after", "보일러 옆 에어컨 배관", "새 보온재와 마감 테이프로 다시 감싸 주변 배관과 나란히 정돈했습니다."),
    ("case-09.jpg", "before", "아파트 난간 위 실외기 배관", "테이프와 보온재가 부서져 동관이 그대로 드러난 앵글 실외기 배관입니다."),
    ("case-10.jpg", "after", "아파트 난간 위 실외기 배관", "보온재를 새로 씌우고 테이핑한 뒤 난간에 고정해 처짐을 잡았습니다."),
    ("case-03.jpg", "before", "아파트 창 아래 긴 배관", "창문 아래 턱을 따라 지나는 배관의 보온재가 누렇게 바래고 테이프로 덧댄 상태입니다."),
    ("case-04.jpg", "after", "아파트 창 아래 긴 배관", "배관 전체를 새 보온재로 감싸고 일정한 간격으로 묶어 고정했습니다."),
    ("case-14.jpg", "before", "고층 아파트 외벽 배관", "외벽을 따라 내려가는 긴 배관의 테이프가 갈기갈기 풀려 있던 현장입니다."),
    ("case-13.jpg", "after", "아파트 난간 은박 보온 마감", "난간을 따라 지나는 배관을 은박 보온재로 감싸고 케이블타이로 고정했습니다."),
    ("case-11.jpg", "before", "아파트 외벽 배관", "외벽을 따라 지나는 배관의 보온재가 해져 동관과 전선이 보이던 상태입니다."),
    ("case-12.jpg", "after", "아파트 외벽 배관", "긴 외벽 구간을 끝까지 새 보온재로 감싸 마감했습니다."),
    ("case-16.jpg", "before", "상가 건물 외벽 배관", "은박 보온재가 찢어지고 테이프가 너덜너덜하게 늘어진 상가 외벽 배관입니다."),
    ("case-15.jpg", "after", "상가 건물 외벽 배관", "외벽을 타고 올라가는 배관 두 줄을 새로 감싸 짙은 색 테이프로 마감했습니다."),
    ("case-17.jpg", "before", "주택 옥상 배관", "옥상 바닥을 지나는 배관 보온재가 햇빛에 삭아 하얗게 부스러지던 현장입니다."),
    ("case-18.jpg", "work", "주택 옥상 배관", "낡은 보온재를 걷어내고 새 보온재를 배관에 씌우는 중입니다."),
    ("case-19.jpg", "after", "아파트 앵글 실외기 배관", "실외기에 연결된 배관을 새 보온재와 테이프로 감아 둥글게 정리했습니다."),
]
BADGE = {"before": "시공 전", "after": "시공 후", "work": "작업 중"}

HERE = os.path.dirname(os.path.abspath(__file__))
# 이미지 파일명을 검색어가 들어간 이름으로 (이미지 검색 SEO) — 원본은 _generator/cases/case-NN.jpg
NAME = {fn: f"aircon-pipe-insulation-{k}-{fn[5:7]}" for fn, k, *_ in CASES}
def _dims():
    from PIL import Image
    return {fn: Image.open(os.path.join(HERE, "cases", fn)).size for fn, *_ in CASES}
DIMS = _dims()
def curl(fn, ext="jpg"):
    return f"/assets/cases/{NAME[fn]}.{ext}"

def img(fn, alt, lazy=True, sizes="(max-width:860px) 58vw, 250px"):
    """WebP(480·원본 2단계) 우선 + JPG 대체, 실제 가로·세로 지정(CLS 방지)"""
    b = "/assets/cases/" + NAME[fn]; w, h = DIMS[fn]
    return (f'<picture><source type="image/webp" srcset="{b}-480.webp 480w, {b}.webp {w}w" sizes="{sizes}">'
            f'<img src="{b}.jpg" alt="{esc(alt)}" width="{w}" height="{h}" loading="{"lazy" if lazy else "eager"}" decoding="async"></picture>')

def slider(items, lazy=True):
    cards = "".join(
        f'<figure class="sl-card"><span class="badge {k}">{BADGE[k]}</span>' +
        img(fn, f"{t} {BADGE[k]} 사진 - 에어컨 배관 보온재 교체", lazy) +
        f'<figcaption><b>{esc(t)}</b>{esc(d)}</figcaption></figure>' for fn, k, t, d in items)
    return (f'<div class="slider" aria-roledescription="carousel"><button class="sl-btn sl-prev" type="button" aria-label="이전 사진">‹</button>'
            f'<div class="sl-track" tabindex="0">{cards}</div><button class="sl-btn sl-next" type="button" aria-label="다음 사진">›</button></div>')

SLIDER_JS = """(function(){
var reduce=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
document.querySelectorAll('.slider').forEach(function(s){
 var t=s.querySelector('.sl-track'),timer=null,hold=0;
 function step(){var c=t.querySelector('.sl-card');return c?c.getBoundingClientRect().width+14:300;}
 function next(){if(t.scrollLeft+t.clientWidth>=t.scrollWidth-8){t.scrollTo({left:0,behavior:'smooth'});}else{t.scrollBy({left:step(),behavior:'smooth'});}}
 function prev(){if(t.scrollLeft<=4){t.scrollTo({left:t.scrollWidth,behavior:'smooth'});}else{t.scrollBy({left:-step(),behavior:'smooth'});}}
 function pause(){hold=Date.now()+6000;}
 s.querySelector('.sl-next').addEventListener('click',function(){pause();next();});
 s.querySelector('.sl-prev').addEventListener('click',function(){pause();prev();});
 ['pointerdown','touchstart','wheel','focusin'].forEach(function(e){t.addEventListener(e,pause,{passive:true});});
 s.addEventListener('mouseenter',function(){hold=Infinity;});
 s.addEventListener('mouseleave',function(){hold=Date.now()+1500;});
 if(!reduce){timer=setInterval(function(){if(Date.now()>hold&&!document.hidden)next();},3500);}
});
})();
"""

# ───────── 공통 레이아웃 ─────────
def biz_line():
    parts = [x for x in (BIZ.get("owner") and "대표 " + BIZ["owner"], BIZ.get("reg_no") and "사업자등록번호 " + BIZ["reg_no"], BIZ.get("address")) if x]
    return (" | " + " | ".join(esc(x) for x in parts)) if parts else ""

def page(path, title, desc, body, jsonld=None, crumbs=None, geo=None, og_type="website"):
    canon = SITE_URL + path
    geo_html = f'<meta name="geo.region" content="{geo[0]}">\n<meta name="geo.placename" content="{esc(geo[1])}">\n' if geo else ""
    meta_v = ""
    if NAVER_VERIFY: meta_v += f'<meta name="naver-site-verification" content="{esc(NAVER_VERIFY)}">\n'
    if GOOGLE_VERIFY: meta_v += f'<meta name="google-site-verification" content="{esc(GOOGLE_VERIFY)}">\n'
    lds = list(jsonld or [])
    if crumbs:
        lds.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE_URL + u} for i, (n, u) in enumerate(crumbs)]})
    ld_html = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>\n' for x in lds)
    crumb_html = ""
    if crumbs:
        crumb_html = '<nav class="crumbs" aria-label="현재 위치">' + " › ".join(
            (f'<a href="{u}">{esc(n)}</a>' if i < len(crumbs) - 1 else f"<span>{esc(n)}</span>") for i, (n, u) in enumerate(crumbs)) + "</nav>"
    nav = "".join(f'<a href="/service/{s["slug"]}/">{s["short"]}</a>' for s in SERVICES)
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canon}">
<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">
{geo_html}{meta_v}<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{BRAND}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{SITE_URL}/assets/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{BRAND} 에어컨 실외기 배관 보온재 교체·테이핑">
<meta property="og:locale" content="ko_KR">
<meta property="article:modified_time" content="{TODAY}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0d2b52">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon.png" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="alternate" type="application/rss+xml" title="{BRAND}" href="{SITE_URL}/rss.xml">
<link rel="alternate" type="text/plain" title="llms.txt" href="{SITE_URL}/llms.txt">
<meta name="author" content="{BRAND}">
<meta name="format-detection" content="telephone=no">
<link rel="stylesheet" href="/assets/style.css">
<script src="/assets/slider.js" defer></script>
{ld_html}</head>
<body>
<header class="top"><div class="wrap">
<a class="logo" href="/" aria-label="{BRAND} 홈"><span class="mark" aria-hidden="true">119</span>에어컨<b>119</b></a>
<nav class="gnb">{nav}<a href="/cases/">시공사례</a><a href="/area/">시공지역</a><a href="/guide/">관리 가이드</a><a href="/faq/">자주 묻는 질문</a></nav>
<a class="tel" href="tel:{PHONE_RAW}">{PHONE}</a>
</div></header>
<main>
{crumb_html}
{body}
</main>
<footer class="foot"><div class="wrap">
<p class="f-brand">{BRAND}</p>
<p>에어컨 실외기 배관 보온재 교체 · 보온 테이핑 · 배관 정리 | 시공 지역: {AREA_TEXT}</p>
<p>대표번호 <a href="tel:{PHONE_RAW}">{PHONE}</a>{biz_line()}</p>
<p class="f-links"><a href="/">홈</a> <a href="/cases/">시공사례</a> <a href="/area/">시공지역</a> <a href="/guide/">배관 보온 관리 가이드</a> <a href="/faq/">자주 묻는 질문</a> <a href="/about/">업체 소개</a> {''.join(f'<a href="/service/{s["slug"]}/">{s["name"]}</a> ' for s in SERVICES)}</p>
<p class="copy">© {datetime.date.today().year} {BRAND}</p>
</div></footer>
<div class="callbar"><a class="c-tel" href="tel:{PHONE_RAW}">전화 상담</a><a class="c-sms" href="sms:{PHONE_RAW}">배관 사진 문자로 보내기</a></div>
</body>
</html>
"""

def business_ld(area=None):
    return {"@context": "https://schema.org", "@type": "HVACBusiness", "@id": SITE_URL + "/#business", "name": BRAND,
            "alternateName": ["에어컨119 보온재", "에어컨 보온재 테이핑 에어컨119", "Aircon119"],
            "logo": SITE_URL + "/apple-touch-icon.png", "image": [SITE_URL + "/assets/og.png"] + [SITE_URL + curl(fn) for fn, k, *_ in CASES if k == "after"][:4],
            "knowsAbout": ["에어컨 배관 보온재 교체", "에어컨 배관 테이핑", "실외기 배관 보온", "배관 결로", "드레인 호스 보온", "배관 새들 고정"],
            "url": SITE_URL + "/", "telephone": "+82-10-9413-4686",
            "description": "에어컨 실외기 배관 보온재 교체, 보온 테이핑 재시공, 배관 정리·고정 전문",
            "areaServed": area or [{"@type": "AdministrativeArea", "name": v["full"]} for v in SIDO_INFO.values()],
            "contactPoint": {"@type": "ContactPoint", "telephone": "+82-10-9413-4686", "contactType": "customer service",
                             "areaServed": "KR", "availableLanguage": ["ko"]},
            "slogan": "에어컨 배관 보온, 급할 땐 119",
            "hasOfferCatalog": {"@type": "OfferCatalog", "name": "에어컨 배관 보온 시공", "itemListElement": [
                {"@type": "Offer", "itemOffered": {"@type": "Service", "name": s["name"], "description": s["desc"],
                 "url": f"{SITE_URL}/service/{s['slug']}/"}} for s in SERVICES]},
            **({"sameAs": SAME_AS} if SAME_AS else {}),
            **({"founder": {"@type": "Person", "name": BIZ["owner"]}} if BIZ.get("owner") else {}),
            **({"taxID": BIZ["reg_no"]} if BIZ.get("reg_no") else {}),
            **({"address": {"@type": "PostalAddress", "streetAddress": BIZ["address"], "addressCountry": "KR"}} if BIZ.get("address") else {})}

def faq_ld(items):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items]}

def write(path, content):
    fp = os.path.join(OUT, path.lstrip("/"))
    if fp.endswith("/"): fp += "index.html"
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    with open(fp, "w", encoding="utf-8") as f: f.write(content)

def svc_cards():
    return '<div class="cards">' + "".join(
        f'<a class="card" href="/service/{s["slug"]}/">{ICONS[s["icon"]]}<h3>{s["name"]}</h3><p>{esc(s["desc"])}</p></a>' for s in SERVICES) + "</div>"

def faq_html(items):
    return '<div class="faq">' + "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in items) + "</div>"

def cta(text, R=None):
    t1, t2 = (R.choice(C.BTN_TEL), R.choice(C.BTN_SMS)) if R else ("전화 상담", "문자로 사진 보내기")
    return f'<section class="cta"><p>{esc(text)}</p><div class="cta-btns"><a class="btn y" href="tel:{PHONE_RAW}">{PHONE} {t1}</a><a class="btn" href="sms:{PHONE_RAW}">{t2}</a></div></section>'

HERO_SVG = '''<svg class="hero-art" viewBox="0 0 360 260" role="img" aria-label="새 보온재와 테이프로 감싼 에어컨 실외기 배관 일러스트">
<rect width="360" height="260" rx="18" fill="#123a6b"/>
<rect x="250" y="0" width="110" height="260" fill="#1b4a83"/>
<g fill="#24578f"><rect x="250" y="40" width="110" height="4"/><rect x="250" y="120" width="110" height="4"/><rect x="250" y="200" width="110" height="4"/></g>
<rect x="30" y="120" width="170" height="110" rx="10" fill="#eef3f9"/>
<circle cx="100" cy="175" r="40" fill="#d5dfeb"/><circle cx="100" cy="175" r="34" fill="none" stroke="#9fb3c8" stroke-width="3"/>
<g stroke="#7d93ab" stroke-width="6" stroke-linecap="round"><path d="M100 175l0-26M100 175l23 13M100 175l-23 13"/></g>
<g fill="#b9c7d6"><rect x="155" y="140" width="32" height="4" rx="2"/><rect x="155" y="152" width="32" height="4" rx="2"/><rect x="155" y="164" width="32" height="4" rx="2"/><rect x="155" y="176" width="32" height="4" rx="2"/></g>
<path d="M200 190h28q14 0 14-14V60q0-14 14-14h20" fill="none" stroke="#f4f7fb" stroke-width="22" stroke-linecap="round"/>
<path d="M200 190h28q14 0 14-14V60q0-14 14-14h20" fill="none" stroke="#0d2b52" stroke-width="22" stroke-linecap="round" stroke-dasharray="6 9" opacity=".35"/>
<g fill="#ff5a1f"><rect x="231" y="150" width="22" height="6" rx="2"/><rect x="231" y="90" width="22" height="6" rx="2"/></g>
<circle cx="290" cy="46" r="7" fill="#0d2b52"/>
<g fill="#ffd27a"><circle cx="54" cy="44" r="16"/></g>
<g stroke="#ffd27a" stroke-width="3" stroke-linecap="round"><path d="M54 16v-8M54 80v-8M26 44h-8M90 44h-8M34 24l-6-6M74 64l6 6M74 24l6-6M34 64l-6 6"/></g>
</svg>'''

BEFORE_AFTER = '''<div class="ba">
<figure><svg viewBox="0 0 200 150" role="img" aria-label="햇빛에 삭아 부서진 보온재와 풀린 테이프, 드러난 동관"><rect width="200" height="150" rx="12" fill="#f1ece4"/>
<rect x="88" y="0" width="24" height="150" fill="#c77a3a"/><g fill="#d9d2c4"><rect x="84" y="0" width="32" height="30"/><rect x="84" y="62" width="32" height="20"/><rect x="84" y="118" width="32" height="32"/></g>
<g fill="#bfb6a5"><circle cx="70" cy="140" r="3"/><circle cx="60" cy="132" r="2"/><circle cx="130" cy="138" r="3"/><circle cx="140" cy="128" r="2"/></g>
<path d="M116 30q30 10 40 40" stroke="#e6dfd0" stroke-width="10" fill="none" stroke-linecap="round"/>
<g fill="#5aa9e6"><path d="M100 90q-4 8 0 12q4-4 0-12z"/><path d="M100 108q-4 8 0 12q4-4 0-12z"/></g></svg>
<figcaption><b>교체 전</b>보온재가 부서지고 테이프가 풀려 동관이 드러나 이슬이 맺힙니다.</figcaption></figure>
<figure><svg viewBox="0 0 200 150" role="img" aria-label="새 보온재와 마감 테이프로 아래에서 위로 감은 배관"><rect width="200" height="150" rx="12" fill="#e9f1fb"/>
<rect x="84" y="0" width="32" height="150" rx="6" fill="#f8fafc"/><g stroke="#0d2b52" stroke-width="6" opacity=".55"><path d="M84 146l32-12M84 126l32-12M84 106l32-12M84 86l32-12M84 66l32-12M84 46l32-12M84 26l32-12M84 6l32-12"/></g>
<g fill="#ff5a1f"><rect x="70" y="38" width="60" height="7" rx="3"/><rect x="70" y="104" width="60" height="7" rx="3"/></g>
<path d="M150 120l8 8 16-18" stroke="#1d9a5b" stroke-width="7" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>
<figcaption><b>교체 후</b>새 보온재를 씌우고 아래에서 위로 겹쳐 감은 뒤 새들로 고정합니다.</figcaption></figure>
</div>'''

PROCESS_FIXED = [("상담", "주소와 배관 사진을 문자로 보내 주세요."), ("상태 확인", "삭은 정도·동관 노출·처짐을 확인합니다."),
                 ("철거", "낡은 테이프와 보온재를 걷어냅니다."), ("보온·테이핑", "새 보온재를 씌우고 아래에서 위로 감습니다."),
                 ("마무리", "배관 고정, 벽 구멍 마감, 주변 청소까지 합니다.")]
def process_html():
    return '<ol class="steps">' + "".join(f'<li><b>{a}</b><span>{b}</span></li>' for a, b in PROCESS_FIXED) + "</ol>"

def table_html(head, rows, cap=None):
    c = f"<caption>{esc(cap)}</caption>" if cap else ""
    return ('<div class="tbl-wrap"><table class="tbl">' + c + "<thead><tr>" + "".join(f'<th scope="col">{esc(h)}</th>' for h in head) + "</tr></thead><tbody>" +
            "".join("<tr>" + "".join((f'<th scope="row">{esc(x)}</th>' if i == 0 else f"<td>{esc(x)}</td>") for i, x in enumerate(r)) + "</tr>" for r in rows) +
            "</tbody></table></div>")

def guide_links(items):
    return '<ul class="glist">' + "".join(f'<li><a href="/guide/{g["slug"]}/"><b>{esc(g["title"])}</b><span>{esc(g["sum"][:78])}…</span></a></li>' for g in items) + "</ul>"

COMPARE_HEAD = ["비교 항목", "에어컨119 시공", "흔한 덧감기 시공"]
COMPARE_ROWS = [
    ["기존 테이프·보온재", "모두 걷어내고 새로 시작", "낡은 테이프 위에 그대로 덧감기"],
    ["굵은 관·가는 관", "각각 맞는 규격으로 따로 보온", "두 관을 한꺼번에 대충 감기"],
    ["테이프 감는 방향", "아래에서 위로 반 폭 겹침", "방향·겹침 기준 없음"],
    ["실외기 연결부·벽 관통부", "끝까지 감싸고 틈 마감", "연결부 동관이 드러난 채 마감"],
    ["처진 배관", "새들로 다시 고정", "그대로 둠"],
    ["작업 판단", "테이핑만으로 될 땐 그대로 안내", "무조건 전체 교체 권유"],
    ["마무리", "부스러기 정리, 전후 사진 전달", "부스러기 방치"],
]
def compare_html():
    return table_html(COMPARE_HEAD, COMPARE_ROWS, "에어컨119 시공 방식과 흔한 덧감기 시공 비교")

def sign_list(items):
    return '<ul class="signs">' + "".join(f"<li>{esc(x)}</li>" for x in items) + "</ul>"

# ───────── 메인 ─────────
HOME_FAQ = [
    ("테이핑만 다시 해도 되나요?", "보온재가 탄력 있고 부서지지 않았다면 테이핑만 다시 해도 충분한 경우가 있습니다. 손으로 눌렀을 때 바스러지면 보온재 전체 교체를 권합니다. 사진을 보내 주시면 어느 쪽이 맞는지 먼저 알려 드립니다."),
    ("견적은 어떻게 받나요?", "실외기 대수, 배관 길이, 작업 위치(실외기실·난간 밖 앵글·외벽 등)에 따라 달라집니다. 배관 사진을 문자로 보내 주시면 대략적인 금액을 먼저 드립니다."),
    ("실외기 1대만 해도 출장 오나요?", "네. 실외기 1대부터 출장합니다. 같은 건물에 여러 대가 있으면 함께 하시는 편이 일정상 유리합니다."),
    ("가스(냉매) 충전도 하나요?", "에어컨119는 배관 보온재 교체와 테이핑을 전문으로 합니다. 작업 중 누설이 의심되는 흔적이 보이면 따로 알려 드립니다."),
    ("비 오는 날에도 작업하나요?", "배관이 젖은 채 감으면 안쪽에 습기가 갇히므로 비가 오면 일정을 조정합니다. 비를 맞지 않는 실외기실은 협의해 진행할 수 있습니다."),
    ("어느 지역까지 출장하나요?", f"{AREA_TEXT} 전 시·군·구로 출장합니다. 지역 목록에 없는 곳도 상담해 드립니다."),
]
def build_home():
    sido_links = "".join(f'<a href="/area/{k}/">{v["short"]}</a>' for k, v in SIDO_INFO.items())
    sites = "".join(f'<li><b>{n}</b>{esc(t[0])}</li>' for n, t in C.SITES[:8])
    signs = sign_list([x[0] for x in C.SIGNS[:6]])
    tips = '<ul class="checks">' + "".join(f"<li>{esc(t[0])}</li>" for t in C.TIPS) + "</ul>"
    body = f"""
<section class="hero"><div class="wrap hero-in">
<div><p class="eyebrow">에어컨 배관 보온, 급할 땐 119</p>
<h1>에어컨 실외기 배관<br>보온재 교체 · 테이핑 전문</h1>
<p class="lead">햇빛에 삭아 부서진 보온재, 풀려서 펄럭이는 테이프, 드러난 동관. 에어컨119가 낡은 보온재를 모두 걷어내고 새 보온재와 마감 테이프로 배관을 다시 감쌉니다. {AREA_TEXT} 실외기 1대부터 출장합니다.</p>
<div class="cta-btns"><a class="btn y" href="tel:{PHONE_RAW}">{PHONE} 전화 상담</a><a class="btn" href="sms:{PHONE_RAW}">배관 사진 문자로 보내기</a></div></div>
{HERO_SVG}
</div></section>
<section class="wrap summary" id="summary"><h2>에어컨119 한눈에 보기</h2><p class="sum-lead">에어컨119는 에어컨 실외기 배관 보온재 교체와 보온 테이핑, 배관 정리·고정만 전문으로 하는 출장 시공 업체입니다. {AREA_TEXT} {len(REGIONS)}개 시·군·구로 실외기 1대부터 출장하며, 배관 사진을 문자로 보내면 필요한 작업과 대략적인 비용을 먼저 안내합니다.</p>
<dl class="kv"><div><dt>전문 분야</dt><dd>배관 보온재 교체 · 보온 테이핑 · 배관 고정</dd></div><div><dt>시공 지역</dt><dd>{AREA_TEXT} (시·군·구 {len(REGIONS)}곳)</dd></div><div><dt>최소 작업</dt><dd>실외기 1대부터</dd></div><div><dt>상담 방법</dt><dd>전화 · 문자(배관 사진) {PHONE}</dd></div><div><dt>테이핑 원칙</dt><dd>기존 철거 후 아래에서 위로 반 폭 겹침</dd></div><div><dt>하지 않는 일</dt><dd>냉매 충전 · 에어컨 수리 · 설치</dd></div></dl></section>
<section class="wrap"><h2>시공 항목</h2>{svc_cards()}</section>
<section class="wrap"><h2>시공사례</h2><p>실제 작업 현장의 교체 전·후 사진입니다.</p>{slider(CASES)}<p><a class="more" href="/cases/">시공사례 전체 보기 →</a></p></section>
<section class="wrap"><h2>이런 증상이면 교체할 때입니다</h2>{signs}<p>두 가지 이상 해당하면 배관 사진을 보내 상담해 보세요.</p></section>
<section class="wrap"><h2>에어컨119 테이핑 원칙</h2>{tips}<p><a class="more" href="/guide/">배관 보온 관리 가이드 보기 →</a></p></section>
<section class="wrap"><h2>에어컨119 시공은 이렇게 다릅니다</h2><p>겉만 새것처럼 보이게 덧감는 시공과 무엇이 다른지 비교해 보세요.</p>{compare_html()}</section>
<section class="wrap"><h2>이런 현장을 작업합니다</h2><ul class="sites">{sites}</ul></section>
<section class="wrap"><h2>시공 순서</h2>{process_html()}</section>
<section class="wrap"><h2>시공 지역</h2><p>시·도를 고르면 시·군·구별 시공 안내를 볼 수 있습니다.</p><div class="chips">{sido_links}</div><p><a class="more" href="/area/">시·군·구 전체 보기 →</a></p></section>
<section class="wrap"><h2>배관 보온 궁금증 해결</h2>{guide_links(G.GUIDES[:6])}<p><a class="more" href="/guide/">가이드 전체 보기 →</a></p></section>
<section class="wrap"><h2>자주 묻는 질문</h2>{faq_html(HOME_FAQ)}<p><a class="more" href="/faq/">질문 전체 보기 →</a></p></section>
{cta("주소와 실외기 배관 사진만 보내 주시면 필요한 작업과 대략적인 비용을 알려 드립니다. 상담 " + PHONE)}
"""
    write("/", page("/", "에어컨119 | 에어컨 배관 보온재 교체·테이핑 전문 (서울·경기·인천·충청)",
        f"에어컨 실외기 배관 보온재 교체, 보온 테이핑 재시공, 배관 정리·고정 전문 에어컨119. {AREA_TEXT} 실외기 1대부터 출장. 상담 {PHONE}",
        body, [business_ld(), faq_ld(HOME_FAQ), {"@context": "https://schema.org", "@type": "WebSite", "@id": SITE_URL + "/#website",
               "url": SITE_URL + "/", "name": BRAND, "alternateName": ["에어컨 119", "119aircon"], "inLanguage": "ko-KR", "publisher": {"@id": SITE_URL + "/#business"}},
               {"@context": "https://schema.org", "@type": "WebPage", "@id": SITE_URL + "/#webpage", "url": SITE_URL + "/", "name": BRAND,
                "isPartOf": {"@id": SITE_URL + "/#website"}, "about": {"@id": SITE_URL + "/#business"}, "dateModified": TODAY, "inLanguage": "ko-KR",
                "speakable": {"@type": "SpeakableSpecification", "cssSelector": ["#summary .sum-lead"]}}]))

# ───────── 서비스 페이지 ─────────
SVC_DETAIL = {
 "insulation": [
    ("이런 경우 보온재 교체가 필요합니다", ["보온재를 누르면 바스러지거나 가루가 떨어질 때", "보온재 사이로 구리색 동관이 드러났을 때", "냉방 중 배관에서 물방울이 떨어질 때", "새나 벌레가 보온재를 쪼아 구멍이 났을 때"]),
    ("작업 내용", ["낡은 테이프·보온재 전부 철거", "굵은 관·가는 관 각각 새 보온재 시공", "실외기 연결부부터 벽 관통부까지 빈틈없이 감싸기", "마감 테이핑과 배관 고정까지 함께 진행"])],
 "taping": [
    ("이런 경우 테이핑 재시공이 필요합니다", ["테이프가 풀려 바람에 펄럭일 때", "테이프가 하얗게 바래고 갈라졌을 때", "보온재는 멀쩡한데 겉 마감만 낡았을 때", "예전에 위에서 아래로 감아 빗물이 스며들 때"]),
    ("작업 내용", ["풀리고 바랜 테이프 철거", "아래에서 위로 반 폭씩 겹쳐 감기", "실외기 쪽 끝부분과 이음매 꼼꼼히 마감", "테이프 끝 풀림 방지 고정"])],
 "pipe": [
    ("이런 경우 배관 정리가 필요합니다", ["배관이 처져 바람에 흔들릴 때", "고정 새들이 빠져 배관이 벽에서 떨어졌을 때", "벽 관통 구멍 틈으로 빗물·벌레가 들어올 때", "드레인 호스가 엉켜 물이 고이거나 겨울에 얼 때"]),
    ("작업 내용", ["처진 배관 새들 고정", "벽 관통부 틈 마감", "드레인 호스 정리와 보온", "배관·전선 가지런히 정리"])],
}
SVC_SUM = {
 "insulation": "배관 보온재 교체는 햇빛에 삭아 부서진 보온재를 모두 걷어내고, 굵은 관과 가는 관을 각각 맞는 규격의 새 보온재로 감싼 뒤 테이프로 마감하는 작업입니다. 보온재를 눌렀을 때 바스러지거나 동관이 드러났거나 배관에서 물이 떨어진다면 교체할 때입니다.",
 "taping": "보온 테이핑 재시공은 보온재는 쓸 만한데 겉 테이프가 풀리거나 바랜 경우, 기존 테이프를 걷어내고 아래에서 위로 반 폭씩 겹쳐 다시 감는 작업입니다. 덧감지 않고 처음부터 다시 감아야 빗물이 스미지 않고 오래갑니다.",
 "pipe": "배관 정리·고정은 처진 배관을 새들로 벽에 고정하고, 벽 관통부 틈을 막고, 드레인 호스를 정리하는 작업입니다. 배관이 흔들리지 않아야 보온재와 테이프도 오래가고 실외기 주변도 깔끔해집니다.",
}
def build_services():
    for s in SERVICES:
        blocks = SVC_DETAIL[s["slug"]]
        others = "".join(f'<a href="/service/{o["slug"]}/">{o["name"]}</a>' for o in SERVICES if o is not s)
        sido_links = "".join(f'<a href="/area/{k}/">{v["short"]} {s["short"]}</a>' for k, v in SIDO_INFO.items())
        blk = "".join(f'<section class="wrap"><h2>{h}</h2><ul class="checks">' + "".join(f"<li>{esc(x)}</li>" for x in items) + "</ul></section>" for h, items in blocks)
        lines = "".join(f"<li>{esc(x)}</li>" for x in C.SVC_LINES[s["slug"]])
        path = f"/service/{s['slug']}/"
        body = f"""
<section class="hero sm"><div class="wrap"><div class="svc-head">{ICONS[s['icon']]}<div><p class="eyebrow">에어컨119 시공 항목</p><h1>{s['name']}</h1><p class="lead">{esc(s['desc'])}</p></div></div></div></section>
<section class="wrap summary" id="summary"><h2>{s['name']} 핵심 요약</h2><p class="sum-lead">{esc(SVC_SUM[s['slug']])}</p><p class="upd">최종 업데이트 <time datetime="{TODAY}">{TODAY}</time></p></section>
{blk}
<section class="wrap"><h2>시공사례</h2>{slider(CASES)}<p><a class="more" href="/cases/">시공사례 전체 보기 →</a></p></section>
<section class="wrap"><h2>에어컨119 {s['short']} 작업 기준</h2><ul class="checks">{lines}</ul></section>
<section class="wrap"><h2>시공 순서</h2>{process_html()}</section>
<section class="wrap"><h2>{s['name']} 자주 묻는 질문</h2>{faq_html(G.SVC_FAQ[s['slug']])}</section>
<section class="wrap"><h2>{s['short']} 관련 가이드</h2>{guide_links(G.guides_for(s['slug']))}</section>
<section class="wrap"><h2>지역별 {s['short']}</h2><div class="chips">{sido_links}</div></section>
<section class="wrap"><h2>함께 많이 하는 작업</h2><div class="chips">{others}</div></section>
{cta(f"{s['name']} 상담은 {PHONE}. 배관 사진을 문자로 보내 주시면 더 빠르게 안내해 드립니다.")}
"""
        write(path, page(path, f"에어컨 {s['name']} 전문 | 에어컨119", f"에어컨 실외기 {s['name']} 출장 시공. {s['desc']} 상담 {PHONE}", body,
                         [business_ld(), {"@context": "https://schema.org", "@type": "Service", "serviceType": s["name"], "name": f"에어컨 {s['name']}",
                          "description": s["desc"], "provider": {"@id": SITE_URL + "/#business"}, "url": SITE_URL + path,
                          "areaServed": [{"@type": "AdministrativeArea", "name": v["full"]} for v in SIDO_INFO.values()]},
                          faq_ld(G.SVC_FAQ[s["slug"]]),
                          {"@context": "https://schema.org", "@type": "WebPage", "@id": SITE_URL + path + "#webpage", "url": SITE_URL + path,
                           "dateModified": TODAY, "inLanguage": "ko-KR", "isPartOf": {"@id": SITE_URL + "/#website"},
                           "speakable": {"@type": "SpeakableSpecification", "cssSelector": ["#summary .sum-lead"]}}],
                         [("홈", "/"), (s["name"], path)]))

# ───────── 지역 페이지 ─────────
DESCS = {}
def build_region(r, idx, lst):
    R = rng_for("aircon119" + r["sido_slug"] + r["slug"])
    rr, s, sd = r["label"], r["short"], r["sido_short"]
    def f(t): return t.format(r=rr, s=s, p=PHONE, sd=sd)
    def V(t): return C.vary(t, R)
    title = C.make_title(R, rr)
    h1 = C.make_h1(R, rr)
    desc = C.make_desc(R, rr, PHONE)
    opening = V(C.make_opening(R, f))
    flavor = [V(C.sido_flavor(R, r["sido_slug"], sd)), V(f(R.choice(C.KIND_FLAVOR[r["kind"]])))]
    R.shuffle(flavor)
    svc_order = SERVICES[:]; R.shuffle(svc_order)
    cards = '<div class="cards">' + "".join(
        f'<a class="card" href="/service/{x["slug"]}/">{ICONS[x["icon"]]}<h3>{s} {x["short"]}</h3><p>{esc(V(R.choice(C.SVC_LINES[x["slug"]])))}</p></a>' for x in svc_order) + "</div>"
    sites = R.sample(C.SITES, 4)
    sites_html = '<ul class="sites">' + "".join(f'<li><b>{s} {n}</b>{esc(V(R.choice(t)))}</li>' for n, t in sites) + "</ul>"
    faqs = [(q, V(a)) for q, a in C.make_faqs(R, f, 5)]
    near = [x for j, x in enumerate(lst) if x is not r and abs(j - idx) <= 5][:8]
    if r["parent"]:
        sib = [x for x in lst if x["parent"] == r["parent"] and x is not r]
        near = sib + [x for x in near if x not in sib]
    near_html = "".join(f'<a href="{x["url"]}">{(x["name"] + " " + R.choice(C.NEAR_SUFFIX)).strip()}</a>' for x in near[:10])
    sum_txt, sum_html = C.summary_html(R, rr, s, r["sido_full"], r["name"], PHONE, esc, V)
    facts = [V(R.choice(x)) for x in R.sample(C.FACTS, 2)]
    facts_html = '<ul class="facts">' + "".join(f"<li>{esc(x)}</li>" for x in facts) + f'</ul><p><a class="more" href="/guide/">{R.choice(C.FACT_MORE)}</a></p>'
    signs = [R.choice(x) for x in R.sample(C.SIGNS, 4)]
    signs_html = sign_list(signs) + f"<p>{esc(V(R.choice(C.SIGN_TAIL)))}</p>"
    costs = R.sample(C.COST, 3)
    cost_html = '<dl class="cost">' + "".join(f"<div><dt>{esc(R.choice(n))}</dt><dd>{esc(V(R.choice(t)))}</dd></div>" for n, t in costs) + "</dl>"
    tips = [V(R.choice(x)) for x in R.sample(C.TIPS, 3)]
    tips_html = '<ul class="checks">' + "".join(f"<li>{esc(x)}</li>" for x in tips) + "</ul>"
    pics = R.sample(CASES, 8)
    case_h2 = R.choice(["에어컨119 시공사례", "실제 작업 사진", "최근 시공 현장 사진", "보온재 교체 전·후 사진", "작업 현장 모음"])
    rg = R.sample(G.GUIDES, 3)
    order = ["svc", "sites", "proc", "faq", "fact", "sign", "cost", "tip", "cases", "guide"]
    R.shuffle(order)
    blocks = {
        "svc": f'<section class="wrap"><h2>{f(R.choice(C.SVC_H2))}</h2>{cards}</section>',
        "sites": f'<section class="wrap"><h2>{f(R.choice(C.SITE_H2))}</h2>{sites_html}</section>',
        "proc": f'<section class="wrap"><h2>{f(R.choice(C.PROC_H2))}</h2>{C.process_html(R, esc)}</section>',
        "faq": f'<section class="wrap"><h2>{f(R.choice(C.FAQ_H2))}</h2>{faq_html(faqs)}</section>',
        "fact": f'<section class="wrap"><h2>{f(R.choice(C.FACT_H2))}</h2>{facts_html}</section>',
        "sign": f'<section class="wrap"><h2>{f(R.choice(C.SIGN_H2))}</h2>{signs_html}</section>',
        "cost": f'<section class="wrap"><h2>{f(R.choice(C.COST_H2))}</h2>{cost_html}</section>',
        "tip": f'<section class="wrap"><h2>{f(R.choice(C.TIP_H2))}</h2>{tips_html}</section>',
        "guide": f'<section class="wrap"><h2>{esc(f(R.choice(["{s} 고객님이 많이 찾는 배관 정보", "알아 두면 좋은 배관 보온 정보", "더 궁금하다면", "배관 보온 가이드"])))}</h2>{guide_links(rg)}</section>',
        "cases": f'<section class="wrap"><h2>{case_h2}</h2>{slider(pics)}<p><a class="more" href="/cases/">{R.choice(["사진 전체 보기 →", "시공사례 더 보기 →", "다른 현장 사진 보기 →"])}</a></p></section>',
    }
    body = f"""
<section class="hero sm"><div class="wrap">
<p class="eyebrow">{esc(r['sido_full'])} · {esc(r['name'])}</p>
<h1>{esc(h1)}</h1>
<p class="lead">{esc(opening)}</p>
<div class="cta-btns"><a class="btn y" href="tel:{PHONE_RAW}">{PHONE} {R.choice(C.BTN_TEL)}</a><a class="btn" href="sms:{PHONE_RAW}">{R.choice(C.BTN_SMS)}</a></div>
</div></section>
<section class="wrap summary" id="summary"><h2>{f(R.choice(C.SUM_H2))}</h2>{sum_html}<p class="upd">{R.choice(C.UPD_LABEL)} <time datetime="{TODAY}">{TODAY}</time></p></section>
<section class="wrap intro"><p>{esc(flavor[0])}</p><p>{esc(flavor[1])}</p></section>
{''.join(blocks[k] for k in order)}
<section class="wrap"><h2>{esc(f(R.choice(C.NEAR_H2)))}</h2><div class="chips">{near_html}<a href="/area/{r['sido_slug']}/">{esc(sd)} 전체 지역</a></div></section>
{cta(V(C.make_close(R, f)), R)}
"""
    crumbs = [("홈", "/"), ("시공지역", "/area/"), (r["sido_short"], f"/area/{r['sido_slug']}/"), (r["name"], r["url"])]
    area_name = f"{r['sido_full']} {r['name']}"
    area = {"@type": "AdministrativeArea", "name": area_name, "containedInPlace": {"@type": "AdministrativeArea", "name": r["sido_full"]}}
    url = SITE_URL + r["url"]
    webpage = {"@context": "https://schema.org", "@type": "WebPage", "@id": url + "#webpage", "url": url, "name": title,
               "description": desc, "inLanguage": "ko-KR", "dateModified": TODAY, "isPartOf": {"@id": SITE_URL + "/#website"},
               "about": {"@id": SITE_URL + "/#business"}, "abstract": sum_txt,
               "speakable": {"@type": "SpeakableSpecification", "cssSelector": ["#summary .sum-lead"]},
               "primaryImageOfPage": {"@type": "ImageObject", "url": SITE_URL + curl(pics[0][0])}}
    svcs = [{"@context": "https://schema.org", "@type": "Service", "serviceType": x["name"], "name": f"{area_name} 에어컨 {x['name']}",
             "description": x["desc"], "areaServed": area, "provider": {"@id": SITE_URL + "/#business"}, "url": url} for x in SERVICES]
    DESCS[r["url"]] = desc
    write(r["url"], page(r["url"], title, desc, body, [business_ld(area), webpage, faq_ld(faqs)] + svcs, crumbs,
                         geo=(GEO_CODE[r["sido_slug"]], area_name)))
    return title

SIDO_LEAD = {
 "seoul": "서울 25개 구 아파트 실외기실, 다세대 외벽, 상가 옥상 실외기 배관의 보온재 교체와 테이핑을 합니다.",
 "gyeonggi": "경기 31개 시·군 아파트, 빌라, 단독주택, 상가·공장 실외기 배관의 보온재 교체와 테이핑을 합니다.",
 "incheon": "인천 원도심과 송도·청라·검단 신도시, 강화·옹진까지 실외기 배관 보온재 교체와 테이핑을 합니다.",
 "chungbuk": "청주를 비롯한 충북 전 시·군 실외기 배관 보온재 교체와 테이핑, 배관 고정 작업을 합니다.",
 "chungnam": "천안·아산을 비롯한 충남 전 시·군 실외기 배관 보온재 교체와 테이핑, 배관 고정 작업을 합니다.",
}
def build_sido():
    for k, v in SIDO_INFO.items():
        path = f"/area/{k}/"
        links = "".join(f'<a href="{x["url"]}">{x["name"]}</a>' for x in v["regions"])
        sfaq = [(f"{v['short']} 어느 지역까지 출장하나요?", f"{v['full']} {len(v['regions'])}개 시·군·구 전 지역으로 출장합니다. 목록에 없는 곳도 상담해 드립니다."),
                (f"{v['short']}에서 실외기 1대만 해도 오나요?", "네. 실외기 1대부터 출장합니다. 같은 건물·단지 여러 대를 묶으면 일정과 비용 면에서 유리합니다."),
                ("견적은 어떻게 받나요?", f"실외기와 배관이 보이는 사진 두세 장과 지역을 {PHONE}으로 문자 보내 주시면 대략적인 금액을 먼저 알려 드립니다."),
                ("테이핑만 다시 해도 되나요?", "보온재가 탄력 있고 부서지지 않았다면 테이핑만으로 충분한 경우가 있습니다. 사진으로 먼저 판단해 드립니다.")]
        body = f"""
<section class="hero sm"><div class="wrap"><p class="eyebrow">{v['full']}</p>
<h1>{v['short']} 에어컨 배관 보온재 교체 · 테이핑 시공 지역</h1>
<p class="lead">{esc(SIDO_LEAD[k])} {esc(C.SIDO_TRAITS[k][0][0])} 지역이라 {esc(C.SIDO_TRAITS[k][0][1])}.</p></div></section>
<section class="wrap summary" id="summary"><h2>{v['short']} 시공 안내 요약</h2><p class="sum-lead">에어컨119는 {v['full']} {len(v['regions'])}개 시·군·구 전 지역으로 출장해 에어컨 실외기 배관 보온재 교체, 보온 테이핑 재시공, 배관 정리·고정을 합니다. 실외기 1대부터 작업하며, 배관 사진을 문자({PHONE})로 보내면 대략적인 비용을 먼저 안내합니다.</p><p class="upd">최종 업데이트 <time datetime="{TODAY}">{TODAY}</time></p></section>
<section class="wrap"><h2>{v['short']} 시·군·구 선택</h2><div class="chips">{links}</div></section>
<section class="wrap"><h2>{v['short']} 시공 항목</h2>{svc_cards()}</section>
<section class="wrap"><h2>{v['short']} 시공사례</h2>{slider(rng_for("sido" + k).sample(CASES, 8))}<p><a class="more" href="/cases/">시공사례 전체 보기 →</a></p></section>
<section class="wrap"><h2>시공 방식 비교</h2>{compare_html()}</section>
<section class="wrap"><h2>{v['short']} 자주 묻는 질문</h2>{faq_html(sfaq)}</section>
<section class="wrap"><h2>배관 보온 가이드</h2>{guide_links(rng_for("g" + k).sample(G.GUIDES, 4))}</section>
{cta(f"{v['short']} 전 지역 출장, 실외기 1대부터. 상담 {PHONE}")}
"""
        write(path, page(path, f"{v['short']} 에어컨 보온재 교체·배관 테이핑 시공 지역 | 에어컨119",
                         f"{v['full']} 시·군·구별 에어컨 실외기 배관 보온재 교체, 보온 테이핑, 배관 정리·고정 안내. 상담 {PHONE}", body,
                         [business_ld({"@type": "AdministrativeArea", "name": v["full"]}), faq_ld(sfaq),
                          {"@context": "https://schema.org", "@type": "ItemList", "name": f"{v['short']} 에어컨 보온재 교체 시공 지역",
                           "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": x["label"], "url": SITE_URL + x["url"]} for i, x in enumerate(v["regions"])]}],
                         [("홈", "/"), ("시공지역", "/area/"), (v["short"], path)]))
    allh = "".join(f'<section class="wrap"><h2><a href="/area/{k}/">{v["full"]}</a></h2><div class="chips">' +
                   "".join(f'<a href="{x["url"]}">{x["name"]}</a>' for x in v["regions"]) + "</div></section>" for k, v in SIDO_INFO.items())
    body = f'<section class="hero sm"><div class="wrap"><h1>에어컨119 시공 지역</h1><p class="lead">{AREA_TEXT} 시·군·구로 출장합니다. 지역을 고르면 해당 지역 시공 안내를 볼 수 있습니다.</p></div></section>{allh}{cta("목록에 없는 지역도 상담해 드립니다. " + PHONE)}'
    write("/area/", page("/area/", "서울·경기·인천·충북·충남 에어컨 보온재 교체 시공 지역 | 에어컨119",
                         f"{AREA_TEXT} 시·군·구 에어컨 실외기 배관 보온재 교체와 테이핑 출장 시공. 상담 {PHONE}", body,
                         [business_ld()], [("홈", "/"), ("시공지역", "/area/")]))

# ───────── 가이드 페이지 (/guide/) ─────────
GUIDE_FAQ = [
    ("에어컨 배관 보온재는 왜 삭나요?", "실외기 쪽 배관은 햇빛의 자외선과 비바람을 그대로 받습니다. 보온재와 마감 테이프가 자외선에 오래 노출되면 겉부터 바래고 딱딱해져 갈라지고 부스러집니다."),
    ("보온재가 벗겨지면 어떤 문제가 생기나요?", "드러난 동관 표면에 냉방 중 이슬이 맺혀 물이 떨어지고 벽에 물자국이 생길 수 있습니다. 또 냉매가 지나는 배관이 바깥 열을 받아 냉방 효율이 떨어질 수 있습니다."),
    ("테이프는 어느 방향으로 감아야 하나요?", "아래에서 위로 감는 것이 원칙입니다. 그래야 겹친 부분이 기와처럼 빗물을 흘려보내 틈으로 물이 스미지 않습니다."),
    ("굵은 배관만 감싸면 되나요?", "아닙니다. 굵은 관과 가는 관 두 줄 모두 보온재로 감싸야 합니다. 한쪽이라도 드러나면 결로와 냉기 손실이 생길 수 있습니다."),
    ("드레인 호스도 감싸야 하나요?", "필수는 아니지만 감싸 두면 겨울철 얼어붙는 것과 호스 겉면 결로를 줄이는 데 도움이 됩니다."),
    ("테이핑만 다시 해도 되는 경우는 언제인가요?", "보온재가 탄력 있고 손으로 눌렀을 때 부스러지지 않으면 테이핑만 다시 해도 되는 경우가 있습니다. 보온재가 바스러지면 전체 교체가 필요합니다."),
]
def build_guide():
    facts = '<ul class="facts">' + "".join(f"<li>{esc(x[0])}</li>" for x in C.FACTS) + "</ul>"
    tips = '<ol class="howto">' + "".join(f"<li>{esc(t[0])}</li>" for t in C.TIPS) + "</ol>"
    signs = sign_list([x[0] for x in C.SIGNS])
    body = f"""
<section class="hero sm"><div class="wrap"><p class="eyebrow">에어컨119 자료실</p><h1>에어컨 실외기 배관 보온재 관리 가이드</h1>
<p class="lead">보온재가 왜 삭는지, 언제 바꿔야 하는지, 테이프는 어떻게 감아야 오래가는지 한 페이지에 정리했습니다.</p></div></section>
<section class="wrap summary" id="summary"><h2>핵심 요약</h2><p class="sum-lead">에어컨 냉매 배관은 굵은 관과 가는 관 두 줄 모두 보온재로 감싸야 하고, 겉 마감 테이프는 아래에서 위로 반씩 겹쳐 감아야 빗물이 스미지 않습니다. 햇빛을 받는 배관은 몇 해 지나면 보온재가 삭기 시작하므로, 부스러지거나 동관이 드러나면 보온재를 교체하는 것이 좋습니다.</p><p class="upd">최종 업데이트 <time datetime="{TODAY}">{TODAY}</time></p></section>
<section class="wrap"><h2>주제별 가이드</h2>{guide_links(G.GUIDES)}</section>
<section class="wrap"><h2>보온재 교체 신호</h2>{signs}</section>
<section class="wrap"><h2>오래가는 테이핑 순서</h2>{tips}</section>
<section class="wrap"><h2>알아 두면 좋은 배관 보온 상식</h2>{facts}</section>
<section class="wrap"><h2>자주 묻는 질문</h2>{faq_html(GUIDE_FAQ)}</section>
<section class="wrap"><p class="note">이 페이지는 일반적인 관리 안내입니다. 냉매 누설, 실외기 고장처럼 보온재와 관계없는 문제는 제조사 서비스센터나 냉동공조 전문 업체의 점검을 받으세요.</p></section>
{cta("직접 하기 어렵다면 배관 사진을 보내 주세요. 상담 " + PHONE)}
"""
    howto = {"@context": "https://schema.org", "@type": "HowTo", "name": "에어컨 실외기 배관 보온 테이핑 순서", "inLanguage": "ko-KR",
             "step": [{"@type": "HowToStep", "position": i + 1, "text": t[0]} for i, t in enumerate(C.TIPS)]}
    art = {"@context": "https://schema.org", "@type": "Article", "headline": "에어컨 실외기 배관 보온재 관리 가이드", "inLanguage": "ko-KR",
           "dateModified": TODAY, "author": {"@id": SITE_URL + "/#business"}, "publisher": {"@id": SITE_URL + "/#business"},
           "mainEntityOfPage": SITE_URL + "/guide/"}
    write("/guide/", page("/guide/", "에어컨 배관 보온재 교체 시기·테이핑 방법 정리 | 에어컨119",
          "에어컨 실외기 배관 보온재가 삭는 이유, 교체 신호, 아래에서 위로 감는 테이핑 방법, 드레인 호스 보온까지 정리했습니다.",
          body, [business_ld(), art, howto, faq_ld(GUIDE_FAQ),
                 {"@context": "https://schema.org", "@type": "ItemList", "name": "에어컨 배관 보온 가이드 목록",
                  "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": g["title"], "url": f"{SITE_URL}/guide/{g['slug']}/"} for i, g in enumerate(G.GUIDES)]}],
          [("홈", "/"), ("배관 보온 관리 가이드", "/guide/")]))

def section_html(sec):
    h, kind = sec[0], sec[1]
    if kind == "p": inner = "".join(f"<p>{esc(x)}</p>" for x in sec[2])
    elif kind == "ul": inner = '<ul class="checks">' + "".join(f"<li>{esc(x)}</li>" for x in sec[2]) + "</ul>"
    elif kind == "ol": inner = '<ol class="howto">' + "".join(f"<li>{esc(x)}</li>" for x in sec[2]) + "</ol>"
    else: inner = table_html(sec[2], sec[3])
    return f'<section class="wrap"><h2>{esc(h)}</h2>{inner}</section>'

def build_guide_articles():
    for i, g in enumerate(G.GUIDES):
        path = f"/guide/{g['slug']}/"
        R = rng_for("guide" + g["slug"])
        pics = R.sample(CASES, 6)
        toc = '<nav class="toc" aria-label="목차"><b>목차</b><ol>' + "".join(f'<li><a href="#s{j+1}">{esc(sec[0])}</a></li>' for j, sec in enumerate(g["sections"])) + '<li><a href="#faq">자주 묻는 질문</a></li></ol></nav>'
        secs = "".join(section_html(sec).replace('<section class="wrap">', f'<section class="wrap" id="s{j+1}">', 1) for j, sec in enumerate(g["sections"]))
        svc = "".join(f'<a href="/service/{x}/">{next(s["name"] for s in SERVICES if s["slug"] == x)}</a>' for x in g["svc"])
        rel = [x for x in G.GUIDES if x is not g]
        rel = [x for x in rel if set(x["svc"]) & set(g["svc"])][:3] + [G.GUIDES[(i + 1) % len(G.GUIDES)]]
        seen, rel2 = set(), []
        for x in rel:
            if x["slug"] not in seen and x is not g: seen.add(x["slug"]); rel2.append(x)
        sido = "".join(f'<a href="/area/{k}/">{v["short"]}</a>' for k, v in SIDO_INFO.items())
        body = f"""
<article>
<section class="hero sm"><div class="wrap"><p class="eyebrow">에어컨119 배관 보온 가이드</p><h1>{esc(g['h1'])}</h1>
<p class="lead">{esc(g['desc'])}</p><p class="byline">작성 {BRAND} 시공팀 · 최종 업데이트 <time datetime="{TODAY}">{TODAY}</time></p></div></section>
<section class="wrap summary" id="summary"><h2>결론부터 말하면</h2><p class="sum-lead">{esc(g['sum'])}</p></section>
<div class="wrap">{toc}</div>
{secs}
<section class="wrap"><h2>실제 시공 사진</h2>{slider(pics)}</section>
<section class="wrap" id="faq"><h2>자주 묻는 질문</h2>{faq_html(g['faq'])}</section>
<section class="wrap"><h2>관련 시공</h2><div class="chips">{svc}</div></section>
<section class="wrap"><h2>함께 보면 좋은 글</h2>{guide_links(rel2)}</section>
<section class="wrap"><h2>시공 지역</h2><div class="chips">{sido}</div></section>
<section class="wrap"><p class="note">이 글은 에어컨119가 현장에서 작업하며 정리한 일반 안내입니다. 냉매 누설이나 에어컨 고장은 제조사 서비스센터 또는 냉동공조 전문 업체 점검을 받으세요.</p></section>
</article>
{cta("사진만 보내 주시면 우리 집 배관에 맞는 방법을 알려 드립니다. 상담 " + PHONE)}
"""
        art = {"@context": "https://schema.org", "@type": "Article", "@id": SITE_URL + path + "#article", "headline": g["title"], "description": g["desc"],
               "inLanguage": "ko-KR", "datePublished": "2026-12-18", "dateModified": TODAY, "keywords": ", ".join(g["kw"]),
               "author": {"@type": "Organization", "@id": SITE_URL + "/#business", "name": BRAND, "url": SITE_URL + "/about/"},
               "publisher": {"@id": SITE_URL + "/#business"}, "mainEntityOfPage": SITE_URL + path,
               "image": [SITE_URL + curl(pics[0][0]), f"{SITE_URL}/assets/og.png"], "abstract": g["sum"],
               "about": [{"@type": "Thing", "name": k} for k in g["kw"]],
               "speakable": {"@type": "SpeakableSpecification", "cssSelector": ["#summary .sum-lead"]}}
        lds = [art, faq_ld(g["faq"])]
        if g.get("howto"):
            steps = next(sec[2] for sec in g["sections"] if sec[1] == "ol")
            lds.append({"@context": "https://schema.org", "@type": "HowTo", "name": g["h1"], "inLanguage": "ko-KR",
                        "step": [{"@type": "HowToStep", "position": j + 1, "text": t} for j, t in enumerate(steps)]})
        DESCS[path] = g["desc"]
        write(path, page(path, f"{g['title']} | {BRAND}", g["desc"], body, lds,
                         [("홈", "/"), ("배관 보온 관리 가이드", "/guide/"), (g["title"], path)], og_type="article"))

def all_faqs():
    seen, out = set(), []
    for q, a in HOME_FAQ + GUIDE_FAQ + [x for v in G.SVC_FAQ.values() for x in v] + [x for g in G.GUIDES for x in g["faq"]]:
        if q not in seen: seen.add(q); out.append((q, a))
    return out

def build_faq():
    groups = [("상담·견적", HOME_FAQ), ("배관 보온 상식", GUIDE_FAQ)] + [(s["name"], G.SVC_FAQ[s["slug"]]) for s in SERVICES]
    groups.append(("상황별 질문", [x for g in G.GUIDES for x in g["faq"]]))
    seen, html_g, flat = set(), "", []
    for name, items in groups:
        items = [x for x in items if x[0] not in seen]
        for q, _ in items: seen.add(q)
        flat += items
        if items: html_g += f'<section class="wrap"><h2>{esc(name)}</h2>{faq_html(items)}</section>'
    body = f"""
<section class="hero sm"><div class="wrap"><p class="eyebrow">에어컨119 고객센터</p><h1>에어컨 배관 보온재 교체 · 테이핑 자주 묻는 질문</h1>
<p class="lead">견적, 작업 방식, 테이핑만 해도 되는지, 결로, 겨울 관리까지 고객님들이 실제로 많이 물어보시는 질문 {len(flat)}개를 모았습니다.</p></div></section>
{html_g}
{cta("여기에 없는 질문은 전화나 문자로 편하게 물어보세요. " + PHONE)}
"""
    write("/faq/", page("/faq/", f"에어컨 배관 보온재 교체 자주 묻는 질문 {len(flat)}가지 | {BRAND}",
          f"에어컨 실외기 배관 보온재 교체·테이핑 비용, 작업 시간, 테이핑만 해도 되는지, 결로·물 떨어짐, 겨울 관리 등 자주 묻는 질문 {len(flat)}가지를 정리했습니다.",
          body, [faq_ld(flat), business_ld()], [("홈", "/"), ("자주 묻는 질문", "/faq/")]))
    DESCS["/faq/"] = "에어컨 배관 보온재 교체·테이핑 자주 묻는 질문 모음"
    return len(flat)

def build_about():
    biz = [("상호", BRAND), ("대표번호", PHONE), ("전문 분야", "에어컨 실외기 배관 보온재 교체 · 보온 테이핑 · 배관 정리·고정"),
           ("시공 지역", f"{AREA_TEXT} (시·군·구 {len(REGIONS)}곳)"), ("최소 작업", "실외기 1대부터"), ("상담 방법", "전화 또는 문자(배관 사진 전송)")]
    if BIZ.get("owner"): biz.insert(1, ("대표", BIZ["owner"]))
    if BIZ.get("reg_no"): biz.append(("사업자등록번호", BIZ["reg_no"]))
    if BIZ.get("address"): biz.append(("주소", BIZ["address"]))
    kv = '<dl class="kv">' + "".join(f"<div><dt>{esc(a)}</dt><dd>{esc(b)}</dd></div>" for a, b in biz) + "</dl>"
    promise = ["테이핑만으로 충분하면 보온재 교체를 권하지 않고 그대로 말씀드립니다.", "낡은 테이프 위에 덧감지 않고 모두 걷어낸 뒤 다시 시공합니다.",
               "굵은 관과 가는 관을 각각 맞는 규격의 보온재로 따로 감쌉니다.", "테이프는 아래에서 위로 반 폭씩 겹쳐 감아 빗물이 스미지 않게 합니다.",
               "현장에서 추가 작업이 필요하면 작업 전에 먼저 설명하고 동의를 받습니다.", "철거 부스러기를 정리하고 작업 전후 사진을 보내 드립니다."]
    body = f"""
<section class="hero sm"><div class="wrap"><p class="eyebrow">업체 소개</p><h1>에어컨 배관 보온만 하는 곳, 에어컨119</h1>
<p class="lead">에어컨 설치도, 수리도, 냉매 충전도 하지 않습니다. 실외기 배관 보온재 교체와 테이핑, 배관 정리만 합니다. 한 가지만 하기 때문에 그 한 가지를 제대로 합니다.</p></div></section>
<section class="wrap summary" id="summary"><h2>업체 정보</h2>{kv}</section>
<section class="wrap"><h2>에어컨119의 약속</h2><ul class="checks">{''.join(f"<li>{esc(x)}</li>" for x in promise)}</ul></section>
<section class="wrap"><h2>시공 방식 비교</h2>{compare_html()}</section>
<section class="wrap"><h2>하는 일과 하지 않는 일</h2>{table_html(["구분", "내용"], [["하는 일", "배관 보온재 교체, 보온 테이핑 재시공, 배관 새들 고정, 벽 관통부 마감, 드레인 호스 정리·보온"], ["하지 않는 일", "에어컨 설치·이전, 냉매 충전, 에어컨 고장 수리"], ["안내해 드리는 일", "작업 중 냉매 누설 의심 흔적이 보이면 따로 알려 드립니다"]])}</section>
<section class="wrap"><h2>실제 시공사례</h2>{slider(CASES)}<p><a class="more" href="/cases/">시공사례 전체 보기 →</a></p></section>
<section class="wrap"><h2>상담은 이렇게</h2>{process_html()}</section>
{cta("배관 사진 두세 장이면 충분합니다. 상담 " + PHONE)}
"""
    about = {"@context": "https://schema.org", "@type": "AboutPage", "@id": SITE_URL + "/about/#webpage", "url": SITE_URL + "/about/",
             "name": f"{BRAND} 업체 소개", "inLanguage": "ko-KR", "about": {"@id": SITE_URL + "/#business"}, "dateModified": TODAY}
    write("/about/", page("/about/", f"업체 소개 — 에어컨 배관 보온 전문 {BRAND}",
          f"{BRAND}는 에어컨 실외기 배관 보온재 교체·테이핑·배관 정리만 하는 전문 업체입니다. {AREA_TEXT} 출장, 실외기 1대부터. 상담 {PHONE}",
          body, [business_ld(), about], [("홈", "/"), ("업체 소개", "/about/")]))
    DESCS["/about/"] = f"{BRAND} 업체 소개"

def build_cases():
    sites, cnt = {}, {"before": 0, "after": 0, "work": 0}
    for fn, k, t, d in CASES:
        sites.setdefault(t, {})[k] = d; cnt[k] += 1
    rows = [(t, v.get("before", "—"), " ".join(x for x in (v.get("work"), v.get("after")) if x) or "—") for t, v in sites.items()]
    grid = '<div class="gallery">' + "".join(
        f'<figure><span class="badge {k}">{BADGE[k]}</span>{img(fn, t + " " + BADGE[k] + " 사진 - 에어컨119", sizes="(max-width:860px) 50vw, 250px")}'
        f'<figcaption><b>{esc(t)}</b>{esc(d)}</figcaption></figure>' for fn, k, t, d in CASES) + "</div>"
    body = f"""
<section class="hero sm"><div class="wrap"><p class="eyebrow">에어컨119 시공사례</p><h1>에어컨 배관 보온재 교체 · 테이핑 시공사례</h1>
<p class="lead">아파트 실외기실·난간, 다용도실, 상가 외벽, 주택 옥상까지 실제 작업한 현장의 교체 전·후 사진입니다.</p></div></section>
<section class="wrap summary" id="summary"><h2>시공사례 요약</h2>
<p class="sum-lead">{BRAND} 시공사례는 실제 작업 현장 {len(sites)}곳에서 직접 찍은 사진 {len(CASES)}장(시공 전 {cnt["before"]}장 · 작업 중 {cnt["work"]}장 · 시공 후 {cnt["after"]}장)입니다. 현장 유형은 아파트 실외기실·난간·외벽, 다용도실, 상가 외벽, 주택 옥상이며, 대부분 햇빛(자외선)에 삭은 보온재와 풀린 마감 테이프를 걷어내고 새 보온재로 감싼 뒤 아래에서 위로 테이핑해 마감했습니다.</p>
{table_html(["현장", "시공 전 상태", "작업 내용"], rows, "에어컨119 현장별 배관 보온재 교체 기록")}</section>
<section class="wrap"><h2>한눈에 보기</h2>{slider(CASES, lazy=False)}</section>
<section class="wrap"><h2>현장별 사진</h2>{grid}</section>
{cta("우리 집 배관도 이렇게 바꾸고 싶다면 사진을 보내 주세요. 상담 " + PHONE)}
"""
    imgs = {"@context": "https://schema.org", "@type": "ImageGallery", "name": "에어컨119 시공사례",
            "image": [{"@type": "ImageObject", "contentUrl": SITE_URL + curl(fn), "thumbnailUrl": SITE_URL + "/assets/cases/" + NAME[fn] + "-480.webp", "width": DIMS[fn][0], "height": DIMS[fn][1], "name": f"{t} {BADGE[k]}", "caption": f"{t} {BADGE[k]} — {d}", "description": d, "encodingFormat": "image/jpeg", "creator": {"@type": "Organization", "name": BRAND, "@id": SITE_URL + "/#business"}, "creditText": BRAND, "copyrightNotice": f"© {BRAND}", "copyrightHolder": {"@id": SITE_URL + "/#business"}, "contentLocation": {"@type": "Place", "name": AREA_TEXT}, "representativeOfPage": i == 0} for i, (fn, k, t, d) in enumerate(CASES)]}
    write("/cases/", page("/cases/", "에어컨 배관 보온재 교체 시공사례 | 에어컨119",
          f"삭은 에어컨 배관 보온재 교체, 테이핑 재시공 실제 현장 사진. 아파트·다용도실·상가 외벽·주택 옥상 시공사례. 상담 {PHONE}",
          body, [business_ld(), imgs], [("홈", "/"), ("시공사례", "/cases/")]))

def ai_files():
    svc = "\n".join(f"- [{s['name']}]({SITE_URL}/service/{s['slug']}/): {s['desc']}" for s in SERVICES)
    sido = "\n".join(f"- [{v['full']}]({SITE_URL}/area/{k}/)" for k, v in SIDO_INFO.items())
    guides = "\n".join(f"- [{g['title']}]({SITE_URL}/guide/{g['slug']}/): {g['sum']}" for g in G.GUIDES)
    head = f"""# {BRAND}

> {BRAND}는 에어컨 실외기 배관 보온재 교체와 보온 테이핑을 전문으로 하는 출장 시공 업체입니다. 서울·경기·인천·충청북도·충청남도 시·군·구로 출장하며, 실외기 1대부터 작업합니다. 대표번호 {PHONE}.

- 시공 지역: {AREA_TEXT} (시·도 {len(SIDO_INFO)}개, 시·군·구 {len(REGIONS)}개 지역 페이지)
- 작업: 삭은 보온재 철거·교체, 마감 테이프 재시공(아래에서 위로 겹쳐 감기), 처진 배관 새들 고정, 벽 관통부 마감, 드레인 호스 정리
- 주요 현장: 아파트 실외기실·베란다 앵글, 빌라 외벽, 단독주택, 상가·식당, 사무실·학원·병원 옥상, 공장·창고
- 상담: 전화 또는 문자로 주소와 배관 사진 전송 → 1차 견적 → 현장 확인 후 확정
- 하지 않는 일: 냉매 충전·에어컨 수리(보온재·테이핑 전문)

## 서비스
{svc}

## 에어컨119 시공 원칙
- 기존 테이프·보온재를 모두 걷어낸 뒤 새로 시공(덧감기 하지 않음)
- 굵은 관·가는 관을 각각 맞는 규격의 보온재로 따로 감쌈
- 마감 테이프는 아래에서 위로 반 폭씩 겹쳐 감음(빗물 유입 방지)
- 실외기 연결부·벽 관통부까지 마감, 처진 배관은 새들로 고정
- 보온재가 양호하면 테이핑만 재시공하도록 안내

## 자료
- [에어컨 배관 보온재 관리 가이드]({SITE_URL}/guide/)
- [자주 묻는 질문]({SITE_URL}/faq/)
- [업체 소개]({SITE_URL}/about/)
- [시공사례 사진]({SITE_URL}/cases/)

## 가이드 글
{guides}

## 시공 지역 (시·도)
{sido}
"""
    write("/llms.txt", head + f"\n## 전체 지역 페이지 목록\n- [{SITE_URL}/llms-full.txt]({SITE_URL}/llms-full.txt)\n")
    full = "\n".join(f"- [{r['label']} 에어컨 배관 보온재 교체·테이핑]({SITE_URL}{r['url']})" for r in REGIONS)
    qa = "\n\n".join(f"### {q}\n{a}" for q, a in all_faqs())
    write("/llms-full.txt", head + "\n## 자주 묻는 질문\n\n" + qa + "\n\n## 시·군·구 지역 페이지\n" + full + "\n")
    bots = ["Googlebot", "Yeti", "Bingbot", "Daum", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "Google-Extended",
            "PerplexityBot", "ClaudeBot", "Claude-SearchBot", "Applebot-Extended", "CCBot"]
    write("/robots.txt", "".join(f"User-agent: {b}\nAllow: /\n\n" for b in bots) + f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n")
    write(f"/{INDEXNOW_KEY}.txt", INDEXNOW_KEY + "\n")

# ───────── 정적 파일 ─────────
CSS = """
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;font-family:"Pretendard","Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif;color:#17212e;background:#f5f8fc;line-height:1.7;word-break:keep-all;padding-bottom:64px}
a{color:inherit}.wrap{max-width:1080px;margin:0 auto;padding:0 18px}
.top{background:#0d2b52;color:#fff;position:sticky;top:0;z-index:10}
.top .wrap{display:flex;align-items:center;gap:18px;height:60px}
.logo{display:flex;align-items:center;gap:8px;font-weight:800;font-size:20px;text-decoration:none}.logo b{color:#ff7a45}
.mark{display:inline-grid;place-items:center;height:30px;padding:0 7px;border-radius:7px;background:#ff5a1f;color:#fff;font-weight:900;font-size:14px;letter-spacing:-.5px}
.gnb{display:flex;gap:16px;margin-left:auto;font-size:15px}.gnb a{text-decoration:none;opacity:.85}.gnb a:hover{opacity:1;color:#8fc4ff}
.tel{background:#ff5a1f;color:#fff;font-weight:800;padding:7px 14px;border-radius:999px;text-decoration:none;white-space:nowrap}
.crumbs{max-width:1080px;margin:0 auto;padding:12px 18px 0;font-size:13px;color:#6b7a8c}.crumbs a{color:#6b7a8c}
.hero{background:linear-gradient(160deg,#0d2b52,#16457c);color:#fff;padding:48px 0}
.hero.sm{padding:36px 0}.hero-in{display:grid;grid-template-columns:1.2fr 1fr;gap:32px;align-items:center}
.hero-art{width:100%;height:auto}.eyebrow{color:#8fc4ff;font-weight:700;margin:0 0 6px;font-size:14px}
h1{font-size:clamp(26px,4vw,40px);line-height:1.3;margin:0 0 14px}.lead{font-size:17px;opacity:.93;margin:0 0 20px}
h2{font-size:24px;margin:44px 0 16px;padding-left:12px;border-left:6px solid #ff5a1f}h2 a{text-decoration:none}
.btn{display:inline-block;padding:13px 20px;border-radius:10px;font-weight:800;text-decoration:none;border:2px solid #fff;color:#fff}
.btn.y{background:#ff5a1f;border-color:#ff5a1f;color:#fff}.cta-btns{display:flex;flex-wrap:wrap;gap:10px}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.card{background:#fff;border:1px solid #dde5ef;border-radius:14px;padding:18px;text-decoration:none;transition:.15s}
.card:hover{border-color:#ff5a1f;transform:translateY(-2px)}.card svg{width:52px;height:52px}
.card h3{margin:8px 0 6px;font-size:18px}.card p{margin:0;font-size:15px;color:#3d4a5a}
.sites{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(2,1fr);gap:12px}
.sites li{background:#fff;border:1px solid #dde5ef;border-radius:12px;padding:14px 16px}.sites b{display:block}
.steps{counter-reset:s;list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(5,1fr);gap:10px}
.steps li{counter-increment:s;background:#0d2b52;color:#fff;border-radius:12px;padding:16px}
.steps li:before{content:counter(s);display:inline-grid;place-items:center;width:28px;height:28px;border-radius:50%;background:#ff5a1f;color:#fff;font-weight:900;margin-bottom:6px}
.steps b{display:block}.steps span{font-size:14px;opacity:.85}
.chips{display:flex;flex-wrap:wrap;gap:8px}.chips a{background:#fff;border:1px solid #d4dde8;border-radius:999px;padding:6px 13px;text-decoration:none;font-size:15px}
.chips a:hover{border-color:#0d2b52}.more{font-weight:700;color:#16457c}
.faq details{background:#fff;border:1px solid #dde5ef;border-radius:12px;padding:14px 16px;margin-bottom:10px}
.faq summary{font-weight:700;cursor:pointer}.faq p{margin:10px 0 0;color:#2c3a4a}
.checks{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(2,1fr);gap:10px}
.checks li{background:#fff;border:1px solid #dde5ef;border-radius:10px;padding:12px 14px 12px 40px;position:relative}
.checks li:before{content:"";position:absolute;left:14px;top:18px;width:14px;height:8px;border-left:3px solid #1d9a5b;border-bottom:3px solid #1d9a5b;transform:rotate(-45deg)}
.svc-head{display:flex;gap:20px;align-items:center}.svc-head svg{width:96px;height:96px;flex:none;background:#fff;border-radius:16px;padding:10px}
.intro p{font-size:17px;margin:24px 0 0}
.cta{max-width:1044px;margin:48px auto;background:#0d2b52;color:#fff;border-radius:18px;padding:28px;text-align:center}
.cta p{font-size:18px;font-weight:700;margin:0 0 16px}.cta .cta-btns{justify-content:center}
.ba{display:grid;grid-template-columns:1fr 1fr;gap:14px}.ba figure{margin:0;background:#fff;border:1px solid #dde5ef;border-radius:14px;overflow:hidden}
.ba svg{display:block;width:100%;height:auto}.ba figcaption{padding:12px 14px;font-size:15px;color:#3d4a5a}.ba figcaption b{display:block;color:#17212e}
.slider{position:relative}
.sl-track{display:flex;gap:14px;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;-webkit-overflow-scrolling:touch;padding:4px 2px 10px}
.sl-track::-webkit-scrollbar{display:none}
.sl-card,.gallery figure{position:relative;margin:0;background:#fff;border:1px solid #dde5ef;border-radius:14px;overflow:hidden;box-shadow:0 2px 10px rgba(13,43,82,.06)}
.sl-card{flex:0 0 calc((100% - 42px)/4);scroll-snap-align:start}
.sl-card picture{display:block;background:#eef2f7}
.sl-card img{display:block;width:100%;height:auto;aspect-ratio:4/5;object-fit:contain}
.gallery img{display:block;width:100%;height:auto;background:#eef2f7}
.sl-card figcaption,.gallery figcaption{padding:12px 14px;font-size:14px;color:#3d4a5a}.sl-card figcaption b,.gallery figcaption b{display:block;color:#17212e;font-size:15px}
.badge{position:absolute;top:8px;left:8px;z-index:2;padding:3px 9px;border-radius:999px;font-size:12px;font-weight:800;color:#fff}
.badge.before{background:#5c6b7c}.badge.after{background:#ff5a1f}.badge.work{background:#16457c}
.sl-btn{position:absolute;top:36%;z-index:3;width:42px;height:42px;border-radius:50%;border:0;background:rgba(13,43,82,.82);color:#fff;font-size:26px;line-height:1;cursor:pointer}
.sl-prev{left:-8px}.sl-next{right:-8px}
.gallery{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;align-items:start}
.summary{background:#fff;border:2px solid #8fc4ff;border-radius:16px;padding:4px 22px 16px;margin-top:28px}
.summary h2{margin-top:20px}.sum-lead{font-size:17px;font-weight:600;margin:0 0 14px}
.kv,.cost{display:grid;grid-template-columns:repeat(2,1fr);gap:8px 18px;margin:0}.kv div,.cost div{border-bottom:1px dashed #d4dde8;padding:6px 0}
.kv dt,.cost dt{font-size:13px;color:#6b7a8c;font-weight:700}.kv dd,.cost dd{margin:0}.upd{font-size:13px;color:#7d8a99;margin:12px 0 0}
.facts,.signs,.howto{padding-left:22px;margin:0}.facts li,.signs li,.howto li{margin:6px 0}.signs li::marker{content:"☐ "}
.note{font-size:14px;color:#5c6b7c}
.tbl-wrap{overflow-x:auto;background:#fff;border:1px solid #dde5ef;border-radius:14px}
.tbl{width:100%;border-collapse:collapse;font-size:15px}.tbl caption{text-align:left;padding:12px 16px 0;font-size:13px;color:#6b7a8c}
.tbl th,.tbl td{padding:12px 14px;border-bottom:1px solid #e6ecf3;text-align:left;vertical-align:top}
.tbl thead th{background:#0d2b52;color:#fff;font-size:14px}.tbl thead th:nth-child(2){background:#ff5a1f}
.tbl tbody th{background:#f5f8fc;font-weight:700;white-space:nowrap}.tbl tr:last-child th,.tbl tr:last-child td{border-bottom:0}
.glist{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(2,1fr);gap:12px}
.glist a{display:block;height:100%;background:#fff;border:1px solid #dde5ef;border-radius:12px;padding:14px 16px;text-decoration:none}
.glist a:hover{border-color:#ff5a1f}.glist b{display:block;color:#0d2b52;margin-bottom:4px}.glist span{font-size:14px;color:#5c6b7c}
.toc{background:#fff;border:1px solid #dde5ef;border-radius:14px;padding:14px 20px;margin-top:24px}.toc ol{margin:6px 0 0;padding-left:20px}.toc a{color:#16457c}
.byline{font-size:13px;opacity:.8;margin:0}.howto li{margin:8px 0}
section[id]{scroll-margin-top:72px}
.foot{background:#0d2b52;color:#b9c6d6;padding:32px 0;font-size:14px;margin-top:40px}.foot a{color:#e1e9f3}.f-brand{color:#fff;font-weight:800;font-size:18px}
.f-links a{margin-right:10px}
.callbar{position:fixed;left:0;right:0;bottom:0;display:none;z-index:20}
.callbar a{flex:1;text-align:center;padding:16px 0;font-weight:800;text-decoration:none}
.c-tel{background:#ff5a1f;color:#fff}.c-sms{background:#0d2b52;color:#fff}
@media(min-width:861px){body{padding-bottom:0}}
@media(max-width:860px){.gnb{display:none}.tel{margin-left:auto}.hero-in{grid-template-columns:1fr}.cards{grid-template-columns:1fr}
.sl-card{flex-basis:56%}.sl-btn{display:none}.gallery{grid-template-columns:repeat(2,1fr);gap:10px}
.steps{grid-template-columns:1fr 1fr}.sites,.checks,.kv,.cost,.glist{grid-template-columns:1fr}.tbl{font-size:13.5px}.tbl th,.tbl td{padding:10px 8px}.tbl tbody th{white-space:normal}.callbar{display:flex}.cta{margin:40px 18px}}
@media(max-width:420px){.tel{display:none}.ba{grid-template-columns:1fr}}
"""

def statics():
    write("/assets/style.css", CSS.strip() + "\n")
    write("/assets/slider.js", SLIDER_JS)
    write("/favicon.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#ff5a1f"/><text x="32" y="42" font-family="Arial,sans-serif" font-size="26" font-weight="900" text-anchor="middle" fill="#fff">119</text></svg>')
    from PIL import Image, ImageDraw, ImageFont
    def font(sz): return ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc", sz, index=1)
    for size, name in ((32, "favicon.png"), (180, "apple-touch-icon.png")):
        im = Image.new("RGB", (size, size), "#ff5a1f"); d = ImageDraw.Draw(im)
        d.text((size / 2, size / 2), "119", font=font(int(size * .42)), fill="#ffffff", anchor="mm")
        im.save(os.path.join(OUT, name))
    im = Image.new("RGB", (1200, 630), "#0d2b52"); d = ImageDraw.Draw(im)
    d.rectangle([980, 0, 1200, 630], fill="#16457c")
    for y in range(20, 630, 46): d.polygon([(1040, y + 30), (1140, y), (1140, y + 14), (1040, y + 44)], fill="#e9eef5")
    d.rounded_rectangle([70, 70, 200, 150], 18, fill="#ff5a1f"); d.text((135, 110), "119", font=font(56), fill="#ffffff", anchor="mm")
    d.text((225, 110), BRAND, font=font(72), fill="#ffffff", anchor="lm")
    d.text((72, 230), "에어컨 배관 보온재 교체 · 테이핑", font=font(52), fill="#8fc4ff")
    d.text((72, 310), "서울 · 경기 · 인천 · 충북 · 충남 출장", font=font(40), fill="#ffffff")
    d.text((72, 380), f"실외기 1대부터  {PHONE}", font=font(40), fill="#ff7a45")
    os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
    im.save(os.path.join(OUT, "assets/og.png"))
    write("/404.html", page("/404.html", "페이지를 찾을 수 없습니다 | 에어컨119", "요청하신 페이지가 없습니다.",
          '<section class="hero sm"><div class="wrap"><h1>페이지를 찾을 수 없습니다</h1><p class="lead">주소가 바뀌었거나 없는 페이지입니다.</p><div class="cta-btns"><a class="btn y" href="/">홈으로</a><a class="btn" href="/area/">시공지역 보기</a></div></div></section>'))
    write("/vercel.json", json.dumps({"framework": None, "buildCommand": "", "outputDirectory": ".", "cleanUrls": True, "trailingSlash": True,
        "redirects": [{"source": f"/assets/cases/{fn.rsplit('.', 1)[0]}.{e}", "destination": f"/assets/cases/{NAME[fn]}.{e}", "permanent": True}
                      for fn, *_ in CASES for e in ("jpg", "webp")],
        "headers": [{"source": "/assets/(.*)", "headers": [{"key": "Cache-Control", "value": "public, max-age=2592000"}]},
                    {"source": "/(.*)", "headers": [{"key": "X-Content-Type-Options", "value": "nosniff"},
                                                    {"key": "Referrer-Policy", "value": "strict-origin-when-cross-origin"}]}]}, indent=2) + "\n")
    write("/.vercelignore", "_generator/\n")

def feeds(pages):
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
    def imgs(p):
        if p in ("/", "/cases/"): sel = CASES
        elif p.startswith("/service/") or p == "/about/": sel = CASES[:6]
        else: return ""
        return "".join(f"<image:image><image:loc>{SITE_URL}{curl(fn)}</image:loc><image:title>{esc(t)} {BADGE[k]}</image:title><image:caption>{esc(d)}</image:caption></image:image>" for fn, k, t, d in sel)
    sm += [f"<url><loc>{SITE_URL}{p}</loc><lastmod>{TODAY}</lastmod><priority>{pr}</priority>{imgs(p)}</url>" for p, _, pr in pages]
    sm.append("</urlset>")
    write("/sitemap.xml", "\n".join(sm) + "\n")
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%a, %d %b %Y %H:%M:%S +0900")
    items = "".join(f"<item><title>{esc(t)}</title><link>{SITE_URL}{p}</link><guid>{SITE_URL}{p}</guid><description>{esc(DESCS.get(p, t))}</description><pubDate>{now}</pubDate></item>\n" for p, t, _ in pages)
    write("/rss.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{BRAND}</title><link>{SITE_URL}/</link><description>에어컨 배관 보온재 교체·테이핑 전문</description><language>ko</language><lastBuildDate>{now}</lastBuildDate>\n{items}</channel></rss>\n')

def main():
    if os.path.isdir(OUT):
        for n in os.listdir(OUT):
            if n in (".git", "README.md", ".gitignore", "_generator"): continue
            p = os.path.join(OUT, n)
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    os.makedirs(OUT, exist_ok=True)
    statics(); build_home(); build_services(); build_sido(); build_guide(); build_guide_articles(); build_cases(); build_about(); nfaq = build_faq()
    here = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(os.path.join(OUT, "assets/cases"), exist_ok=True)
    from PIL import Image
    for fn, *_ in CASES:
        src = os.path.join(here, "cases", fn)
        base = os.path.join(OUT, "assets/cases", NAME[fn])
        shutil.copy(src, base + ".jpg")
        im = Image.open(src).convert("RGB")
        im.save(base + ".webp", "WEBP", quality=78, method=4)
        sm = im.copy(); sm.thumbnail((480, 480 * im.height // im.width)); sm.save(base + "-480.webp", "WEBP", quality=74, method=4)
    pages = [("/", "에어컨119 | 에어컨 배관 보온재 교체·테이핑 전문", "1.0")]
    pages += [(f"/service/{s['slug']}/", f"에어컨 {s['name']} 전문 | 에어컨119", "0.9") for s in SERVICES]
    pages.append(("/cases/", "에어컨 배관 보온재 교체 시공사례 | 에어컨119", "0.9"))
    pages.append(("/guide/", "에어컨 배관 보온재 교체 시기·테이핑 방법 정리 | 에어컨119", "0.8"))
    pages += [(f"/guide/{g['slug']}/", f"{g['title']} | 에어컨119", "0.8") for g in G.GUIDES]
    pages.append(("/faq/", "에어컨 배관 보온재 교체 자주 묻는 질문 | 에어컨119", "0.8"))
    pages.append(("/about/", "업체 소개 | 에어컨119", "0.6"))
    pages.append(("/area/", "에어컨 보온재 교체 시공 지역 | 에어컨119", "0.8"))
    pages += [(f"/area/{k}/", f"{v['short']} 에어컨 보온재 교체·배관 테이핑 시공 지역 | 에어컨119", "0.8") for k, v in SIDO_INFO.items()]
    for k, v in SIDO_INFO.items():
        for i, r in enumerate(v["regions"]):
            pages.append((r["url"], build_region(r, i, v["regions"]), "0.7"))
    feeds(pages); ai_files()
    print(f"pages: {len(pages)}  regions: {len(REGIONS)}")

if __name__ == "__main__":
    main()
