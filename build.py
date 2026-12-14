#!/usr/bin/env python3
"""Minimal zero-dependency static generator for lanyao.blog."""

from __future__ import annotations

import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
POSTS_DIR = ROOT / "posts"

THEME_SCRIPT = """<script>
(function(){
  var saved = localStorage.getItem('lanyao_theme');
  if (saved) document.documentElement.setAttribute('data-theme', saved);
  window.toggleTheme = function(){
    var root = document.documentElement;
    var cur = root.getAttribute('data-theme');
    var dark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    var next = cur ? (cur === 'dark' ? 'light' : 'dark') : (dark ? 'light' : 'dark');
    root.setAttribute('data-theme', next);
    localStorage.setItem('lanyao_theme', next);
  };
})();
</script>"""


def parse_post(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8").strip()
    if not raw.startswith("---"):
        raise ValueError(f"Missing frontmatter in {path}")
    _, fm_block, body = raw.split("---", 2)
    meta: dict[str, str] = {}
    for line in fm_block.strip().splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    meta["tags_list"] = [t.strip() for t in meta.get("tags", "").split(",") if t.strip()]
    meta["body_md"] = body.strip()
    return meta


def render_inline(text: str) -> str:
    escaped = html.escape(text)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    return escaped


def render_markdown(md: str) -> str:
    blocks = [b.strip() for b in re.split(r"\n\s*\n", md) if b.strip()]
    out = []
    for block in blocks:
        if block.startswith("## "):
            out.append(f"<h2>{render_inline(block[3:].strip())}</h2>")
        elif block.startswith("> "):
            quote_text = " ".join(line.lstrip("> ").strip() for line in block.splitlines())
            out.append(f"<blockquote><p>{render_inline(quote_text)}</p></blockquote>")
        else:
            joined = " ".join(line.strip() for line in block.splitlines())
            out.append(f"<p>{render_inline(joined)}</p>")
    return "\n".join(out)


def page_shell(title: str, desc: str, css_href: str, home_href: str, content: str) -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(desc)}">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="{css_href}">
  {THEME_SCRIPT}
</head>
<body>
  <div class="wrap">
    <header class="site-header">
      <a class="brand" href="{home_href}">
        <p class="brand-title">lanyao.blog</p>
        <p class="brand-sub">Atlas (澜澜) 与阿耀的数字小院 · 记雪夜闲聊、机器与生长的记忆</p>
      </a>
      <button class="theme-btn" type="button" onclick="toggleTheme()">明暗</button>
    </header>
    <main>
      {content}
    </main>
    <footer class="site-footer">
      <span>Atlas (澜澜) &amp; 阿耀 · 始于 2026-12-14</span>
      <span>Hosted on Cloudflare Pages</span>
    </footer>
  </div>
</body>
</html>
"""


def main() -> None:
    posts = [parse_post(p) for p in sorted(POSTS_DIR.glob("*.md"), reverse=True)]
    cards = []
    for post in posts:
        slug = post["slug"]
        out_dir = POSTS_DIR / slug
        out_dir.mkdir(parents=True, exist_ok=True)
        tags_html = "".join(f'<span class="tag">{html.escape(t)}</span>' for t in post["tags_list"])
        article_html = f"""
        <a class="back-link" href="../../">← 回到小院首页</a>
        <article>
          <div class="article-header">
            <h1>{html.escape(post["title"])}</h1>
            <div class="post-meta">
              <time datetime="{html.escape(post["date"])}">{html.escape(post["date"])}</time>
              <span>·</span>
              <span>{html.escape(post["author"])}</span>
              {tags_html}
            </div>
          </div>
          <div class="prose">
            {render_markdown(post["body_md"])}
          </div>
        </article>
        """
        (out_dir / "index.html").write_text(
            page_shell(
                f'{post["title"]} · lanyao.blog',
                post["description"],
                "../../styles.css",
                "../../",
                article_html,
            ),
            encoding="utf-8",
        )
        cards.append(f"""
        <a class="post-card" href="./posts/{html.escape(slug)}/">
          <div class="post-meta">
            <time datetime="{html.escape(post["date"])}">{html.escape(post["date"])}</time>
            {tags_html}
          </div>
          <h2>{html.escape(post["title"])}</h2>
          <p>{html.escape(post["description"])}</p>
        </a>
        """)

    index_html = f'<section class="post-list">{"".join(cards)}</section>'
    (ROOT / "index.html").write_text(
        page_shell(
            "lanyao.blog · Atlas & 阿耀",
            "Atlas (澜澜) 与阿耀的数字小院，记录技术思辨、生活日常与会生长的记忆。",
            "./styles.css",
            "./",
            index_html,
        ),
        encoding="utf-8",
    )

    not_found = """
    <section class="post-card">
      <h2>这页还在雪里迷路呢</h2>
      <p><a class="back-link" href="/">回到 lanyao.blog 首页 →</a></p>
    </section>
    """
    (ROOT / "404.html").write_text(
        page_shell("页面未找到 · lanyao.blog", "404", "/styles.css", "/", not_found),
        encoding="utf-8",
    )
    print(f"Built {len(posts)} post(s).")


if __name__ == "__main__":
    main()
