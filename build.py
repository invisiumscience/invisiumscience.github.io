#!/usr/bin/env python3
"""Build the Invisium website into ./docs (served by GitHub Pages from the main branch's /docs folder).

Standard library only. Content lives in ./content:
  site.json                 site settings, subjects, upcoming films
  films/<slug>.json         one file per PUBLISHED documentary
  encyclopedia/<slug>.inc   articles (HTML fragments) (first line: <!--meta {json} -->)
  pages/<slug>.inc          editorial pages (same format)
  demos.json                interactive demos

  python build.py                                   build ./docs
  python build.py --release                         build, then refuse if any owner placeholder or private marker is left
  python build.py --base-url https://example.org    build for another public address (or set INVISIUM_BASE_URL)

The public address comes from --base-url, else INVISIUM_BASE_URL, else site.json "base_url". It is used only for
canonical links, Open Graph, JSON-LD, the sitemap and robots.txt; every internal link is relative, and 404.html
derives its absolute paths from the address's path (a project site at /name/ or an organization site at /).
"""
from __future__ import annotations

import html
import json
import os
import re
import shutil
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
STATIC = ROOT / "static"
OUT = ROOT / "docs"
OWNER_MARK = "OWNER-TO-SUPPLY"
# Strings that must never reach the public site (private production identifiers and paths). Extra, internal names live in the
# untracked file .private-patterns (one regex per line), so the public repo never lists them.
PRIVATE_PATTERNS = [r"\bvr_[0-9a-f]{12}\b", r"\bsr_[0-9a-f]{12}\b", r"[A-Za-z]:\\{1,2}Users", r"[A-Za-z]:/Users", r"data-dev", r"workspace[\\/]"]
_pp = Path(__file__).resolve().parent / ".private-patterns"
if _pp.exists():
    PRIVATE_PATTERNS += [ln.strip() for ln in _pp.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")]

esc = html.escape


def load_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def load_doc(p: Path) -> tuple[dict, str]:
    raw = p.read_text(encoding="utf-8")
    m = re.match(r"\s*<!--meta\s*(\{.*?\})\s*-->\s*", raw, re.S)
    if not m:
        raise SystemExit(f"{p.name}: missing <!--meta {{...}} --> header")
    meta = json.loads(m.group(1))
    meta.setdefault("slug", p.stem)
    return meta, raw[m.end():]


SITE = load_json(CONTENT / "site.json")
def _base_url() -> str:
    if "--base-url" in sys.argv:
        i = sys.argv.index("--base-url")
        if i + 1 >= len(sys.argv):
            raise SystemExit("--base-url needs an address, e.g. --base-url https://invisiumscience.github.io")
        url = sys.argv[i + 1]
    else:
        url = os.environ.get("INVISIUM_BASE_URL") or SITE["base_url"]
    if not re.match(r"^https://[A-Za-z0-9.-]+(/[A-Za-z0-9._~/-]*)?$", url):
        raise SystemExit(f"base URL must be an https:// address without a query: {url!r}")
    return url.rstrip("/")


BASE = _base_url()
SUBJECTS = {s["id"]: s for s in SITE["subjects"]}
def _secs(t) -> int:
    if isinstance(t, (int, float)):
        return int(t)
    n = [int(x) for x in str(t).split(":")]
    return n[0] * 3600 + n[1] * 60 + n[2] if len(n) == 3 else n[0] * 60 + n[1]


def film_from_video(e: dict) -> dict:
    """A film page from what YouTube shows: title, description, chapters and thumbnail."""
    paras = e.get("description") or []
    thumb = f"films/{e['slug']}/thumbnail"
    return {"slug": e["slug"], "title": e["title"], "from_video": True, "premise": paras[0] if paras else "", "summary": paras[1] if len(paras) > 1 else "",
            "description": paras[1:], "chapters": [], "duration_s": e.get("duration_s"), "sources": [], "credits": [],
            "thumbnail": thumb, "thumbnail_alt": f"Thumbnail of the film “{e['title']}”", "og_image": f"{thumb}-og.jpg"}


def load_films() -> list[dict]:
    """content/films/*.json, overlaid with the shared brand-sites contract data/episodes.json (status, YouTube id, date, chapters),
    which `brand_sites.py apply` updates when a published film's draft is approved. Only published films with a written page show."""
    films = {f["slug"]: f for f in (load_json(p) for p in sorted((CONTENT / "films").glob("*.json"), key=lambda p: p.name))}
    ep_file = ROOT / "data" / "episodes.json"
    for e in (load_json(ep_file).get("episodes", []) if ep_file.exists() else []):
        f = films.get(e.get("slug"))
        if not f:
            if not (e.get("auto") and e.get("status") == "published" and e.get("youtube_id")):
                continue
            f = films[e["slug"]] = film_from_video(e)  # found by tools/new_videos.py: no written page needed
        if e.get("title"):
            f["title"] = e["title"]
        if e.get("youtube_id"):
            f["youtube_id"] = e["youtube_id"]
        if e.get("published_at"):
            f["published"] = e["published_at"]
        if e.get("chapters"):
            f["chapters"] = [{"t": _secs(c["t"]), "title": c["title"]} for c in e["chapters"] if c.get("t") is not None]
        if e.get("status") == "published":
            f["status"] = "published"
        elif e.get("status") and f.get("status") != "scheduled" and not f.get("flagship"):
            films.pop(f["slug"])
    return sorted(films.values(), key=lambda f: (f.get("published") or "9999", bool(f.get("flagship"))), reverse=True)


def is_listed(f: dict) -> bool:
    """Listed (home, films index, sitemap) once public on YouTube and given a card image; the flagship film is listed at once."""
    return bool(f.get("youtube_id") or f.get("flagship")) and f.get("status") != "scheduled" and bool(f.get("card_image") or f.get("from_video"))


def featured(films: list[dict]) -> list[dict]:
    """The films the site promotes: the three most-viewed, best first, from data/ranking.json (tools/new_videos.py keeps it).
    Without a ranking, the newest three. Every other film keeps its page; it is just not listed or linked."""
    rank_file = ROOT / "data" / "ranking.json"
    if not rank_file.exists():
        return films[:3]
    by_id = {f.get("youtube_id"): f for f in films if f.get("youtube_id")}
    return [by_id[i] for i in load_json(rank_file).get("top", []) if i in by_id][:3] or films[:1]


ALL_FILMS = load_films()
FILMS = featured([f for f in ALL_FILMS if is_listed(f)])  # promoted: home, films index, "more films"
STANDALONE = [f for f in ALL_FILMS if f not in FILMS]     # pages that stay live without being promoted (a premiere, a film outside the three)
FILM_BY = {f["slug"]: f for f in FILMS}
LATEST = FILMS[0]                                         # the film that leads the site: the most-viewed one
NEWEST = LATEST is max(FILMS + [f for f in STANDALONE if is_listed(f)], key=lambda f: f.get("published") or "")
ARTICLES = sorted((load_doc(p) for p in (CONTENT / "encyclopedia").glob("*.inc")), key=lambda a: (a[0].get("order", 99), a[0]["title"]))
ART_BY = {m["slug"]: (m, b) for m, b in ARTICLES}
PAGES = {p.stem: load_doc(p) for p in sorted((CONTENT / "pages").glob("*.inc"), key=lambda p: p.name)}
DEMOS = load_json(CONTENT / "demos.json")
DEMO_BY = {d["slug"]: d for d in DEMOS}
SITEMAP: list[tuple[str, str]] = []
import hashlib
VER = hashlib.sha1(b"".join(p.read_bytes().replace(b"\r\n", b"\n") for p in sorted(STATIC.rglob("*"), key=lambda p: p.relative_to(STATIC).as_posix()) if p.is_file() and p.suffix in (".css", ".js"))).hexdigest()[:10]


def art_path(m: dict) -> str:
    return f"encyclopedia/{m['subject']}/{m['slug']}/"


def rel(path: str) -> str:
    """Relative prefix from a page at `path` (e.g. 'encyclopedia/physics/x/') back to the site root."""
    depth = path.count("/") if path else 0
    return "../" * depth or "./"


def fill(text: str, R: str) -> str:
    return text.replace("{{root}}", R)


def img_tag(R: str, base: str, alt: str, sizes: str = "100vw", eager: bool = False, cls: str = "") -> str:
    """base = path under static/img without the -<width>.webp suffix."""
    b = f"{R}static/img/{base}"
    loading = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    c = f' class="{cls}"' if cls else ""
    return (f'<img{c} src="{b}-1600.webp" srcset="{b}-800.webp 800w, {b}-1600.webp 1600w" sizes="{sizes}" '
            f'width="1600" height="900" alt="{esc(alt)}" {loading}>')


def wide_img(R: str, base: str, alt: str, eager: bool = False) -> str:
    """Full-bleed still with a 1920 px version."""
    b = f"{R}static/img/{base}"
    loading = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    return (f'<img src="{b}-1600.webp" srcset="{b}-800.webp 800w, {b}-1600.webp 1600w, {b}-1920.webp 1920w" sizes="(max-aspect-ratio:16/9) 178vh, 100vw" '
            f'width="1920" height="1080" alt="{esc(alt)}" {loading}>')


ARROW = '<span class="arr" aria-hidden="true">&rarr;</span>'


def header(R: str, current: str) -> str:
    items = [("documentaries/", "Films"), ("#questions", "Questions"), ("about/", "About")]
    links = "".join(
        f'<a href="{R}{h}"{" aria-current=\"page\"" if current.startswith(h) else ""}>{t}</a>' for h, t in items)
    links += f'<a class="nav-yt" href="{SITE["youtube_url"]}" rel="noopener">YouTube</a>'
    return f"""<a class="skip" href="#main">Skip to content</a>
<header class="site-header"><div class="wrap">
  <a class="brand" href="{R}" aria-label="Invisium home"><img class="brand-mark" src="{R}static/img/brand/disc-96.png" width="34" height="34" alt=""><span class="brand-word">INVISIUM</span></a>
  <button class="nav-toggle" aria-expanded="false" aria-controls="site-nav">Menu</button>
  <nav class="nav" id="site-nav" aria-label="Main">{links}</nav>
</div></header>"""


def footer(R: str) -> str:
    yt = SITE["youtube_url"]
    pages = "".join(f'<li><a href="{R}{s}/">{esc(PAGES[s][0]["title"])}</a></li>' for s in SITE["editorial_order"])
    return f"""<footer class="site-footer"><div class="wrap">
  <div class="foot-grid">
    <div>
      <a class="brand" href="{R}" aria-label="Invisium home"><img class="brand-mark" src="{R}static/img/brand/disc-96.png" width="34" height="34" alt=""><span class="brand-word">INVISIUM</span></a>
      <p class="foot-sig">{esc(SITE["signature"])}</p>
      <p style="font-size:.92rem;max-width:26em">{esc(SITE["footer_blurb"])}</p>
    </div>
    <div><h4>Watch</h4><ul>
      <li><a href="{R}documentaries/">Films</a></li>
      <li><a href="{yt}" rel="noopener">YouTube channel</a></li></ul></div>
    <div><h4>Library</h4><ul>
      <li><a href="{R}encyclopedia/">Encyclopedia</a></li>
      <li><a href="{R}interactive/">Interactive science</a></li></ul></div>
    <div><h4>Invisium</h4><ul>
{pages}</ul></div>
  </div>
  <div class="foot-base"><span>&copy; {LATEST.get("published", str(date.today().year))[:4]} Invisium</span></div>
</div></footer>"""


def layout(path: str, title: str, desc: str, body: str, *, og_image: str | None = None, jsonld: list | None = None,
           scripts: str = "", og_type: str = "website", priority: str = "0.6", listed: bool = True) -> None:
    R = rel(path)
    url = f"{BASE}/{path}"
    full_title = title if title.startswith("Invisium") else f"{title} · Invisium"
    og = og_image or f"{BASE}/static/img/films/{SITE['flagship']}/swarm-og.jpg"
    ld = "".join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>' for j in (jsonld or []))
    doc = f"""<!DOCTYPE html>
<html lang="en-US" class="no-js">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta name="theme-color" content="#07080B">
<meta name="color-scheme" content="dark">
<meta property="og:site_name" content="Invisium">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{R}static/img/brand/favicon-192.png" type="image/png" sizes="192x192">
<link rel="icon" href="{R}static/img/brand/favicon-64.png" type="image/png" sizes="64x64">
<link rel="apple-touch-icon" href="{R}static/img/brand/apple-touch-icon.png">
<link rel="preload" href="{R}static/fonts/inter-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{R}static/fonts/sora-latin-wght.woff" as="font" type="font/woff" crossorigin>
<link rel="stylesheet" href="{R}static/css/site.css?v={VER}">
{ld}
</head>
<body>
{header(R, path)}
<main id="main">
{fill(body, R)}
</main>
{footer(R)}
<script src="{R}static/js/site.js?v={VER}" defer></script>
{fill(scripts, R)}
</body>
</html>
"""
    dest = OUT / path / "index.html" if path and not path.endswith(".html") else OUT / (path or "index.html")
    if path == "":
        dest = OUT / "index.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(doc, encoding="utf-8", newline="\n")
    if listed and not path.endswith(".html"):
        SITEMAP.append((url, priority))


def org_ld() -> dict:
    return {"@context": "https://schema.org", "@type": "Organization", "name": "Invisium", "url": BASE + "/",
            "logo": f"{BASE}/static/img/brand/apple-touch-icon.png", "slogan": SITE["signature"],
            "sameAs": [SITE["youtube_url"]]}


def crumbs_ld(items: list[tuple[str, str]]) -> dict:
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": f"{BASE}/{p}"} for i, (n, p) in enumerate(items)]}


def crumbs_html(R: str, items: list[tuple[str, str]]) -> str:
    parts = [f'<a href="{R}{p}">{esc(n)}</a>' for n, p in items[:-1]] + [esc(items[-1][0])]
    return '<nav class="crumbs" aria-label="Breadcrumb">' + "<span>/</span>".join(parts) + "</nav>"


def fmt_dur(s: int) -> str:
    return f"{s // 60}:{s % 60:02d}"


def iso_dur(s: int) -> str:
    return f"PT{s // 60}M{s % 60}S"


def human_date(d: str) -> str:
    y, m, dd = d.split("-")
    month = ['January','February','March','April','May','June','July','August','September','October','November','December'][int(m) - 1]
    return f"{month} {int(dd)}, {y}"


def subject_articles(sid: str):
    return [(m, b) for m, b in ARTICLES if m["subject"] == sid]


def article_card(m: dict, R: str) -> str:
    s = SUBJECTS[m["subject"]]
    media = f'<div class="media">{img_tag(R, m["image"], m.get("image_alt", ""), "(max-width:620px) 100vw, 33vw")}</div>' if m.get("image") else ""
    return f"""<a class="card reveal" href="{R}{art_path(m)}">{media}<div class="body">
<span class="tag dim">{esc(s["name"])}</span><h3>{esc(m["title"])}</h3><p>{esc(m["summary"])}</p></div></a>"""


def film_card(f: dict, R: str) -> str:
    media = img_tag(R, f['card_image'], f['card_image_alt'], '(max-width:620px) 100vw, 50vw') if f.get("card_image") else poster(f, R)
    when = fmt_dur(f['duration_s']) if f.get("duration_s") else human_date(f["published"])
    return f"""<a class="film reveal" href="{R}documentaries/{f['slug']}/"><div class="media">{media}</div>
<h3>{esc(f['title'])}</h3><p>{esc(f['summary'] if f.get('flagship') else f['premise'])}</p><span class="when">{when}</span></a>"""


def external_card(x: dict, R: str) -> str:
    return f"""<a class="film reveal" href="https://www.youtube.com/watch?v={x['youtube_id']}" rel="noopener"><div class="media">{img_tag(R, x['image'], x['alt'], '(max-width:620px) 100vw, 50vw')}</div>
<h3>{esc(x['title'])}</h3><p>{esc(x['line'])}</p><span class="when">{fmt_dur(x['duration_s'])} · Watch on YouTube</span></a>"""


def earlier_cards(R: str, skip: str = "", most: int | None = None) -> str:
    """The other featured films (not the leading one, nor `skip`), in ranking order."""
    return "".join(film_card(f, R) for f in [f for f in FILMS if f is not LATEST and f["slug"] != skip][:most])


def earlier_heading() -> str:
    """"Earlier films" while the others are all older than the leading film; otherwise "More films"."""
    older = all((f.get("published") or "") <= (LATEST.get("published") or "") for f in FILMS)
    return SITE["earlier_heading"] if older else "More films"


def new_label(new: str, other: str) -> str:
    return new if NEWEST else other


def earlier_intro() -> str:
    """The written line describes the films made before the flagship, so it goes once the flagship is itself an earlier film."""
    return f"<p>{esc(SITE['earlier_intro'])}</p>" if LATEST.get("flagship") else ""


def poster(f: dict, R: str, eager: bool = False) -> str:
    b = f"{R}static/img/{f['thumbnail']}"
    return (f'<img src="{b}-1280.webp" srcset="{b}-640.webp 640w, {b}-1280.webp 1280w" sizes="(max-width:1240px) 100vw, 1180px" width="1280" height="720" '
            f'alt="{esc(f["thumbnail_alt"])}" {"fetchpriority=\"high\"" if eager else "loading=\"lazy\""}>')


def demo_card(d: dict, R: str) -> str:
    return f"""<a class="card reveal" href="{R}interactive/{d['slug']}/"><div class="media">{img_tag(R, d['image'], d['image_alt'], '(max-width:620px) 100vw, 50vw')}</div>
<div class="body"><span class="tag signal">Interactive</span><h3>{esc(d['title'])}</h3><p>{esc(d['summary'])}</p></div></a>"""


# ------------------------------------------------------------------ pages
def build_home() -> None:
    R = rel("")
    f = LATEST
    h, c = SITE["hero"], SITE["closing"]
    page = f"{R}documentaries/{f['slug']}/"
    cta = new_label("Watch the new film", "Watch the film") if f.get("youtube_id") else "Discover the new film"
    ages = "".join(f"""<article class="age{' age-right' if a.get('side') == 'right' else ''}">{wide_img(R, a['image'], a['alt'])}
<div class="wrap"><div class="age-text"><h3 class="card-title">{esc(a['year'])}</h3><hr class="title-rule"><p class="card-sub">{esc(a['level'])}</p><p>{esc(a['text'])}</p></div></div></article>""" for a in SITE["ages"])
    big = FILM_BY.get(SITE["flagship"])                    # the film these scenes come from, named while it is featured but not leading
    ages_from = "" if big is None or f is big else f'<p><a class="link-more" href="{R}documentaries/{big["slug"]}/">From “{esc(big["title"])}” &rarr;</a></p>'
    questions = "".join(f"""<figure class="question reveal">{img_tag(R, q['image'], q['alt'], '(max-width:760px) 100vw, 50vw')}
<figcaption><span>{esc(q['k'])}</span><p>{esc(q['q'])}</p></figcaption></figure>""" for q in SITE["frontiers"])
    body = f"""
<section class="hero" aria-labelledby="hero-title">
  <div class="hero-media">{wide_img(R, h['image'], h['alt'], eager=True)}</div>
  <div class="wrap">
    <h1 id="hero-title">{esc(h['title'])}</h1>
    <p class="lede">{esc(h['lede'])}</p>
    <div class="cta-row"><a class="btn btn-gold" href="{page}">{cta} {ARROW}</a></div>
  </div>
</section>

<section class="block" aria-labelledby="new-film">
  <div class="wrap feature">
    <a class="feature-media" href="{page}" aria-label="{esc(f['title'])}">{poster(f, R)}</a>
    <div>
      <p class="card-sub">{new_label("The new film", "Featured film")}</p>
      <h2 id="new-film">{esc(f['title'])}</h2>
      {f"<p>{esc(f['premise'])}</p>" if f['premise'] else ""}
      <div class="cta-row"><a class="btn btn-line" href="{page}">Enter the film {ARROW}</a></div>
    </div>
  </div>
</section>

<section class="ages" aria-labelledby="ages">
  <div class="wrap ages-head"><h2 id="ages">{esc(SITE['ages_heading'])}</h2><p class="lede">{esc(SITE['ages_intro'])}</p>{ages_from}</div>
  {ages}
</section>

<section class="block questions-sec" id="questions" aria-labelledby="questions-title">
  <div class="wrap">
    <div class="intro"><h2 id="questions-title">{esc(SITE['frontiers_heading'])}</h2><p class="lede">{esc(SITE['frontiers_intro'])}</p></div>
    <div class="questions">{questions}</div>
  </div>
</section>

<section class="block" aria-labelledby="earlier">
  <div class="wrap">
    <div class="sec-head"><div><h2 id="earlier">{esc(earlier_heading())}</h2>{earlier_intro()}</div><a class="link-more" href="{R}documentaries/">All films &rarr;</a></div>
    <div class="grid {"g4" if len(FILMS) > 3 else "g2 films-2"}">{earlier_cards(R, most=4)}</div>
  </div>
</section>

<section class="closing">{wide_img(R, c['image'], c['alt'])}
  <div class="wrap"><p class="statement">{esc(c['text'])}</p>
  <div class="cta-row"><a class="btn btn-line" href="{SITE['youtube_url']}" rel="noopener">Invisium on YouTube {ARROW}</a></div></div>
</section>"""
    web = {"@context": "https://schema.org", "@type": "WebSite", "name": "Invisium", "url": BASE + "/", "description": SITE["description"]}
    layout("", "Invisium · Journeys to the edge of what is possible", SITE["description"], body, jsonld=[org_ld(), web], priority="1.0")


def build_film(f: dict) -> None:
    path = f"documentaries/{f['slug']}/"
    R = rel(path)
    yt = f.get("youtube_id")
    watch = f"https://www.youtube.com/watch?v={yt}" if yt else SITE["youtube_url"]
    if yt:
        chapters = "".join(f'<li><a href="{watch}&amp;t={c["t"]}s" rel="noopener"><time>{fmt_dur(c["t"])}</time><span>{esc(c["title"])}</span></a></li>' for c in f["chapters"])
        chapter_note = "Chapter links open the film on YouTube at that point."
    else:
        chapters = "".join(f'<li><span class="ch"><time>{fmt_dur(c["t"])}</time><span>{esc(c["title"])}</span></span></li>' for c in f["chapters"])
        chapter_note = ""
    paras = "".join(f"<p>{esc(p)}</p>" for p in f["description"])
    items = [("Home", ""), ("Films", "documentaries/"), (f["title"], path)]

    if yt and f.get("thumbnail"):
        player = f"""<div class="player">
    <button type="button" data-yt="{yt}" data-title="{esc(f['title'])}" aria-label="Play “{esc(f['title'])}” (loads the YouTube player)">
      <img src="{R}static/img/{f['thumbnail']}-1280.webp" srcset="{R}static/img/{f['thumbnail']}-640.webp 640w, {R}static/img/{f['thumbnail']}-1280.webp 1280w" sizes="(max-width:1240px) 100vw, 1180px" width="1280" height="720" alt="{esc(f['thumbnail_alt'])}" fetchpriority="high">
      <span class="play" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M6 4l14 8-14 8z" fill="#F6DC9C"/></svg></span>
    </button>
</div>
  <p class="consent slot-note">Pressing play loads the video from YouTube (privacy-enhanced mode). <a href="{watch}" rel="noopener">Watch on YouTube</a> instead.</p>"""
    elif yt:
        player = f"""<div class="player premiere"><button type="button" data-yt="{yt}" data-title="{esc(f['title'])}" aria-label="Play “{esc(f['title'])}” (loads the YouTube player)">
      <span class="premiere-title">{esc(f['title'])}</span><span class="play" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M6 4l14 8-14 8z" fill="#F6DC9C"/></svg></span></button>
</div>
  <p class="consent slot-note">Pressing play loads the video from YouTube (privacy-enhanced mode). <a href="{watch}" rel="noopener">Watch on YouTube</a> instead.</p>"""
    elif f.get("flagship"):   # no YouTube id yet: the owner's thumbnail links to the channel; set youtube_id in data/episodes.json to embed the film
        player = f"""<a class="player" data-video-slot="{esc(f['slug'])}" href="{SITE['youtube_url']}" rel="noopener" aria-label="Invisium on YouTube">{poster(f, R, eager=True)}</a>
  <p class="slot-note">Our films are released on <a href="{SITE['youtube_url']}" rel="noopener">the Invisium YouTube channel</a>.</p>"""
    else:
        player = f"""<div class="player premiere" id="video" data-video-slot="{esc(f['slug'])}">
    <div class="premiere-card"><span class="kicker">Premiere</span><p class="premiere-title">{esc(f['title'])}</p>
    <p>{esc(f.get('premiere', 'The film will appear here once it is public on YouTube.'))}</p>
    <p><a href="{SITE['youtube_url']}" rel="noopener">Invisium on YouTube</a></p></div></div>"""

    meta = ([f"<span>{human_date(f['published'])}</span>"] if f.get("published") and yt else []) + ([f"<span>{fmt_dur(f['duration_s'])}</span>"] if f.get("duration_s") else []) + ([f"<span>{len(f['chapters'])} chapters</span>"] if f["chapters"] else [])

    sections = []
    if f.get("gallery"):
        g_items = "".join(f"""<figure class="still reveal">{img_tag(R, g['image'], g['alt'], '(max-width:760px) 100vw, 60vw')}<figcaption>{esc(g['caption'])}</figcaption></figure>""" for g in f["gallery"])
        sections.append(f"""<section class="block"><div class="wrap"><div class="intro"><h2>{esc(f['gallery_heading'])}</h2></div><div class="scenes">{g_items}</div></div></section>""")
    if f.get("ideas"):
        ideas = "".join(f'<div class="idea"><dt>{esc(d["name"])}</dt><dd>{esc(d["text"])}</dd></div>' for d in f["ideas"])
        sections.append(f"""<section class="block"><div class="wrap"><div class="intro"><h2>{esc(f['ideas_heading'])}</h2><p class="lede">{esc(f['ideas_intro'])}</p></div><dl class="ideas">{ideas}</dl></div></section>""")
    if f.get("discoveries"):
        disc = "".join(f"""<div class="discovery reveal"><div class="fig">{esc(d['figure'])}<small>{esc(d['unit'])}</small></div>
<div><h3>{esc(d['title'])}</h3><p>{esc(d['text'])}</p></div></div>""" for d in f["discoveries"])
        sections.append(f"""<section class="block"><div class="wrap">
  <div class="sec-head"><div><span class="kicker idx">Key discoveries</span><h2>{esc(f.get('discoveries_heading', 'What the film shows that you cannot see.'))}</h2><p>Every figure here is sourced below. Where a value varies between people or devices, we give the typical value and say so.</p></div></div>
  <div class="discoveries">{disc}</div>
</div></section>""")
    if f.get("illustrations"):
        gallery = "".join(f"""<figure class="still reveal">{img_tag(R, g['image'], g['alt'], '(max-width:560px) 100vw, (max-width:900px) 50vw, 33vw')}
<figcaption><span class="mono">{esc(g['label'])}</span>{esc(g['caption'])}</figcaption></figure>""" for g in f["illustrations"])
        simp = "".join(f"<li>{esc(x)}</li>" for x in f.get("simplifications", []))
        sections.append(f"""<section class="block"><div class="wrap">
  <div class="sec-head"><div><span class="kicker idx">Engineering illustrations</span><h2>How we drew what cannot be filmed.</h2>
  <p>These are frames from the film: procedural 3D visualizations built for it. They show generic mechanisms, simplified and slowed down, not any specific manufacturer's hardware.</p></div></div>
  <div class="gallery">{gallery}</div>
  {f'<div class="note" style="margin-top:40px"><p><strong>What is simplified.</strong></p><ul style="margin:0;padding-left:1.1em">{simp}</ul></div>' if simp else ''}
</div></section>""")
    if f.get("about_pictures"):
        sections.append(f"""<section class="block" id="about-the-pictures"><div class="wrap">
  <div class="sec-head"><div><span class="kicker idx">About the pictures</span><h2>What is real, and what we made.</h2></div></div>
  <div class="note signal prose">{''.join(f'<p>{esc(x)}</p>' for x in f['about_pictures'])}</div>
</div></section>""")

    def src_item(s):
        title = f'<a href="{esc(s["url"])}" rel="noopener">{esc(s["title"])}</a>' if s.get("url") else esc(s["title"])
        return f'<li>{title} <span class="pub">· {esc(s["publisher"])}</span></li>'
    groups = "".join(f"""<div class="src-group"><h3>{esc(g['group'])}</h3><ul class="src-list">{''.join(src_item(s) for s in g['items'])}</ul></div>""" for g in f["sources"])
    credits = "".join(f"<li>{esc(c)}</li>" for c in f["credits"])

    credit_block = ""
    if f.get("credit_groups"):
        def cred(c):
            t = f'<a href="{esc(c["url"])}" rel="noopener">{esc(c["title"])}</a>' if c.get("url") else esc(c["title"])
            return f'<li>{t}{" · " + esc(c["creator"]) if c.get("creator") else ""}{" <span class=\"pub\">· " + esc(c["note"]) + "</span>" if c.get("note") else ""}</li>'
        cg = "".join(f"""<div class="src-group"><h3>{esc(g['group'])}{f' · <a href="{esc(g["license_url"])}" rel="noopener license">{esc(g["license"])}</a>' if g.get('license_url') else (' · ' + esc(g['license']) if g.get('license') else '')}</h3>
<ul class="src-list">{''.join(cred(c) for c in g['items'])}</ul></div>""" for g in f["credit_groups"])
        notes = "".join(f"<p>{esc(n)}</p>" for n in f.get("credit_notes", []))
        credit_block = f"""<section class="block" id="credits"><div class="wrap">
  <div class="sec-head"><div><span class="kicker idx">Photo and footage credits</span><h2>Every picture we did not make ourselves.</h2>
  {notes}</div></div>
  <div class="credit-grid">{cg}</div>
</div></section>"""

    if f["sources"]:
        sources_block = f"""<section class="block" id="sources"><div class="wrap two-col">
  <div><span class="kicker">Sources</span><h2 style="margin-top:14px">{esc(f.get('sources_heading', 'Where every number comes from.'))}</h2>
  <p>{esc(f.get('sources_intro', 'The research file behind the script names a source for each figure. These are the published references it relied on.'))} <a href="{R}method/">How we research and check</a>.</p>
  {groups}</div>
  <div><span class="kicker">Credits &amp; disclosure</span><ul class="src-list" style="margin-top:18px">{credits}</ul>
  <div class="note signal" style="margin-top:28px"><p>{esc(f['disclosure'])}</p></div></div>
</div></section>"""
    elif f.get("from_video"):
        sources_block = f"""<section class="block"><div class="wrap"><p class="fine">Sources and full credits are listed in the <a href="{watch}" rel="noopener">film's description on YouTube</a>.</p></div></section>"""
    else:
        sources_block = f"""<section class="block"><div class="wrap"><div class="intro"><h2>Credits</h2></div><ul class="src-list credits">{credits}</ul></div></section>"""

    related_art = "".join(article_card(ART_BY[a][0], R) for a in f.get("related_articles", []) if a in ART_BY)
    about = f"""<section class="block"><div class="wrap two-col">
  <div>
    <span class="kicker">About the film</span>
    <h2 style="margin-top:14px">{esc(f.get('headline', ''))}</h2>
    {paras}
  </div>
  <div>
    <span class="kicker">Chapters</span>
    <ol class="chapters" style="margin-top:18px">{chapters}</ol>
    {f'<p class="fine">{chapter_note}</p>' if chapter_note else ''}
  </div>
</div></section>"""
    if f.get("from_video"):
        text = f'<div><span class="kicker">About the film</span><div style="margin-top:14px">{paras}</div></div>' if paras else ""
        marks = f'<div><span class="kicker">Chapters</span><ol class="chapters" style="margin-top:18px">{chapters}</ol><p class="fine">{chapter_note}</p></div>' if chapters else ""
        about = f'<section class="block"><div class="wrap{" two-col" if text and marks else ""}">{text}{marks}</div></section>' if text or marks else ""
    body = f"""
<section class="film-hero"><div class="wrap">
  {crumbs_html(R, items)}
  <h1>{esc(f['title'])}</h1>
  <div class="meta-row">{''.join(meta)}</div>
  {f"""<p class="lede">{esc(f['premise'])}</p>""" if f['premise'] else ""}
  {player}
</div></section>

{about}
{''.join(sections)}
{sources_block}
{credit_block}
<section class="block"><div class="wrap">
  {f'<div class="sec-head"><div><span class="kicker idx">Go deeper</span><h2>Encyclopedia entries from this film.</h2></div><a class="link-more" href="{R}encyclopedia/">All entries &rarr;</a></div><div class="grid g3" style="margin-bottom:80px">{related_art}</div>' if related_art else ''}
  <div class="sec-head"><div><h2>{earlier_heading() if f is LATEST else 'More films'}</h2></div><a class="link-more" href="{R}documentaries/">All films &rarr;</a></div>
  <div class="grid {'g4' if f is LATEST else 'g3'}">{earlier_cards(R, f['slug'], 4) if f is LATEST else film_card(LATEST, R) + earlier_cards(R, f['slug'], 2)}</div>
</div></section>"""
    jsonld = [crumbs_ld(items)]
    if yt:
        thumb = [f"{BASE}/static/img/{f['thumbnail']}-1280.jpg"] if f.get("thumbnail") else [f"{BASE}/static/img/brand/logo-512.png"]
        jsonld.insert(0, {"@context": "https://schema.org", "@type": "VideoObject", "name": f["title"], "description": (f["premise"] + " " + f["summary"]).strip() or f["title"],
             "thumbnailUrl": thumb, "uploadDate": f.get("published", "") + "T00:00:00Z",
             **({"duration": iso_dur(f["duration_s"])} if f.get("duration_s") else {}), "embedUrl": f"https://www.youtube-nocookie.com/embed/{yt}", "contentUrl": watch,
             "publisher": {"@type": "Organization", "name": "Invisium", "logo": {"@type": "ImageObject", "url": f"{BASE}/static/img/brand/logo-512.png"}},
             "hasPart": [{"@type": "Clip", "name": c["title"], "startOffset": c["t"],
                          **({"endOffset": end} if (end := f["chapters"][i + 1]["t"] if i + 1 < len(f["chapters"]) else f.get("duration_s")) else {}), "url": f"{watch}&t={c['t']}s"}
                         for i, c in enumerate(f["chapters"])]})
    og = f"{BASE}/static/img/{f['og_image']}" if f.get("og_image") else f"{BASE}/static/img/brand/logo-512.png"
    layout(path, f["title"], (f["premise"] + " " + f["summary"]).strip() or f["title"], body, og_image=og,
           jsonld=jsonld, og_type="video.other" if yt else "article", priority="0.9" if f in FILMS else "0.6", listed=is_listed(f))


def build_films_index() -> None:
    path = "documentaries/"
    R = rel(path)
    items = [("Home", ""), ("Films", path)]
    f = LATEST
    page = f"{R}documentaries/{f['slug']}/"
    body = f"""<section class="page-head"><div class="wrap">{crumbs_html(R, items)}<h1>Films</h1>
<p class="lede">Each film takes one immense question and follows it as far as imagination and physics will carry it.</p></div></section>
<section class="block"><div class="wrap feature">
<a class="feature-media" href="{page}" aria-label="{esc(f['title'])}">{poster(f, R, eager=True)}</a>
<div><p class="card-sub">{new_label("The new film", "Featured film")}</p><h2>{esc(f['title'])}</h2>{''.join(f"<p>{esc(x)}</p>" for x in ([f['premise'], f['summary']] if f.get('from_video') else [f['summary'], f['description'][-1]]) if x)}
<div class="cta-row"><a class="btn btn-gold" href="{page}">Enter the film {ARROW}</a></div></div>
</div></section>
<section class="block"><div class="wrap">
<div class="sec-head"><div><h2>{esc(earlier_heading())}</h2>{earlier_intro()}</div><a class="link-more" href="{SITE['youtube_url']}" rel="noopener">YouTube channel &rarr;</a></div>
<div class="grid g2 films-2">{earlier_cards(R)}</div>
</div></section>"""
    lst = {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "url": f"{BASE}/documentaries/{x['slug']}/"} for i, x in enumerate(FILMS)]}
    layout(path, "Films", "Cinematic films from Invisium, from a civilization a billion years ahead of us to the hidden machinery of everyday life.", body,
           jsonld=[lst, crumbs_ld(items)], priority="0.8")


def build_encyclopedia() -> None:
    path = "encyclopedia/"
    R = rel(path)
    items = [("Home", ""), ("Encyclopedia", path)]
    blocks, empty = [], []
    for i, s in enumerate(SITE["subjects"], 1):
        arts = subject_articles(s["id"])
        if arts:
            blocks.append(f"""<div style="margin-bottom:88px"><div class="sec-head"><div><span class="kicker idx">{i:02d}</span><h2><a href="{R}encyclopedia/{s['id']}/" style="text-decoration:none;color:inherit">{esc(s['name'])}</a></h2><p>{esc(s['blurb'])}</p></div></div>
<div class="grid g3">{''.join(article_card(m, R) for m, _ in arts)}</div></div>""")
        else:
            empty.append(f'<div class="card subject empty"><div><span class="n">{i:02d}</span><h3>{esc(s["name"])}</h3><p>{esc(s["blurb"])}</p></div><span class="count">First entries in preparation</span></div>')
    body = f"""<section class="page-head"><div class="wrap">{crumbs_html(R, items)}<h1>The Invisium encyclopedia</h1>
<p class="lede">Written companions to our earlier films, each with its own sources: how sound travels, how a battery stores energy, how a robot keeps its balance.</p></div></section>
<section class="block"><div class="wrap">{''.join(blocks)}
</div></section>"""
    layout(path, "Encyclopedia", "Sourced explanations of physics, electronics, computing, robotics, energy and human physiology, written alongside Invisium films.",
           body, jsonld=[crumbs_ld(items)], priority="0.8")
    for s in SITE["subjects"]:
        arts = subject_articles(s["id"])
        if not arts:
            continue
        sp = f"encyclopedia/{s['id']}/"
        R2 = rel(sp)
        it = items + [(s["name"], sp)]
        b = f"""<section class="page-head"><div class="wrap">{crumbs_html(R2, it)}<h1>{esc(s['name'])}</h1><p class="lede">{esc(s['blurb'])}</p></div></section>
<section class="block"><div class="wrap"><div class="grid g3">{''.join(article_card(m, R2) for m, _ in arts)}</div></div></section>"""
        layout(sp, s["name"], f"Invisium encyclopedia: {s['name']}. {s['blurb']}", b, jsonld=[crumbs_ld(it)], priority="0.6")


def build_article(m: dict, body_html: str) -> None:
    path = art_path(m)
    R = rel(path)
    s = SUBJECTS[m["subject"]]
    items = [("Home", ""), ("Encyclopedia", "encyclopedia/"), (s["name"], f"encyclopedia/{s['id']}/"), (m["title"], path)]
    hero = ""
    if m.get("image"):
        hero = f'<figure class="article-hero reveal">{img_tag(R, m["image"], m.get("image_alt", ""), "(max-width:1240px) 100vw, 1180px", eager=True)}<figcaption>{esc(m.get("image_note", ""))}</figcaption></figure>'
    film = FILM_BY.get(m.get("film", ""))
    aside = []
    if film:
        aside.append(f"""<a class="card" href="{R}documentaries/{film['slug']}/"><div class="media">{img_tag(R, film['card_image'], film['card_image_alt'], '300px')}</div>
<div class="body"><span class="tag">From the film</span><h3>{esc(film['title'])}</h3></div></a>""")
    if m.get("demo") in DEMO_BY:
        d = DEMO_BY[m["demo"]]
        aside.append(f"""<a class="card" href="{R}interactive/{d['slug']}/"><div class="body"><span class="tag signal">Try it</span><h3>{esc(d['title'])}</h3><p>{esc(d['summary'])}</p></div></a>""")
    related = [ART_BY[r][0] for r in m.get("related", []) if r in ART_BY]
    if related:
        aside.append('<div><span class="kicker">Related entries</span><ul class="src-list" style="margin-top:10px">' +
                     "".join(f'<li><a href="{R}{art_path(r)}">{esc(r["title"])}</a></li>' for r in related) + "</ul></div>")
    sources = "".join(f'<li><a href="{esc(x["url"])}" rel="noopener">{esc(x["title"])}</a> <span class="pub">· {esc(x["publisher"])}</span></li>' if x.get("url")
                      else f'<li>{esc(x["title"])} <span class="pub">· {esc(x["publisher"])}</span></li>' for x in m.get("sources", []))
    body = f"""<section class="page-head"><div class="wrap">{crumbs_html(R, items)}<h1>{esc(m['title'])}</h1><p class="lede">{esc(m['summary'])}</p>
<div class="meta-row" style="margin-top:18px"><span><b>{esc(s['name'])}</b></span><span>Updated {human_date(m['updated'])}</span><span>{len(re.sub('<[^>]+>', ' ', body_html).split()) // 220 + 1} min read</span></div></div></section>
<section class="block" style="padding-top:48px"><div class="wrap">{hero}
<div class="article-layout" style="margin-top:48px"><article class="prose">{body_html}
<h2 id="sources">Sources</h2><ul class="src-list">{sources}</ul>
<p class="mono" style="margin-top:28px;font-size:.68rem">Found an error? <a href="{R}corrections/">Tell us</a>; we correct openly.</p></article>
<aside class="aside">{''.join(aside)}</aside></div></div></section>"""
    words = len(re.sub("<[^>]+>", " ", body_html).split())
    art = {"@context": "https://schema.org", "@type": "Article", "headline": m["title"], "description": m["summary"],
           "dateModified": m["updated"], "datePublished": m.get("published", m["updated"]), "wordCount": words,
           "author": {"@type": "Organization", "name": "Invisium", "url": BASE + "/"},
           "publisher": {"@type": "Organization", "name": "Invisium", "logo": {"@type": "ImageObject", "url": f"{BASE}/static/img/brand/logo-512.png"}},
           "mainEntityOfPage": f"{BASE}/{path}", "articleSection": s["name"]}
    if m.get("image"):
        art["image"] = f"{BASE}/static/img/{m['image']}-1600.webp"
    layout(path, m["title"], m["summary"], body, jsonld=[art, crumbs_ld(items)], og_type="article",
           og_image=f"{BASE}/static/img/{m['og_image']}" if m.get("og_image") else None, priority="0.7")


def build_demos() -> None:
    path = "interactive/"
    R = rel(path)
    items = [("Home", ""), ("Interactive", path)]
    body = f"""<section class="page-head"><div class="wrap">{crumbs_html(R, items)}<h1>Interactive science</h1>
<p class="lede">Lightweight simulations that run in your browser. Each one models a principle from our films and encyclopedia; none of them represents a particular company's design.</p></div></section>
<section class="block"><div class="wrap"><div class="grid g2">{''.join(demo_card(d, R) for d in DEMOS)}</div>
</div></section>"""
    layout(path, "Interactive science", "Browser simulations of gear ratios, battery chemistry and more, from Invisium.", body, jsonld=[crumbs_ld(items)], priority="0.7")
    for d in DEMOS:
        p = f"interactive/{d['slug']}/"
        R2 = rel(p)
        it = items + [(d["title"], p)]
        art = ART_BY.get(d.get("article", ""), (None,))[0]
        learn = f'<a class="btn btn-line" href="{R2}{art_path(art)}">Read: {esc(art["title"])} {ARROW}</a>' if art else ""
        b = f"""<section class="page-head" style="padding-bottom:28px"><div class="wrap">{crumbs_html(R2, it)}<h1>{esc(d['title'])}</h1><p class="lede">{esc(d['intro'])}</p></div></section>
<section class="block" style="padding-top:40px"><div class="wrap">
{d['stage_html']}
<div class="two-col" style="margin-top:56px"><div class="prose">{d['explainer_html']}</div>
<div><div class="note"><p><strong>What this models.</strong> {esc(d['honesty'])}</p></div><div class="cta-row">{learn}</div></div></div>
</div></section>"""
        scripts = f'<script type="importmap">{{"imports":{{"three":"{{{{root}}}}static/vendor/three/three.module.js"}}}}</script><script type="module" src="{{{{root}}}}static/js/demos/{d["script"]}?v={VER}"></script>'
        ld = {"@context": "https://schema.org", "@type": "LearningResource", "name": d["title"], "description": d["intro"],
              "learningResourceType": "Simulation", "isAccessibleForFree": True, "url": f"{BASE}/{p}"}
        layout(p, d["title"], d["intro"], b, jsonld=[ld, crumbs_ld(it)], scripts=scripts, priority="0.6")


def build_pages() -> None:
    for slug, (m, b) in PAGES.items():
        path = f"{slug}/"
        R = rel(path)
        items = [("Home", ""), (m["title"], path)]
        body = f"""<section class="page-head"><div class="wrap">{crumbs_html(R, items)}<h1>{esc(m['heading'])}</h1><p class="lede">{esc(m['summary'])}</p></div></section>
<section class="block" style="padding-top:56px"><div class="wrap"><div class="article-layout"><article class="prose">{b}</article>
<aside class="aside"><div><span class="kicker">Invisium</span><ul class="src-list" style="margin-top:10px">
{''.join(f'<li><a href="{R}{s}/"{" aria-current=\"page\"" if s == slug else ""}>{esc(PAGES[s][0]["title"])}</a></li>' for s in SITE["editorial_order"] if s in PAGES)}</ul></div></aside></div></div></section>"""
        ld = {"@context": "https://schema.org", "@type": m.get("schema", "WebPage"), "name": m["title"], "description": m["summary"], "url": f"{BASE}/{path}"}
        layout(path, m["title"], m["summary"], body, jsonld=[ld, crumbs_ld(items)], priority="0.5")


def build_404() -> None:
    body = """<section class="page-head" style="border:0;min-height:60vh"><div class="wrap"><span class="kicker">404</span><h1>There is nothing here to see.</h1>
<p class="lede">That page doesn't exist, or it has moved.</p><div class="cta-row"><a class="btn btn-gold" href="{root}">Back to Invisium</a><a class="btn btn-line" href="{root}documentaries/">Films</a></div></div></section>"""
    # GitHub Pages serves 404.html from any depth, so this page uses absolute project paths.
    global rel
    saved = rel
    path = BASE.split("/", 3)[3].strip("/") if BASE.count("/") >= 3 else ""
    prefix = f"/{path}/" if path else "/"
    body = body.replace("{root}", prefix)
    rel = lambda _p: prefix  # noqa: E731
    try:
        layout("404.html", "Page not found", "This page does not exist.", body)
    finally:
        rel = saved


def write_meta() -> None:
    urls = "".join(f"<url><loc>{u}</loc><priority>{p}</priority></url>" for u, p in SITEMAP)
    (OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n', encoding="utf-8", newline="\n")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8", newline="\n")
    shutil.copyfile(STATIC / "favicon.ico", OUT / "favicon.ico")   # the standard address, for services that look there first
    (OUT / ".nojekyll").write_text("", encoding="utf-8", newline="\n")


def check(release: bool) -> list[str]:
    problems = []
    for p in OUT.rglob("*.html"):
        t = p.read_text(encoding="utf-8")
        for pat in PRIVATE_PATTERNS:
            if re.search(pat, t):
                problems.append(f"{p.relative_to(OUT)}: private marker /{pat}/")
        if release and OWNER_MARK in t:
            problems.append(f"{p.relative_to(OUT)}: owner placeholder still present")
        for src in re.findall(r'(?:src|href)="(\.[^"#?]+)"', t):
            target = (p.parent / src).resolve()
            if src.endswith("/"):
                target = target / "index.html"
            if not target.exists():
                problems.append(f"{p.relative_to(OUT)}: broken link {src}")
    return problems


def main() -> int:
    release = "--release" in sys.argv
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(STATIC, OUT / "static")
    build_home()
    build_films_index()
    for f in FILMS + STANDALONE:
        build_film(f)
    build_encyclopedia()
    for m, b in ARTICLES:
        build_article(m, b)
    build_demos()
    build_pages()
    build_404()
    write_meta()
    problems = check(release)
    n = len(list(OUT.rglob("*.html")))
    size = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    print(f"built {n} pages, {size / 1e6:.1f} MB -> {OUT}")
    placeholders = sum(p.read_text(encoding='utf-8').count(OWNER_MARK) for p in OUT.rglob('*.html'))
    if placeholders:
        print(f"note: {placeholders} owner placeholder(s) remain ({OWNER_MARK}); --release refuses until they are filled")
    for pr in problems:
        print("PROBLEM:", pr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
