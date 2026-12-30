#!/usr/bin/env python3
"""정적 사이트 빌더 (표준 라이브러리만 사용).
content/posts/*.md + content/pages/*.md -> site/
사용: python3 build.py [--base https://예시.pages.dev]
"""
import html, json, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "site"
SITE_NAME = "카올인원 노트"
SITE_DESC = "차량용 안드로이드 올인원 기기(AI 박스·교체형 헤드유닛·무선 어댑터) 호환 확인법과 설정 가이드"
BASE = ""
if "--base" in sys.argv:
    BASE = sys.argv[sys.argv.index("--base") + 1].rstrip("/")
# 애드센스 코드: 받은 그대로 모든 페이지 <head>에 넣음(404 제외: 내용 없는 화면에는 구글 광고 금지). 본문 속 광고 단위는 아직 없음.
ADSENSE_HEAD = """<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5219579448041317"
     crossorigin="anonymous"></script>"""
DISCLOSURE = "이 게시물은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."
CATS = ["기초", "AI 박스 설정", "헤드유닛 설치", "문제 해결"]
CAT_SLUG = {"기초": "basics", "AI 박스 설정": "aibox", "헤드유닛 설치": "headunit", "문제 해결": "trouble"}


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)

    def link(m):
        url = m.group(2)
        ext = url.startswith("http")
        attr = ' target="_blank" rel="noopener nofollow"' if ext else ""
        return f'<a href="{html.escape(url)}"{attr}>{m.group(1)}</a>'
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, t)


def md(src):
    out, lines, i = [], src.strip("\n").split("\n"), 0
    toc = []
    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if not s:
            i += 1
            continue
        m = re.match(r"^(#{2,4})\s+(.*)", s)
        if m:
            lvl = len(m.group(1))
            hid = f"s{len(toc)+1}"
            if lvl == 2:
                toc.append((hid, m.group(2)))
            out.append(f'<h{lvl} id="{hid}">{inline(m.group(2))}</h{lvl}>')
            i += 1
            continue
        if s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, body = rows[0], [r for r in rows[1:] if not re.match(r"^:?-{2,}:?$", r[0])]
            h = "".join(f"<th>{inline(c)}</th>" for c in head)
            b = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body)
            out.append(f'<div class="tbl"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>')
            continue
        if s.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip()[1:].strip())
                i += 1
            kind = "warn" if buf and buf[0].startswith("**주의") else "note"
            out.append(f'<aside class="{kind}">' + "<br>".join(inline(x) for x in buf) + "</aside>")
            continue
        if re.match(r"^(-|\d+\.)\s", s):
            tag = "ol" if s[0].isdigit() else "ul"
            items = []
            while i < len(lines) and re.match(r"^(-|\d+\.)\s", lines[i].strip()):
                items.append(re.sub(r"^(-|\d+\.)\s+", "", lines[i].strip()))
                i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>")
            continue
        buf = []
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#{2,4}\s|\||>|-\s|\d+\.\s)", lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        out.append("<p>" + inline(" ".join(buf)) + "</p>")
    return "\n".join(out), toc


def parse(path):
    raw = path.read_text(encoding="utf-8")
    _, fm, body = raw.split("---", 2)
    meta = {}
    for ln in fm.strip().split("\n"):
        k, v = ln.split(":", 1)
        meta[k.strip()] = v.strip()
    meta["body"] = body
    meta["sources"] = [s.strip().split("|") for s in meta.get("sources", "").split(";") if s.strip()]
    return meta


def src_html(sources):
    out = ""
    for s in sources:
        if len(s) == 2:
            out += f'<li><a href="{html.escape(s[1].strip())}" target="_blank" rel="noopener nofollow">{html.escape(s[0].strip())}</a></li>'
        else:
            out += f'<li>{html.escape(s[0].strip())}</li>'
    return out


def ad_slot(name):
    """본문 속 광고 자리. 애드센스 승인 뒤 광고 단위를 만들면 여기에 넣는다. 지금은 주석만 남긴다."""
    return f"<!-- AD_SLOT:{name} (애드센스 승인 후 코드 넣을 자리) -->"


def affiliate_html(keys, links):
    items = "".join(
        f'<li><a href="{html.escape(links[k])}" target="_blank" rel="sponsored nofollow noopener">쿠팡에서 \'{html.escape(k)}\' 검색 결과 보기</a></li>'
        for k in keys if k in links)
    if not items:
        return ""
    return (f'<section class="aff"><h2>관련 제품 찾아보기</h2><ul>{items}</ul>'
            '<p class="small">검색 결과로 연결되는 링크입니다. 이 사이트는 검색 결과 속 제품을 직접 써 보거나 호환을 확인하지 않았습니다. '
            '내 차·내 기기와 맞는지는 상세페이지와 판매자에게 꼭 확인하세요.</p></section>')


def page(title, desc, body, rel="", canonical="", jsonld=None, ads=True):
    can = f'<link rel="canonical" href="{BASE}/{canonical}">' if BASE else ""
    ld = f'<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>' if jsonld else ""
    full_title = title if title == SITE_NAME else f"{title} | {SITE_NAME}"
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(full_title)}</title>
<meta name="description" content="{html.escape(desc)}">
<meta property="og:title" content="{html.escape(full_title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:type" content="article">
{can}
<link rel="stylesheet" href="{rel}static/style.css">
{ld}
{ADSENSE_HEAD if ads else ""}
</head>
<body>
<header class="top"><div class="wrap">
<a class="logo" href="{rel}index.html">{SITE_NAME}</a>
<nav><a href="{rel}compat.html">호환 판단표</a><a href="{rel}index.html#list">전체 글</a><a href="{rel}about.html">운영 원칙</a></nav>
</div></header>
<main class="wrap">
{body}
</main>
<footer class="wrap foot">
<p>{SITE_NAME}는 특정 제조사·판매처와 관계없는 개인 정리 사이트입니다. 제품명·상표는 설명을 위해서만 쓰며 각 권리자에게 있습니다.</p>
<p>호환 정보는 제품·차량 연식·펌웨어에 따라 달라집니다. 구매·설치 전 판매처와 공식 자료로 다시 확인하세요. <a href="{rel}about.html">운영 원칙</a> · <a href="{rel}privacy.html">개인정보 처리방침</a></p>
</footer>
</body>
</html>
"""


def build():
    if SITE.exists():
        shutil.rmtree(SITE)  # 빌드 산출물만 다시 만듦 (원본은 content/)
    (SITE / "posts").mkdir(parents=True)
    shutil.copytree(ROOT / "static", SITE / "static")
    posts = [parse(p) for p in sorted((ROOT / "content/posts").glob("*.md"))]
    for n, p in enumerate(posts, 1):
        p["no"] = n
    by_slug = {p["slug"]: p for p in posts}
    lf = ROOT / "content/affiliate_links.json"
    aff_links = json.loads(lf.read_text(encoding="utf-8")) if lf.exists() else {}

    for p in posts:
        body_html, toc = md(p["body"])
        toc_html = "".join(f'<li><a href="#{h}">{inline(t)}</a></li>' for h, t in toc)
        src = src_html(p["sources"])
        related = [by_slug[s.strip()] for s in p.get("related", "").split(",") if s.strip() in by_slug]
        rel_html = "".join(f'<li><a href="{r["slug"]}.html">{html.escape(r["title"])}</a></li>' for r in related)
        aff_keys = [k.strip() for k in p.get("affiliate", "").split(",") if k.strip()]
        aff = affiliate_html(aff_keys, aff_links)
        disc = f'<p class="disclosure">{DISCLOSURE}</p>' if aff else ""
        idx = posts.index(p)
        prev_ = posts[idx - 1] if idx > 0 else None
        next_ = posts[idx + 1] if idx + 1 < len(posts) else None
        pn = ""
        if prev_:
            pn += f'<a class="prev" href="{prev_["slug"]}.html">← {html.escape(prev_["title"])}</a>'
        if next_:
            pn += f'<a class="next" href="{next_["slug"]}.html">{html.escape(next_["title"])} →</a>'
        content = f"""<article class="post">
<p class="crumb"><a href="../index.html">홈</a> › <a href="../index.html#{CAT_SLUG[p['category']]}">{p['category']}</a></p>
{disc}
<h1>{html.escape(p['title'])}</h1>
<p class="meta">{p['no']:02d}번 글 · 최종 점검 {p['updated']} · 확인 수준: {html.escape(p.get('level','일반 원리'))}</p>
<p class="lead">{inline(p['summary'])}</p>
<nav class="toc"><strong>목차</strong><ol>{toc_html}</ol></nav>
{ad_slot("post-top")}
{body_html}
{aff}
{ad_slot("post-bottom")}
<section class="src"><h2>출처·더 볼 곳</h2><ul>{src}</ul>
<p class="small">이 글은 위 자료와 일반적인 기기 구조를 바탕으로 직접 정리했습니다. 특정 제품·차종의 호환 여부는 단정하지 않습니다.</p></section>
{f'<section class="rel"><h2>함께 보면 좋은 글</h2><ul>{rel_html}</ul></section>' if rel_html else ''}
<nav class="pn">{pn}</nav>
</article>"""
        ld = {"@context": "https://schema.org", "@type": "Article", "headline": p["title"],
              "description": p["summary"], "dateModified": p["updated"], "inLanguage": "ko"}
        (SITE / "posts" / f"{p['slug']}.html").write_text(
            page(p["title"], p["summary"], content, "../", f"posts/{p['slug']}.html", ld), encoding="utf-8")

    # 고정 페이지
    for f in sorted((ROOT / "content/pages").glob("*.md")):
        m = parse(f)
        body_html, _ = md(m["body"])
        src = src_html(m["sources"])
        content = f'<article class="post"><h1>{html.escape(m["title"])}</h1><p class="lead">{inline(m["summary"])}</p>{body_html}'
        if src:
            content += f'<section class="src"><h2>출처</h2><ul>{src}</ul></section>'
        content += "</article>"
        (SITE / f"{m['slug']}.html").write_text(page(m["title"], m["summary"], content, "", f"{m['slug']}.html"), encoding="utf-8")

    # 홈
    sections = ""
    for c in CATS:
        items = "".join(
            f'<li data-q="{html.escape((p["title"]+" "+p["summary"]).lower())}"><a href="posts/{p["slug"]}.html">'
            f'<span class="no">{p["no"]:02d}</span><span class="t">{html.escape(p["title"])}</span>'
            f'<span class="d">{html.escape(p["summary"])}</span></a></li>' for p in posts if p["category"] == c)
        sections += f'<section class="cat" id="{CAT_SLUG[c]}"><h2>{c}</h2><ul class="cards">{items}</ul></section>'
    home = f"""<section class="hero">
<h1>차량용 안드로이드 올인원 기기,<br>사기 전에 맞는지부터.</h1>
<p>AI 박스, 교체형 안드로이드 헤드유닛, 무선 카플레이·안드로이드 오토 어댑터. 내 차에 맞는지 판단하는 법과 설정·설치·문제 해결을 {len(posts)}개 글로 정리했습니다.</p>
<p class="cta"><a class="btn" href="compat.html">호환 판단표 보기</a><a class="btn ghost" href="posts/{posts[3]['slug']}.html">5분 확인법</a></p>
</section>
<div class="search" id="list"><input id="q" type="search" placeholder="글 검색 (예: 블루투스, 재부팅, 후방카메라)" aria-label="글 검색"></div>
{sections}
<script src="static/search.js"></script>"""
    (SITE / "index.html").write_text(page(SITE_NAME, SITE_DESC, home, "", ""), encoding="utf-8")

    # 404, robots, sitemap
    # 404는 어느 깊이의 주소에서도 뜨므로 절대 경로가 필요함 (BASE 없으면 루트 기준)
    root = (BASE + "/") if BASE else "/"
    (SITE / "404.html").write_text(page("페이지를 찾을 수 없습니다", SITE_DESC,
        f'<article class="post"><h1>페이지를 찾을 수 없습니다</h1><p>주소가 바뀌었거나 없는 글입니다. <a href="{root}index.html">홈으로</a></p></article>', root, ads=False), encoding="utf-8")
    (SITE / ".nojekyll").write_text("", encoding="utf-8")  # GitHub Pages가 Jekyll로 가공하지 않게
    urls = [""] + ["compat.html", "about.html", "privacy.html"] + [f"posts/{p['slug']}.html" for p in posts]
    if BASE:
        sm = "".join(f"<url><loc>{BASE}/{u}</loc></url>" for u in urls)
        (SITE / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>', encoding="utf-8")
        (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    else:
        (SITE / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8")
    print(f"built {len(posts)} posts -> {SITE}")


if __name__ == "__main__":
    build()
