#!/usr/bin/env python3
"""쿠팡 파트너스 검색결과 단축링크 만들기 (Open API deeplink, HMAC 서명).
키는 ~/.config/hotdeal/coupang.env 에서 읽기만 함. 키 값은 출력·저장하지 않음.
subId 는 붙이지 않음 (붙이면 집계 안 됨).
결과: content/affiliate_links.json  {검색어: 단축링크}
사용: python3 tools/affiliate_links.py   (content/posts 의 affiliate: 검색어 목록을 모아서 없는 것만 만듦)
"""
import hashlib, hmac, json, re, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "content/affiliate_links.json"
PATH = "/v2/providers/affiliate_open_api/apis/openapi/v1/deeplink"


def keys():
    env = {}
    for line in (Path.home() / ".config/hotdeal/coupang.env").read_text().splitlines():
        k, _, v = line.partition("=")
        if k and v:
            env[k.strip()] = v.strip()
    return env["COUPANG_ACCESS_KEY"], env["COUPANG_SECRET_KEY"]


def deeplink(urls):
    ak, sk = keys()
    signed = time.strftime("%y%m%dT%H%M%SZ", time.gmtime())
    sig = hmac.new(sk.encode(), (signed + "POST" + PATH).encode(), hashlib.sha256).hexdigest()
    req = urllib.request.Request("https://api-gateway.coupang.com" + PATH, method="POST",
        data=json.dumps({"coupangUrls": urls}).encode(),
        headers={"Authorization": f"CEA algorithm=HmacSHA256, access-key={ak}, signed-date={signed}, signature={sig}",
                 "Content-Type": "application/json;charset=UTF-8"})
    out = json.loads(urllib.request.urlopen(req, timeout=20).read())
    if str(out.get("rCode")) != "0":
        raise SystemExit(f"API 오류: {out.get('rCode')} {out.get('rMessage')}")
    return {d["originalUrl"]: d["shortenUrl"] for d in out.get("data") or [] if d.get("shortenUrl")}


def search_url(q):
    return "https://www.coupang.com/np/search?q=" + urllib.parse.quote(q)


def main():
    links = json.loads(OUT.read_text()) if OUT.exists() else {}
    wanted = set()
    for p in (ROOT / "content/posts").glob("*.md"):
        m = re.search(r"^affiliate:\s*(.+)$", p.read_text(), re.M)
        if m:
            wanted |= {k.strip() for k in m.group(1).split(",") if k.strip()}
    need = sorted(wanted - links.keys())
    for i in range(0, len(need), 10):  # 한 번에 조금씩
        chunk = need[i:i + 10]
        got = deeplink([search_url(q) for q in chunk])
        for q in chunk:
            u = got.get(search_url(q))
            if u:
                links[q] = u
            else:
                print("링크 못 만듦:", q)
    OUT.write_text(json.dumps(dict(sorted(links.items())), ensure_ascii=False, indent=1) + "\n")
    print(f"검색어 {len(wanted)}개, 링크 {len([q for q in wanted if q in links])}개 준비")


if __name__ == "__main__":
    main()
