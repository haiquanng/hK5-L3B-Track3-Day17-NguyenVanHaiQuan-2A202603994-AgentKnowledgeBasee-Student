"""Part 2a — Chunking.

Two strategies so you can *measure* the difference in the benchmark:

  fixed    - sliding window of N characters (the naive baseline, provided)
  heading  - one chunk per markdown section, prefixed with a breadcrumb
             "Page title > H2 > H3" so a chunk still makes sense out of context (you write it)

Every chunk is a dict:
    {"id": "graph-nexus-features-pdf-export#3", "slug": ..., "title": ..., "section": ...,
     "breadcrumb": "PDF Export > Dependencies", "text": "PDF Export > Dependencies\n\nNone. ..."}
"""
from __future__ import annotations

import re

from .crawl import load_pages

_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
_FENCE = re.compile(r"^```")


def _fence_after(line: str, active: str | None) -> str | None:
    if active:
        closing = r"[ \t]{0,3}" + re.escape(active[0]) + "{" + str(len(active)) + r",}[ \t]*"
        return None if re.fullmatch(closing, line) else active
    marker = re.match(r"^[ \t]{0,3}(`{3,}|~{3,})", line)
    return marker.group(1) if marker else None


def _plain_pieces(text: str, limit: int) -> list[str]:
    pieces = []
    while len(text) > limit:
        cut = max(text.rfind("\n", 0, limit + 1), text.rfind(" ", 0, limit + 1))
        cut = cut if cut > 0 else limit
        pieces.append(text[:cut].strip())
        text = text[cut:].lstrip()
    if text:
        pieces.append(text)
    return pieces


def fixed_chunks(page: dict, size: int = 1200, overlap: int = 200) -> list[dict]:
    """Naive baseline: cut the page body every `size` characters with `overlap`."""
    body = page["markdown"]
    out, start, i = [], 0, 0
    while start < len(body):
        text = body[start:start + size]
        out.append(_chunk(page, i, page["title"], text))
        i += 1
        start += size - overlap
    return out


def heading_chunks(page: dict, max_chars: int = 2000) -> list[dict]:
    """One chunk per section, text prefixed with its breadcrumb.

    Rules:
      * A heading line (`## Foo`) starts a new section. Lines inside ``` code fences are
        never headings (code comments often start with '#').
      * The breadcrumb is the page title followed by the *current* H2/H3/... path, e.g.
        "Combos > Arrangements > Lens". The H1 is the page title, do not repeat it.
      * Skip sections whose body (without the breadcrumb) is empty.
      * If a section is longer than `max_chars`, split it on blank lines into pieces of at
        most ~max_chars, each piece keeping the same breadcrumb.
      * Chunk text = breadcrumb + "\\n\\n" + body. Use _chunk() to build the dict.
    """
    if max_chars <= 0:
        raise ValueError("max_chars must be positive")
    out, path, section = [], [], []
    fence = None

    def flush():
        breadcrumb = " > ".join([page["title"]] + [name for _, name in path])
        # Paragraphs are atomic; a fenced block stays atomic even if it exceeds the limit.
        blocks, block, active_fence = [], [], None
        for line in section:
            before = active_fence
            active_fence = _fence_after(line, active_fence)
            if before is None and active_fence is not None and block:
                blocks.extend(_plain_pieces("\n".join(block).strip(), max_chars))
                block = []
            if before is not None and active_fence is None:
                block.append(line)
                blocks.append("\n".join(block).strip())
                block = []
                continue
            if not line.strip() and active_fence is None:
                if block:
                    blocks.extend(_plain_pieces("\n".join(block).strip(), max_chars))
                    block = []
            else:
                block.append(line)
        if block:
            text = "\n".join(block).strip()
            blocks.extend([text] if active_fence else _plain_pieces(text, max_chars))
        body = ""
        for block_text in blocks:
            if body and len(body) + len(block_text) + 2 > max_chars:
                out.append(_chunk(page, len(out), breadcrumb, breadcrumb + "\n\n" + body))
                body = ""
            body = body + "\n\n" + block_text if body else block_text
        if body:
            out.append(_chunk(page, len(out), breadcrumb, breadcrumb + "\n\n" + body))

    for line in page["markdown"].splitlines():
        before = fence
        fence = _fence_after(line, fence)
        if before is not None or fence is not None:
            section.append(line)
            continue
        heading = _HEADING.match(line) if fence is None else None
        if heading:
            flush()
            section = []
            level, title = len(heading.group(1)), heading.group(2).strip()
            path = [(n, name) for n, name in path if n < level]
            if level > 1:
                path.append((level, title))
        else:
            section.append(line)
    flush()
    return out


def _chunk(page: dict, i: int, breadcrumb: str, text: str) -> dict:
    return {"id": f"{page['slug']}#{i}", "slug": page["slug"], "title": page["title"],
            "section": page.get("section", ""), "breadcrumb": breadcrumb, "text": text}


def build_chunks(strategy: str = "heading", pages: list[dict] | None = None) -> list[dict]:
    pages = pages if pages is not None else load_pages()
    fn = heading_chunks if strategy == "heading" else fixed_chunks
    return [c for p in pages for c in fn(p)]


if __name__ == "__main__":
    for strategy in ("fixed", "heading"):
        chunks = build_chunks(strategy)
        sizes = sorted(len(c["text"]) for c in chunks)
        print(f"{strategy:8s} {len(chunks):5d} chunks, median {sizes[len(sizes) // 2]} chars, max {sizes[-1]}")
    sample = [c for c in build_chunks("heading") if c["slug"].endswith("pdf-export")][:3]
    for c in sample:
        print("\n---", c["id"], "|", c["breadcrumb"], "\n", c["text"][:300])
