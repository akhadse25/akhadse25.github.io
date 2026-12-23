#!/usr/bin/env python3
"""Pre-render gtageek.me news posts into news.html.

Reads news/posts.json and rewrites the <div id="posts"> block in news.html
with static <article> HTML (newest first), so search engines and no-JS
readers see the full feed. The page's JavaScript refresh from posts.json
is kept as-is. Run after every posts.json update, before publishing.
"""
import html
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS_JSON = os.path.join(ROOT, "news", "posts.json")
NEWS_HTML = os.path.join(ROOT, "news.html")

OPEN = '<div id="posts">'
FOOTER = "\n\n    <footer>"


def esc(s):
    return html.escape(str(s), quote=True)


def render_article(p):
    body = "".join(p.get("body") or [])
    sources = "".join(
        '<li><a href="%s" target="_blank" rel="noopener">%s</a></li>'
        % (esc(s.get("url", "")), esc(s.get("label", "")))
        for s in (p.get("sources") or [])
    )
    out = '<article class="post" id="%s">' % esc(p.get("id", ""))
    out += '<p class="date">%s</p>' % esc(p.get("date", ""))
    out += '<h2><a href="news/%s.html">%s</a></h2>' % (
        esc(p.get("id", "")), esc(p.get("title", "")))
    out += '<div class="body">%s</div>' % body
    if sources:
        out += '<div class="sources"><h3>Sources</h3><ul>%s</ul></div>' % sources
    out += "</article>"
    return out


def main():
    with open(POSTS_JSON, encoding="utf-8") as f:
        posts = json.load(f).get("posts", [])
    posts = sorted(posts, key=lambda p: p.get("date", ""), reverse=True)

    with open(NEWS_HTML, encoding="utf-8") as f:
        page = f.read()

    start = page.index(OPEN) + len(OPEN)
    end = page.index(FOOTER)
    if end < start:
        sys.exit("news.html structure unexpected: footer before posts div")

    articles = "\n".join(render_article(p) for p in posts)
    new_page = page[:start] + "\n" + articles + "\n</div>" + page[end:]

    with open(NEWS_HTML, "w", encoding="utf-8") as f:
        f.write(new_page)
    print("pre-rendered %d posts into news.html" % len(posts))


if __name__ == "__main__":
    main()
