"""Code-fence-safe Markdown semantic chunker with header breadcrumbs and char offsets."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class ChunkRecord:
    """Structured chunk extracted from a Markdown reference guide."""

    id: str
    doc_slug: str
    topic: str
    category: str
    section_title: str
    content: str
    char_start: int
    char_end: int
    metadata: dict[str, Any] = field(default_factory=dict)


_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def parse_frontmatter(raw: str) -> tuple[dict[str, str], str, int]:
    """Parse lightweight YAML key-value frontmatter and return (meta, body, body_offset)."""
    match = _FRONTMATTER_RE.match(raw)
    if not match:
        return {}, raw, 0
    meta: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            key, val = line.split(":", 1)
            meta[key.strip()] = val.strip().strip('"').strip("'")
    body_offset = match.end()
    return meta, raw[body_offset:], body_offset


def chunk_markdown_document(
    raw_text: str,
    doc_slug: str,
    max_chars: int = 1050,
) -> list[ChunkRecord]:
    """Split a Markdown document along `##` / `###` headings without breaking code blocks."""
    meta, body, base_offset = parse_frontmatter(raw_text)
    topic = meta.get("topic", doc_slug.replace("-", " ").title())
    category = meta.get("category", "Core Patterns")

    lines = body.splitlines(keepends=True)
    sections: list[tuple[str, str, int, int]] = []

    current_heading = "Overview"
    buffer: list[str] = []
    sec_start = base_offset
    cursor = base_offset
    in_fence = False

    for line in lines:
        stripped = line.lstrip()
        if stripped.startswith("```"):
            in_fence = not in_fence

        is_h2_or_h3 = (
            not in_fence
            and (line.startswith("## ") or line.startswith("### "))
        )
        if is_h2_or_h3:
            joined = "".join(buffer).strip()
            if joined:
                sections.append((current_heading, joined, sec_start, cursor))
            current_heading = line.lstrip("#").strip()
            buffer = []
            sec_start = cursor + len(line)
        else:
            if not line.startswith("# "):
                buffer.append(line)
        cursor += len(line)

    tail = "".join(buffer).strip()
    if tail:
        sections.append((current_heading, tail, sec_start, cursor))

    chunks: list[ChunkRecord] = []
    chunk_idx = 0

    for sec_title, sec_body, start_pos, end_pos in sections:
        sub_blocks = _split_preserving_fences(sec_body, max_chars=max_chars)
        local_offset = start_pos
        for sub in sub_blocks:
            chunk_idx += 1
            header_prefix = f"[{topic} > {sec_title}]\n"
            c_start = local_offset
            c_end = min(end_pos, c_start + len(sub))
            local_offset = c_end
            chunks.append(
                ChunkRecord(
                    id=f"{doc_slug}::c{chunk_idx:02d}",
                    doc_slug=doc_slug,
                    topic=topic,
                    category=category,
                    section_title=sec_title,
                    content=f"{header_prefix}{sub.strip()}",
                    char_start=c_start,
                    char_end=c_end,
                    metadata={
                        "difficulty": meta.get("difficulty", "intermediate"),
                        "prerequisites": [
                            p.strip()
                            for p in meta.get("prerequisites", "").split(",")
                            if p.strip()
                        ],
                    },
                )
            )

    return chunks


def _split_preserving_fences(text: str, max_chars: int = 1050) -> list[str]:
    """Split long section text by paragraph boundaries while keeping fenced code atomic."""
    if len(text) <= max_chars:
        return [text]

    blocks: list[str] = []
    current_lines: list[str] = []
    in_fence = False

    for line in text.splitlines(keepends=True):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            current_lines.append(line)
            if not in_fence:
                blocks.append("".join(current_lines))
                current_lines = []
        elif in_fence:
            current_lines.append(line)
        elif line.strip() == "" and current_lines:
            blocks.append("".join(current_lines))
            current_lines = []
        else:
            current_lines.append(line)

    if current_lines:
        blocks.append("".join(current_lines))

    merged: list[str] = []
    acc = ""
    for block in blocks:
        if not acc:
            acc = block
        elif len(acc) + len(block) + 2 <= max_chars:
            acc = f"{acc.rstrip()}\n\n{block.lstrip()}"
        else:
            merged.append(acc)
            acc = block
    if acc:
        merged.append(acc)
    return merged


def load_corpus_directory(corpus_dir: Path) -> list[ChunkRecord]:
    """Read and chunk all `.md` guides in deterministic filename order."""
    all_chunks: list[ChunkRecord] = []
    for path in sorted(corpus_dir.glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        slug = re.sub(r"^\d+_", "", path.stem).replace("_", "-")
        all_chunks.extend(chunk_markdown_document(raw, doc_slug=slug))
    return all_chunks
