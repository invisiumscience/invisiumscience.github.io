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


def load_films() -> list[dict]:
    """content/films/*.json, overlaid with the shared brand-sites contract data/episodes.json (status, YouTube id, date, chapters),
    which `brand_sites.py apply` updates when a published film's draft is approved. Only published films with a written page show."""
    films = {f["slug"]: f for f in (load_json(p) for p in (CONTENT / "films").glob("*.json"))}
    ep_file = ROOT / "data" / "episodes.json"
    for e in (load_json(ep_file).get("episodes", []) if ep_file.exists() else []):
        f = films.get(e.get("slug"))
        if not f:
            continue                                   # a draft with no written page yet: the site session writes it first
        if e.get("youtube_id"):
            f["youtube_id"] = e["youtube_id"]
        if e.get("published_at"):
            f["published"] = e["published_at"]
        if e.get("chapters"):
            f["chapters"] = [{"t": _secs(c["t"]), "title": c["title"]} for c in e["chapters"] if c.get("t") is not None]
        if e.get("status") == "published":
            f["status"] = "published"
        elif e.get("status") and f.get("status") != "scheduled":
            films.pop(f["slug"])
    return sorted(films.values(), key=lambda f: f.get("published", ""), reverse=True)


def is_listed(f: dict) -> bool:
    """Listed (home, documentaries index, sitemap) only once public on YouTube and given a card image."""
    return bool(f.get("youtube_id")) and f.get("status") != "scheduled" and bool(f.get("card_image"))


ALL_FILMS = load_films()
FILMS = [f for f in ALL_FILMS if is_listed(f)]
STANDALONE = [f for f in ALL_FILMS if not is_listed(f)]   # e.g. a scheduled premiere: page live, not listed yet
FILM_BY = {f["slug"]: f for f in FILMS}
ARTICLES = sorted((load_doc(p) for p in (CONTENT / "encyclopedia").glob("*.inc")), key=lambda a: (a[0].get("order", 99), a[0]["title"]))
ART_BY = {m["slug"]: (m, b) for m, b in ARTICLES}
PAGES = {p.stem: load_doc(p) for p in (CONTENT / "pages").glob("*.inc")}
DEMOS = load_json(CONTENT / "demos.json")
DEMO_BY = {d["slug"]: d for d in DEMOS}
SITEMAP: list[tuple[str, str]] = []
import hashlib
VER = hashlib.sha1(b"".join(p.read_bytes() for p in sorted(STATIC.rglob("*")) if p.is_file() and p.suffix in (".css", ".js"))).hexdigest()[:10]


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


ARROW = '<span class="arr" aria-hidden="true">&rarr;</span>'


def header(R: str, current: str) -> str:
    items = [("documentaries/", "Documentaries"), ("encyclopedia/", "Encyclopedia"), ("interactive/", "Interactive"),
             ("standards/", "Standards"), ("about/", "About")]
    links = "".join(
        f'<a href="{R}{h}"{" aria-current=\"page\"" if current.startswith(h) else ""}>{t}</a>' for h, t in items)
    return f"""<a class="skip" href="#main">Skip to content</a>
<header class="site-header"><div class="wrap">
  <a class="brand" href="{R}" aria-label="Invisium home"><img class="brand-mark" src="{R}static/img/brand/disc-96.png" width="34" height="34" alt=""><span class="brand-word">INVISIUM</span></a>
  <button class="nav-toggle" aria-expanded="false" aria-controls="site-nav">Menu</button>
  <nav class="nav" id="site-nav" aria-label="Main">{links}</nav>
</div></header>"""


def footer(R: str) -> str:
    yt = SITE["youtube_url"]
    subj = "".join(f'<li><a href="{R}encyclopedia/{s["id"]}/">{esc(s["name"])}</a></li>' for s in SITE["subjects"] if subject_articles(s["id"]))
    return f"""<footer class="site-footer"><div class="wrap">
  <div class="foot-grid">
    <div>
      <a class="brand" href="{R}" aria-label="Invisium home"><img class="brand-mark" src="{R}static/img/brand/disc-96.png" width="34" height="34" alt=""><span class="brand-word">INVISIUM</span></a>
      <p class="foot-sig">{esc(SITE["signature"])}</p>
      <p style="font-size:.92rem;max-width:26em">{esc(SITE["footer_blurb"])}</p>
    </div>
    <div><h4>Watch</h4><ul>
      <li><a href="{R}documentaries/">Documentaries</a></li>
      <li><a href="{yt}" rel="noopener">YouTube channel</a></li>
      <li><a href="{R}interactive/">Interactive science</a></li></ul></div>
    <div><h4>Encyclopedia</h4><ul>{subj}<li><a href="{R}encyclopedia/">All subjects</a></li></ul></div>
    <div><h4>Invisium</h4><ul>
      <li><a href="{R}about/">Mission</a></li>
      <li><a href="{R}method/">Research method</a></li>
      <li><a href="{R}standards/">Editorial standards</a></li>
      <li><a href="{R}corrections/">Corrections</a></li>
      <li><a href="{R}sources/">Sources &amp; attribution</a></li>
      <li><a href="{R}contact/">Contact</a></li></ul></div>
  </div>
  <div class="foot-base"><span>&copy; {date.today().year} Invisium. Independent science &amp; technology publication.</span>
  <span>Illustrations are labeled where they show a generic or simplified mechanism. <a href="{R}standards/">How we label</a>.</span></div>
</div></footer>"""


def layout(path: str, title: str, desc: str, body: str, *, og_image: str | None = None, jsonld: list | None = None,
           scripts: str = "", og_type: str = "website", priority: str = "0.6", listed: bool = True) -> None:
    R = rel(path)
    url = f"{BASE}/{path}"
    full_title = title if title.startswith("Invisium") else f"{title} · Invisium"
    og = og_image or f"{BASE}/static/img/films/how-your-phone-plays-music/speaker-og.jpg"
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
<link rel="icon" href="{R}static/img/brand/favicon-32.png" type="image/png" sizes="32x32">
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
    dest.write_text(doc, encoding="utf-8")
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
    return f"{int(dd)} {['January','February','March','April','May','June','July','August','September','October','November','December'][int(m) - 1]} {y}"


def subject_articles(sid: str):
    return [(m, b) for m, b in ARTICLES if m["subject"] == sid]


def article_card(m: dict, R: str) -> str:
    s = SUBJECTS[m["subject"]]
    media = f'<div class="media">{img_tag(R, m["image"], m.get("image_alt", ""), "(max-width:620px) 100vw, 33vw")}</div>' if m.get("image") else ""
    return f"""<a class="card reveal" href="{R}{art_path(m)}">{media}<div class="body">
<span class="tag dim">{esc(s["name"])}</span><h3>{esc(m["title"])}</h3><p>{esc(m["summary"])}</p></div></a>"""


def film_card(f: dict, R: str) -> str:
    return f"""<a class="card reveal" href="{R}documentaries/{f['slug']}/"><div class="media">{img_tag(R, f['card_image'], f['card_image_alt'], '(max-width:620px) 100vw, 50vw')}</div>
<div class="body"><span class="tag">Documentary · {fmt_dur(f['duration_s'])}</span><h3>{esc(f['title'])}</h3><p>{esc(f['premise'])}</p></div></a>"""


def upcoming_cards() -> str:
    out = []
    for u in SITE["upcoming"]:
        planned = u["status"].lower() == "planned"
        out.append(f"""<div class="card upcoming reveal"><div class="status"><span class="dot{' planned' if planned else ''}" aria-hidden="true"></span>{esc(u['status'])}</div>
<h3>{esc(u['title'])}</h3><p>{esc(u['line'])}</p><div class="foot"><span class="tag dim">{esc(SUBJECTS[u['subject']]['name'])}</span></div></div>""")
    return "".join(out)


def demo_card(d: dict, R: str) -> str:
    return f"""<a class="card reveal" href="{R}interactive/{d['slug']}/"><div class="media">{img_tag(R, d['image'], d['image_alt'], '(max-width:620px) 100vw, 50vw')}</div>
<div class="body"><span class="tag signal">Interactive</span><h3>{esc(d['title'])}</h3><p>{esc(d['summary'])}</p></div></a>"""


# ------------------------------------------------------------------ pages
def build_home() -> None:
    R = rel("")
    f = FILMS[0]
    stills = "".join(f"""<figure class="still reveal"><a href="{R}{art_path(ART_BY[s['article']][0])}">{img_tag(R, s['image'], s['alt'], '(max-width:620px) 100vw, 25vw')}</a>
<figcaption><span class="mono">{esc(s['label'])}</span>{esc(s['caption'])}</figcaption></figure>""" for s in SITE["home_stills"])
    subjects = []
    for i, s in enumerate(SITE["subjects"], 1):
        n = len(subject_articles(s["id"]))
        if n:
            subjects.append(f"""<a class="card subject reveal" href="{R}encyclopedia/{s['id']}/"><div><span class="n">{i:02d}</span><h3>{esc(s['name'])}</h3><p>{esc(s['blurb'])}</p></div>
<span class="count">{n} {'entry' if n == 1 else 'entries'}</span></a>""")
    pillars = "".join(f"""<div class="pillar reveal"><span class="kicker">{esc(p['k'])}</span><h3>{esc(p['t'])}</h3><p>{esc(p['d'])}</p></div>""" for p in SITE["pillars"])
    body = f"""
<section class="hero" aria-labelledby="hero-title">
  <div class="hero-media">{img_tag(R, SITE['hero_image'], SITE['hero_alt'], eager=True)}</div>
  <div class="scanline" aria-hidden="true"></div>
  <div class="wrap">
    <span class="kicker">Science &amp; technology documentaries</span>
    <h1 id="hero-title">Making the <em>invisible</em> visible.</h1>
    <p class="lede">{esc(SITE['hero_lede'])}</p>
    <div class="cta-row"><a class="btn btn-gold" href="{R}documentaries/{f['slug']}/">Watch the latest documentary {ARROW}</a>
    <a class="btn btn-line" href="{R}encyclopedia/">Explore the encyclopedia</a></div>
  </div>
</section>

<section class="block" aria-labelledby="latest">
  <div class="wrap">
    <div class="sec-head"><div><span class="kicker idx">01 · Latest documentary</span><h2 id="latest">{esc(f['title'])}</h2></div><a class="link-more" href="{R}documentaries/">All documentaries &rarr;</a></div>
    <div class="feature reveal">
      <a class="feature-media" href="{R}documentaries/{f['slug']}/" aria-label="{esc(f['title'])}">{img_tag(R, f['feature_image'], f['feature_image_alt'], '(max-width:860px) 100vw, 58vw')}</a>
      <div>
        <div class="meta-row"><span><b>{human_date(f['published'])}</b></span><span>{fmt_dur(f['duration_s'])}</span><span>{len(f['chapters'])} chapters</span></div>
        <p class="lede" style="font-size:1.12rem">{esc(f['premise'])}</p>
        <p>{esc(f['summary'])}</p>
        <div class="cta-row"><a class="btn btn-line" href="{R}documentaries/{f['slug']}/">Chapters, discoveries &amp; sources {ARROW}</a></div>
      </div>
    </div>
  </div>
</section>

<section class="block" aria-labelledby="inside">
  <div class="wrap">
    <div class="sec-head"><div><span class="kicker idx">02 · Inside the film</span><h2 id="inside">Every frame is an argument about what is really there.</h2>
    <p>Our engineering visualizations slow time down by factors of millions and magnify motion that is smaller than an atom. Each links to the encyclopedia entry that explains it properly.</p></div></div>
    <div class="grid g4">{stills}</div>
  </div>
</section>

<section class="block" aria-labelledby="subjects">
  <div class="wrap">
    <div class="sec-head"><div><span class="kicker idx">03 · Encyclopedia</span><h2 id="subjects">Explanations that go one layer deeper.</h2>
    <p>Substantial entries, each tied to a documentary and its sources. We add a subject only when we have something worth reading in it.</p></div><a class="link-more" href="{R}encyclopedia/">All subjects &rarr;</a></div>
    <div class="grid g4">{''.join(subjects)}</div>
  </div>
</section>

<section class="block" aria-labelledby="interactive">
  <div class="wrap">
    <div class="sec-head"><div><span class="kicker idx">04 · Interactive science</span><h2 id="interactive">Change one thing. Watch what it costs.</h2>
    <p>Small, honest simulations you can run in the browser. They model the principle, not any company's product.</p></div><a class="link-more" href="{R}interactive/">All demos &rarr;</a></div>
    <div class="grid g2">{''.join(demo_card(d, R) for d in DEMOS)}</div>
  </div>
</section>

<section class="block" aria-labelledby="next">
  <div class="wrap">
    <div class="sec-head"><div><span class="kicker idx">05 · In production</span><h2 id="next">What we are investigating next.</h2>
    <p>Films are announced here when work begins. Release dates are published only when they are certain.</p></div></div>
    <div class="grid g4">{upcoming_cards()}</div>
  </div>
</section>

<section class="block band" aria-labelledby="mission">
  <div class="wrap">
    <span class="kicker">06 · Why Invisium exists</span>
    <p class="statement reveal" id="mission" style="margin-top:22px">{SITE['mission_statement']}</p>
    <div class="grid g3 pillars">{pillars}</div>
    <div class="cta-row" style="margin-top:40px"><a class="btn btn-line" href="{R}about/">Our mission {ARROW}</a><a class="btn btn-line" href="{R}standards/">Editorial standards {ARROW}</a></div>
  </div>
</section>"""
    web = {"@context": "https://schema.org", "@type": "WebSite", "name": "Invisium", "url": BASE + "/", "description": SITE["description"]}
    layout("", "Invisium · Making the invisible visible", SITE["description"], body, jsonld=[org_ld(), web], priority="1.0")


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
        chapter_note = "Chapter links will open the film on YouTube once it is public."
    paras = "".join(f"<p>{esc(p)}</p>" for p in f["description"])
    items = [("Home", ""), ("Documentaries", "documentaries/"), (f["title"], path)]

    if yt and f.get("thumbnail"):
        player = f"""<div class="player">
    <button type="button" data-yt="{yt}" data-title="{esc(f['title'])}" aria-label="Play “{esc(f['title'])}” (loads the YouTube player)">
      <img src="{R}static/img/{f['thumbnail']}-1280.webp" srcset="{R}static/img/{f['thumbnail']}-640.webp 640w, {R}static/img/{f['thumbnail']}-1280.webp 1280w" sizes="(max-width:1240px) 100vw, 1180px" width="1280" height="720" alt="{esc(f['thumbnail_alt'])}" fetchpriority="high">
      <span class="play" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M6 4l14 8-14 8z" fill="#F6DC9C"/></svg></span>
    </button>
    <p class="consent">Pressing play loads the video from YouTube (privacy-enhanced mode). <a href="{watch}" rel="noopener">Watch on YouTube</a> instead.</p>
  </div>"""
    elif yt:
        player = f"""<div class="player premiere"><button type="button" data-yt="{yt}" data-title="{esc(f['title'])}" aria-label="Play “{esc(f['title'])}” (loads the YouTube player)">
      <span class="premiere-title">{esc(f['title'])}</span><span class="play" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M6 4l14 8-14 8z" fill="#F6DC9C"/></svg></span></button>
    <p class="consent">Pressing play loads the video from YouTube (privacy-enhanced mode). <a href="{watch}" rel="noopener">Watch on YouTube</a> instead.</p></div>"""
    else:
        player = f"""<div class="player premiere" id="video" data-video-slot="{esc(f['slug'])}">
    <div class="premiere-card"><span class="kicker">Premiere</span><p class="premiere-title">{esc(f['title'])}</p>
    <p>{esc(f.get('premiere', 'The film will appear here once it is public on YouTube.'))}</p>
    <p><a href="{SITE['youtube_url']}" rel="noopener">Invisium on YouTube</a></p></div></div>"""

    meta = [f"<span><b>{'Published ' + human_date(f['published']) if f.get('published') and yt else 'Premieres ' + esc(f.get('premiere_short', 'soon'))}</b></span>",
            f"<span>{fmt_dur(f['duration_s'])}</span>", f"<span>{esc(SUBJECTS[f['subject']]['name'])}</span>", f"<span>{len(f['chapters'])} chapters</span>"]

    sections = []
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

    related_art = "".join(article_card(ART_BY[a][0], R) for a in f.get("related_articles", []) if a in ART_BY)
    body = f"""
<section class="film-hero"><div class="wrap">
  {crumbs_html(R, items)}
  <h1>{esc(f['title'])}</h1>
  <div class="meta-row">{''.join(meta)}</div>
  <p class="lede">{esc(f['premise'])}</p>
  {player}
</div></section>

<section class="block"><div class="wrap two-col">
  <div>
    <span class="kicker">About the film</span>
    <h2 style="margin-top:14px">{esc(f['headline'])}</h2>
    {paras}
  </div>
  <div>
    <span class="kicker">Chapters</span>
    <ol class="chapters" style="margin-top:18px">{chapters}</ol>
    <p class="mono" style="margin-top:14px;font-size:.68rem">{chapter_note}</p>
  </div>
</div></section>
{''.join(sections)}
<section class="block" id="sources"><div class="wrap two-col">
  <div><span class="kicker">Sources</span><h2 style="margin-top:14px">{esc(f.get('sources_heading', 'Where every number comes from.'))}</h2>
  <p>{esc(f.get('sources_intro', 'The research file behind the script names a source for each figure. These are the published references it relied on.'))} <a href="{R}method/">How we research and check</a>.</p>
  {groups}</div>
  <div><span class="kicker">Credits &amp; disclosure</span><ul class="src-list" style="margin-top:18px">{credits}</ul>
  <div class="note signal" style="margin-top:28px"><p>{esc(f['disclosure'])}</p></div></div>
</div></section>
{credit_block}
<section class="block"><div class="wrap">
  {f'<div class="sec-head"><div><span class="kicker idx">Go deeper</span><h2>Encyclopedia entries from this film.</h2></div><a class="link-more" href="{R}encyclopedia/">All entries &rarr;</a></div><div class="grid g3" style="margin-bottom:80px">{related_art}</div>' if related_art else ''}
  <div class="sec-head"><div><span class="kicker idx">Next from Invisium</span><h2>In production.</h2></div></div>
  <div class="grid g4">{upcoming_cards()}</div>
</div></section>"""
    jsonld = [crumbs_ld(items)]
    if yt:
        thumb = [f"{BASE}/static/img/{f['thumbnail']}-1280.jpg"] if f.get("thumbnail") else [f"{BASE}/static/img/brand/logo-512.png"]
        jsonld.insert(0, {"@context": "https://schema.org", "@type": "VideoObject", "name": f["title"], "description": f["premise"] + " " + f["summary"],
             "thumbnailUrl": thumb, "uploadDate": f.get("published", "") + "T00:00:00Z",
             "duration": iso_dur(f["duration_s"]), "embedUrl": f"https://www.youtube-nocookie.com/embed/{yt}", "contentUrl": watch,
             "publisher": {"@type": "Organization", "name": "Invisium", "logo": {"@type": "ImageObject", "url": f"{BASE}/static/img/brand/logo-512.png"}},
             "hasPart": [{"@type": "Clip", "name": c["title"], "startOffset": c["t"],
                          "endOffset": (f["chapters"][i + 1]["t"] if i + 1 < len(f["chapters"]) else f["duration_s"]), "url": f"{watch}&t={c['t']}s"}
                         for i, c in enumerate(f["chapters"])]})
    og = f"{BASE}/static/img/{f['og_image']}" if f.get("og_image") else f"{BASE}/static/img/brand/logo-512.png"
    layout(path, f["title"], f["premise"] + " " + f["summary"], body, og_image=og,
           jsonld=jsonld, og_type="video.other" if yt else "article", priority="0.9", listed=is_listed(f))


def build_films_index() -> None:
    path = "documentaries/"
    R = rel(path)
    items = [("Home", ""), ("Documentaries", path)]
    body = f"""<section class="page-head"><div class="wrap">{crumbs_html(R, items)}<h1>Documentaries</h1>
<p class="lede">Long-form films about the hidden mechanisms inside everyday technology. Each one has a page here with its chapters, key discoveries, the illustrations we built, and every source.</p></div></section>
<section class="block"><div class="wrap">
<div class="sec-head"><div><span class="kicker idx">Published</span><h2>Watch now</h2></div><a class="link-more" href="{SITE['youtube_url']}" rel="noopener">YouTube channel &rarr;</a></div>
<div class="grid g2">{''.join(film_card(f, R) for f in FILMS)}</div>
<div class="sec-head" style="margin-top:96px"><div><span class="kicker idx">In production</span><h2>Coming from Invisium</h2><p>We name a release date only when it is certain. Until a film is published it has no page and no footage here.</p></div></div>
<div class="grid g4">{upcoming_cards()}</div>
</div></section>"""
    lst = {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "url": f"{BASE}/documentaries/{f['slug']}/"} for i, f in enumerate(FILMS)]}
    layout(path, "Documentaries", "Invisium's published science and technology documentaries, with chapters, discoveries and sources.", body,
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
<p class="lede">Clear, sourced explanations of the science behind our documentaries. Every entry says what is established, what is simplified, and where the numbers come from.</p></div></section>
<section class="block"><div class="wrap">{''.join(blocks)}
<div class="sec-head"><div><span class="kicker idx">Subjects in preparation</span><h2>More subjects as our films reach them.</h2><p>We would rather publish a few strong entries than many thin ones. These subjects open when there is something substantial to say.</p></div></div>
<div class="grid g3">{''.join(empty)}</div></div></section>"""
    layout(path, "Encyclopedia", "Sourced explanations of physics, electronics, computing, robotics, energy and human physiology, tied to Invisium documentaries.",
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
<div class="body"><span class="tag">From the documentary</span><h3>{esc(film['title'])}</h3></div></a>""")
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
<p class="mono" style="margin-top:40px">More demos are added as our films reach their subjects.</p></div></section>"""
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
    body = """<section class="page-head" style="border:0;min-height:60vh"><div class="wrap"><span class="kicker">404</span><h1>Nothing to see here. Literally.</h1>
<p class="lede">That page doesn't exist, or it has moved.</p><div class="cta-row"><a class="btn btn-gold" href="{root}">Back to Invisium</a><a class="btn btn-line" href="{root}encyclopedia/">Encyclopedia</a></div></div></section>"""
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
    today = date.today().isoformat()
    urls = "".join(f"<url><loc>{u}</loc><lastmod>{today}</lastmod><priority>{p}</priority></url>" for u, p in SITEMAP)
    (OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n', encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")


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
