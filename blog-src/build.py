#!/usr/bin/env python3
"""Builds the blog from blog-src/*.md. Run from anywhere: python3 blog-src/build.py

Writes blog.html, blog/<slug>.html and the blog parts of sitemap.xml and llms.txt.
Header, footer and styles are taken from press.html, so they never drift.
How to add an article: README.md, section Blog. Standard library only.
"""
import html
import json
import re
import struct
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://vitacrypt.xyz"
SUBSCRIBE = '<a class="sub" href="https://vitacrypt.substack.com">Subscribe by email</a>'
REQUIRED = ("title", "date", "description", "cover")
OPTIONAL = ("original", "canonical", "note", "updated")
esc = html.escape


def stop(msg):
    sys.exit(f"blog: {msg}")


def cut(text, start, end, where):
    m = re.search(re.escape(start) + r".*?" + re.escape(end), text, re.S)
    if not m:
        stop(f"{start!r} ... {end!r} not found in {where}")
    return m.group(0)


def local(path, where):
    f = ROOT / path.lstrip("/")
    if not path.startswith("/") or not f.is_file():
        stop(f"{where}: no file {path}")
    return f


def image_size(path, where):
    b = local(path, where).read_bytes()
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", b[16:24])
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        kind = b[12:16]
        if kind == b"VP8 ":
            w, h = struct.unpack("<HH", b[26:30])
            return w & 0x3FFF, h & 0x3FFF
        if kind == b"VP8L":
            n = int.from_bytes(b[21:25], "little")
            return (n & 0x3FFF) + 1, (n >> 14 & 0x3FFF) + 1
        if kind == b"VP8X":
            return int.from_bytes(b[24:27], "little") + 1, int.from_bytes(b[27:30], "little") + 1
    if b[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(b):
            marker, size = b[i + 1], int.from_bytes(b[i + 2:i + 4], "big")
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", b[i + 5:i + 9])
                return w, h
            i += 2 + size
    stop(f"{where}: {path} is not a PNG, JPEG or WebP")


def inline(text, where):
    """**bold**, *italic*, `code`, [text](url). Everything else is plain text."""
    out, pos = [], 0
    for m in re.finditer(r"`([^`]+)`|\*\*(.+?)\*\*|\*([^*\s](?:[^*]*[^*\s])?)\*|\[([^\]]+)\]\(([^)\s]+)\)", text):
        out.append(esc(text[pos:m.start()], quote=False))
        code, bold, em, label, url = m.groups()
        if code:
            out.append(f"<code>{esc(code, quote=False)}</code>")
        elif bold:
            out.append(f"<b>{inline(bold, where)}</b>")
        elif em:
            out.append(f"<em>{inline(em, where)}</em>")
        else:
            if not re.match(r"https://|/|#|mailto:", url):
                stop(f"{where}: link {url!r} must start with https://, /, # or mailto:")
            out.append(f'<a href="{esc(url)}">{inline(label, where)}</a>')
        pos = m.end()
    out.append(esc(text[pos:], quote=False))
    return "".join(out)


def body_html(md, where):
    """Returns (lead, body). A '## ' line that opens the text is the lead under the title."""
    blocks = [b.strip("\n") for b in re.split(r"\n\s*\n", md.strip())]
    lead = blocks.pop(0)[3:] if blocks and re.match(r"## [^\n]+$", blocks[0]) else ""
    # headings step down from h2, whatever level the source uses
    levels = [len(m.group(1)) for b in blocks if (m := re.match(r"(#+) ", b))]
    shift = min(levels) - 2 if levels else 0
    out, ids, i = [], set(), 0
    while i < len(blocks):
        b, i = blocks[i], i + 1
        lines = b.split("\n")
        if m := re.fullmatch(r"(#+) (.+)", b):
            n = len(m.group(1)) - shift
            if n > 4:
                stop(f"{where}: heading too deep: {b!r}")
            hid = base = re.sub(r"[^a-z0-9]+", "-", m.group(2).lower()).strip("-") or "section"
            k = 2
            while hid in ids:
                hid, k = f"{base}-{k}", k + 1
            ids.add(hid)
            out.append(f'<h{n} id="{hid}">{inline(m.group(2), where)}</h{n}>')
        elif m := re.fullmatch(r"!\[([^\]]+)\]\((\S+)\)", b):
            alt, src = m.groups()
            w, h = image_size(src, where)
            cap = ""
            tall = ' class="tall"' if h > w else ""
            if i < len(blocks) and (c := re.fullmatch(r"\*([^*]+)\*", blocks[i])):
                cap, i = f"<figcaption>{inline(c.group(1), where)}</figcaption>", i + 1
            out.append(f'<figure{tall}><a href="{esc(src)}"><img src="{esc(src)}" alt="{esc(alt)}" width="{w}" height="{h}" loading="lazy" decoding="async"></a>{cap}</figure>')
        elif m := re.fullmatch(r"@video (\S+)\.mp4", b):
            src = m.group(1)
            poster = src.replace("-demo-", "-poster-") + ".jpg"
            for f in (src + ".mp4", src + ".en.vtt", poster):
                local(f, where)
            out.append(f'<video controls playsinline preload="none" poster="{poster}"><source src="{src}.mp4" type="video/mp4"><track kind="captions" src="{src}.en.vtt" srclang="en" label="English" default></video>')
        elif all(re.match(r"\d+\. ", x) for x in lines):
            out.append("<ol>" + "".join(f"<li>{inline(re.sub(r'^[0-9]+[.] ', '', x), where)}</li>" for x in lines) + "</ol>")
        elif all(x.startswith("- ") for x in lines):
            out.append("<ul>" + "".join(f"<li>{inline(x[2:], where)}</li>" for x in lines) + "</ul>")
        elif all(x.startswith(">") for x in lines):
            out.append(f"<blockquote><p>{inline(' '.join(x[1:].strip() for x in lines), where)}</p></blockquote>")
        elif re.match(r"[<|]|```|!\[|@|#|---|[-*] |\d+\. ", b):
            stop(f"{where}: this block is not supported, see README: {b[:80]!r}")
        else:
            out.append(f"<p>{inline(' '.join(lines), where)}</p>")
    return lead, "\n".join(out)


def read(path):
    where = path.name
    m = re.match(r"---\n(.*?)\n---\n(.*)", path.read_text(encoding="utf-8"), re.S)
    if not m:
        stop(f"{where}: no --- block at the top")
    a = {}
    for line in m.group(1).split("\n"):
        key, sep, value = line.partition(":")
        if not sep or key not in REQUIRED + OPTIONAL:
            stop(f"{where}: unknown line {line!r}")
        a[key] = value.strip()
    if missing := [k for k in REQUIRED if not a.get(k)]:
        stop(f"{where}: missing {', '.join(missing)}")
    if len(a["description"]) > 160:
        stop(f"{where}: description is {len(a['description'])} characters, search shows up to 160")
    if not re.fullmatch(r"[a-z0-9-]+", path.stem):
        stop(f"{where}: the file name becomes the address, use a-z, 0-9 and hyphens")
    if a.get("original") and not a["original"].startswith("https://"):
        stop(f"{where}: original must be an https:// address")
    a["date"] = date.fromisoformat(a["date"])
    a["updated"] = date.fromisoformat(a["updated"]) if a.get("updated") else a["date"]
    a["slug"] = path.stem
    a["url"] = f"{SITE}/blog/{path.stem}"
    if "canonical" in a and (a["canonical"] != "self" or not a.get("original")):
        stop(f"{where}: canonical can only be self, next to original")
    a["canonical"] = a["url"] if a.get("canonical") else a.get("original") or a["url"]
    a["cover_size"] = image_size(a["cover"], where)
    a["lead"], a["body"] = body_html(m.group(2), where)
    a["where"] = where
    return a


def day(d):
    return f'<time datetime="{d}">{d.day} {d:%b %Y}</time>'


def page(shell, *, title, desc, url, canonical, image, size, og_type, ld, main, current=False, extra=""):
    data = json.dumps(ld, ensure_ascii=False, indent=1).replace("<", "\\u003c")
    top = shell["top"]
    if current:
        top = top.replace('<a href="/blog">', '<a href="/blog" aria-current="page">')
    return f"""<!DOCTYPE html>
<html lang="en">
<!-- Generated by blog-src/build.py. Edit blog-src/, not this file. -->
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<meta name="theme-color" content="#E3ECF5">
<meta name="color-scheme" content="light">
<title>{esc(title)} · VitaCrypt</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index, follow, max-image-preview:large">
<link rel="canonical" href="{esc(canonical)}">
<link rel="icon" href="/favicon.ico" sizes="16x16 32x32 48x48">
<link rel="icon" type="image/svg+xml" href="/img/vitacrypt-mark.svg">
<link rel="icon" type="image/png" sizes="512x512" href="/img/vitacrypt-mark-512.png">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="VitaCrypt">
<meta property="og:url" content="{esc(url)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{SITE}{esc(image)}">
<meta property="og:image:width" content="{size[0]}">
<meta property="og:image:height" content="{size[1]}">
{extra}<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@vita_crypt">

{shell["head"]}
<link rel="stylesheet" href="/assets/blog.css?v=4">
<script type="application/ld+json">
{data}
</script>
</head>
<body>
{top}
<main>
{main}
</main>
{shell["foot"]}
</body>
</html>
"""


def article_page(shell, a):
    origin = ""
    if a.get("original"):
        host = a["original"].split("/")[2]
        origin = f'\n <p class="small">Originally published on <a href="{esc(a["original"])}">{esc(host)}</a></p>'
    lead = f'\n <p class="lead">{inline(a["lead"], a["where"])}</p>' if a["lead"] else ""
    note = f'\n<div class="note">{inline(a["note"], a["where"])}</div>' if a.get("note") else ""
    main = f"""<article class="wrap post">
<header>
 <a class="tb" href="/blog">Blog</a>
 <h1>{esc(a["title"], quote=False)}</h1>{lead}
 <p class="by"><a href="https://paulburg.com/">Paul Burg</a> {day(a["date"])}</p>{origin}
</header>{note}
<div class="prose">
{a["body"]}
</div>
{SUBSCRIBE}
</article>"""
    ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": a["title"],
        "description": a["description"],
        "image": SITE + a["cover"],
        "datePublished": str(a["date"]),
        "dateModified": str(a["updated"]),
        "inLanguage": "en",
        "author": {"@type": "Person", "@id": "https://paulburg.com/#person", "name": "Paul Burg", "url": "https://paulburg.com/"},
        "publisher": {
            "@type": "Organization", "@id": f"{SITE}/#organization", "name": "VitaCrypt", "url": f"{SITE}/",
            "logo": {"@type": "ImageObject", "url": f"{SITE}/img/vitacrypt-mark-512.png", "width": 512, "height": 512},
        },
        "url": a["url"],
        "mainEntityOfPage": a["canonical"],
    }
    if a.get("original"):
        ld["isBasedOn"] = a["original"]
    extra = f'<meta property="article:published_time" content="{a["date"]}">\n<meta property="article:author" content="https://paulburg.com/">\n'
    return page(shell, title=a["title"], desc=a["description"], url=a["url"], canonical=a["canonical"],
                image=a["cover"], size=a["cover_size"], og_type="article", ld=ld, main=main, extra=extra)


def list_page(shell, posts):
    cards = "\n".join(
        f' <li class="tile"><a href="/blog/{a["slug"]}"><img src="{esc(a["cover"])}" alt="" width="{a["cover_size"][0]}" height="{a["cover_size"][1]}"{" loading=" + chr(34) + "lazy" + chr(34) if i > 1 else ""} decoding="async">'
        f'<div><h2>{esc(a["title"], quote=False)}</h2><p class="by">Paul Burg {day(a["date"])}</p></div></a></li>'
        for i, a in enumerate(posts))
    main = f'<section class="hero"><div class="wrap">\n <h1>Blog</h1>\n {SUBSCRIBE}\n <ul class="posts">\n{cards}\n </ul>\n</div></section>'
    desc = ""
    for a in posts:  # the description is made of article titles, no copy of its own
        if len(desc) + len(a["title"]) > 150:
            break
        desc += a["title"].rstrip(".") + ". "
    ld = {
        "@context": "https://schema.org", "@type": "Blog", "@id": f"{SITE}/blog", "url": f"{SITE}/blog", "name": "VitaCrypt Blog",
        "inLanguage": "en", "publisher": {"@id": f"{SITE}/#organization"},
        "blogPost": [{"@type": "BlogPosting", "headline": a["title"], "url": a["url"], "datePublished": str(a["date"]),
                      "author": {"@type": "Person", "@id": "https://paulburg.com/#person", "name": "Paul Burg"}} for a in posts],
    }
    return page(shell, title="Blog", desc=desc.strip() or posts[0]["title"], url=f"{SITE}/blog", canonical=f"{SITE}/blog",
                image="/img/og-preview-v6.jpg", size=(1200, 630), og_type="website", ld=ld, main=main, current=True)


def between(path, start, end, new):
    text = path.read_text(encoding="utf-8")
    if text.count(start) != 1 or text.count(end) != 1:
        stop(f"{path.name}: markers {start} and {end} must each occur once")
    head, rest = text.split(start)
    path.write_text(head + start + "\n" + new + end + rest.split(end)[1], encoding="utf-8")


def main():
    press = (ROOT / "press.html").read_text(encoding="utf-8")
    shell = {
        "head": cut(press, "<!-- Fonts and shared styles", '<script src="/assets/site.js', "press.html").rsplit("\n", 1)[0]
                + "\n" + cut(press, '<script src="/assets/site.js', "</script>", "press.html"),
        "top": cut(press, '<header class="top">', "</header>", "press.html") + "\n"
               + cut(press, '<nav id="drawer"', "</nav>", "press.html").replace(' aria-current="page"', ""),
        "foot": cut(press, '<footer class="foot">', "</footer>", "press.html"),
    }
    posts = sorted((read(p) for p in (ROOT / "blog-src").glob("*.md")), key=lambda a: (a["date"], a["slug"]), reverse=True)
    if not posts:
        stop("no articles")
    out = ROOT / "blog"
    out.mkdir(exist_ok=True)
    for a in posts:
        (out / f'{a["slug"]}.html').write_text(article_page(shell, a), encoding="utf-8")
    (ROOT / "blog.html").write_text(list_page(shell, posts), encoding="utf-8")
    keep = {a["slug"] for a in posts}
    for f in out.glob("*.html"):
        if f.stem not in keep:
            print(f"blog: warning, blog/{f.name} has no source in blog-src/; delete it if the article is gone")
    urls = [(f"{SITE}/blog", max(a["updated"] for a in posts), "")]
    urls += [(a["url"], a["updated"], f"\n    <image:image>\n      <image:loc>{SITE}{esc(a['cover'])}</image:loc>\n      <image:title>{esc(a['title'])}</image:title>\n    </image:image>") for a in posts]
    between(ROOT / "sitemap.xml", "<!-- blog:start -->", "<!-- blog:end -->",
            "".join(f"  <url>\n    <loc>{u}</loc>\n    <lastmod>{d}</lastmod>{img}\n  </url>\n" for u, d, img in urls) + "  ")
    between(ROOT / "llms.txt", "<!-- blog:start -->", "<!-- blog:end -->",
            "".join(f'- [{a["title"]}]({a["url"]}): {a["description"]} ({a["date"]})\n' for a in posts))
    print(f"blog: {len(posts)} articles built")


if __name__ == "__main__":
    main()
