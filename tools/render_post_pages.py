#!/usr/bin/env python3
"""Generate one static page per news post (news/<id>.html) and rebuild sitemap.xml.

Each post gets its own URL with title, meta description, canonical link,
Open Graph tags and NewsArticle structured data, styled to match news.html.
news.html remains the index. Run after appending to news/posts.json,
alongside render_news.py.
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS_JSON = os.path.join(ROOT, "news", "posts.json")
NEWS_DIR = os.path.join(ROOT, "news")
SITEMAP = os.path.join(ROOT, "sitemap.xml")
BASE = "https://gtageek.me"

STATIC_URLS = [
    ("/", "2026-11-19", "daily", "1.0"),
    ("/news.html", None, "daily", "0.8"),  # lastmod = latest post date
    ("/leonida.html", "2026-09-30", "weekly", "0.8"),
    ("/vice-fm.html", "2026-10-31", "weekly", "0.8"),
    ("/watch.html", "2026-11-19", "daily", "0.9"),
]

CSS = """
  :root{
    --night-0:#08010f;
    --night-1:#1a0b2e;
    --night-2:#3b1654;
    --mag:#ff2e88;
    --mag-soft:#ff5cab;
    --orange:#ff8c42;
    --gold:#ffd25a;
    --cyan:#2de2e6;
    --ink:#fbe9ff;
  }
  *{box-sizing:border-box;margin:0;padding:0}
  body{
    font-family:"Space Mono",monospace;
    color:var(--ink);
    background:
      radial-gradient(120% 60% at 50% 0%, rgba(255,46,136,.14) 0%, transparent 55%),
      linear-gradient(180deg, var(--night-0) 0%, var(--night-1) 60%, var(--night-2) 100%);
    min-height:100vh;
    padding:0 1.25rem 4rem;
  }
  .topnav{
    position:sticky;top:0;z-index:60;
    display:flex;justify-content:space-between;align-items:center;
    padding:.75rem clamp(1rem,4vw,2rem);
    margin:0 -1.25rem 2.5rem;
    background:rgba(8,1,15,.72);
    backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);
    border-bottom:1px solid rgba(255,92,171,.25);
  }
  .topnav a{font-family:"Space Mono",monospace;text-decoration:none;text-transform:uppercase;letter-spacing:.22em;font-size:.7rem}
  .topnav .brand{color:var(--cyan);text-shadow:0 0 8px rgba(45,226,230,.6)}
  .topnav .nav-links{display:flex;gap:.6rem;align-items:center}
  .topnav .nav-links a{
    color:var(--ink);border:1px solid rgba(255,92,171,.35);border-radius:8px;
    padding:.55rem 1.1rem;background:rgba(255,46,136,.06);transition:background .2s;
  }
  .topnav .nav-links a:hover{background:rgba(255,46,136,.22)}
  .topnav .nav-links a.active{background:rgba(255,46,136,.28);box-shadow:0 0 14px rgba(255,46,136,.4)}
  .wrap{max-width:760px;margin:0 auto}
  .eyebrow{
    font-size:.68rem;letter-spacing:.55em;text-transform:uppercase;
    color:var(--cyan);text-shadow:0 0 10px rgba(45,226,230,.8);
    margin-bottom:.9rem;padding-left:.55em;
  }
  .eyebrow a{color:var(--cyan);text-decoration:none}
  article.post{
    border:1px solid rgba(255,92,171,.35);border-radius:14px;
    background:rgba(26,11,46,.55);
    box-shadow:0 0 30px rgba(255,46,136,.12);
    padding:clamp(1.4rem,4vw,2.2rem);
    margin-bottom:2rem;
  }
  article.post .date{
    font-size:.62rem;letter-spacing:.32em;text-transform:uppercase;
    color:var(--cyan);margin-bottom:.8rem;
  }
  article.post h1{
    font-family:"Anton",sans-serif;text-transform:uppercase;letter-spacing:.02em;
    font-size:clamp(1.6rem,5vw,2.4rem);line-height:1.1;color:#fff;
    text-shadow:0 0 14px rgba(255,92,171,.5);margin-bottom:1rem;
  }
  article.post .body p{font-size:.86rem;line-height:1.75;color:rgba(251,233,255,.85);margin-bottom:1rem}
  article.post .body p:last-child{margin-bottom:0}
  article.post .body a{color:var(--cyan)}
  article.post .body strong{color:var(--gold)}
  .sources{margin-top:1.4rem;padding-top:1.1rem;border-top:1px dashed rgba(255,92,171,.3)}
  .sources h2{
    font-size:.62rem;letter-spacing:.32em;text-transform:uppercase;
    color:var(--mag-soft);margin-bottom:.7rem;
  }
  .sources ul{list-style:none}
  .sources li{margin-bottom:.45rem;font-size:.76rem;line-height:1.5}
  .sources li::before{content:"▸ ";color:var(--cyan)}
  .sources a{color:var(--cyan);text-decoration:none;border-bottom:1px dotted rgba(45,226,230,.5)}
  .sources a:hover{border-bottom-style:solid}
  .back{font-size:.75rem;margin-bottom:2rem}
  .back a{color:var(--cyan);text-decoration:none}
  footer{margin-top:3.5rem;text-align:center;font-size:.62rem;letter-spacing:.12em;
    text-transform:uppercase;color:rgba(251,233,255,.4);line-height:2}
  footer a{color:var(--cyan);text-decoration:none}
"""

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title} — gtageek.me</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="https://gtageek.me/og-image.png">
<meta property="og:site_name" content="gtageek.me">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="https://gtageek.me/og-image.png">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Ctext x='8' y='48' font-size='44' font-family='sans-serif' font-weight='bold' fill='%23ff2e88'%3EVI%3C/text%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Anton&family=Space+Mono:wght@400;700&display=swap" rel="stylesheet">
<script type="application/ld+json">{ld}</script>
<style>{css}</style>
</head>
<body>
  <nav class="topnav">
    <a class="brand" href="../index.html">gtageek.me</a>
    <div class="nav-links">
      <a href="../index.html">Countdown</a>
      <a href="../news.html" class="active">News</a>
      <a href="../leonida.html">Leonida</a>
      <a href="https://www.youtube.com/@GTAGeekMe" target="_blank" rel="noopener">YouTube</a>
    </div>
  </nav>

  <div class="wrap">
    <p class="eyebrow"><a href="../news.html">Transmissions from Leonida</a></p>
    <article class="post">
      <p class="date"><time datetime="{date}">{date}</time></p>
      <h1>{title}</h1>
      <div class="body">{body}</div>
{sources}    </article>
    <p class="back"><a href="../news.html">← All news</a></p>
    <footer>Unofficial fan site — not affiliated with Rockstar Games or Take-Two Interactive.<br>
    <a href="../index.html">gtageek.me</a></footer>
  </div>
</body>
</html>
"""


def esc(s):
    return html.escape(s or "", quote=True)


def plain_text(body):
    t = re.sub(r"<[^>]+>", " ", " ".join(body or []))
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


def description(post):
    text = plain_text(post.get("body"))
    if len(text) <= 155:
        return text
    return text[:155].rsplit(" ", 1)[0] + "…"


def render_page(post):
    url = "%s/news/%s.html" % (BASE, post["id"])
    desc = description(post)
    ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "NewsArticle",
        "headline": post.get("title", ""),
        "datePublished": post.get("date", ""),
        "description": desc,
        "mainEntityOfPage": url,
        "publisher": {"@type": "Organization", "name": "gtageek.me"},
    }, ensure_ascii=False)
    sources = ""
    if post.get("sources"):
        items = "".join(
            '<li><a href="%s" target="_blank" rel="noopener">%s</a></li>'
            % (esc(s.get("url", "")), esc(s.get("label", "")))
            for s in post["sources"]
        )
        sources = ('      <div class="sources"><h2>Sources</h2><ul>%s</ul></div>\n'
                   % items)
    return PAGE.format(
        title=esc(post.get("title", "")),
        desc=esc(desc),
        url=url,
        date=esc(post.get("date", "")),
        body="".join(post.get("body") or []),
        sources=sources,
        ld=ld,
        css=CSS,
    )


def write_sitemap(posts):
    latest = max((p.get("date", "") for p in posts), default="")
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    entries = [(BASE + path, mod or latest, freq, pri)
               for path, mod, freq, pri in STATIC_URLS]
    entries += [("%s/news/%s.html" % (BASE, p["id"]), p.get("date", ""),
                 "monthly", "0.6")
                for p in sorted(posts, key=lambda p: p.get("date", ""),
                                reverse=True)]
    for loc, mod, freq, pri in entries:
        lines += ["  <url>",
                  "    <loc>%s</loc>" % loc,
                  "    <lastmod>%s</lastmod>" % mod,
                  "    <changefreq>%s</changefreq>" % freq,
                  "    <priority>%s</priority>" % pri,
                  "  </url>"]
    lines.append("</urlset>")
    with open(SITEMAP, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return len(entries)


def main():
    with open(POSTS_JSON, encoding="utf-8") as f:
        posts = json.load(f).get("posts", [])
    if not posts:
        sys.exit("no posts in posts.json")
    for post in posts:
        path = os.path.join(NEWS_DIR, post["id"] + ".html")
        with open(path, "w", encoding="utf-8") as f:
            f.write(render_page(post))
    n = write_sitemap(posts)
    print("generated %d post pages; sitemap has %d urls" % (len(posts), n))


if __name__ == "__main__":
    main()
