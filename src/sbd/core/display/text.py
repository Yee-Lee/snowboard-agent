"""Grapheme-safe text sanitization, capping, and line wrapping for M7 Display."""

from __future__ import annotations

import unicodedata
from typing import Iterable


MAX_TRANSCRIPT_CLUSTERS = 512

# Punctuation that must not start a wrapped line (display_spec.md §7.3).
LINE_START_FORBIDDEN = frozenset(
    "。！？，、；：.,!?;:」』）》】）…—"
)


def _is_regional_indicator(codepoint: int) -> bool:
    return 0x1F1E6 <= codepoint <= 0x1F1FF


def _is_variation_selector(codepoint: int) -> bool:
    return (0xFE00 <= codepoint <= 0xFE0F) or (0xE0100 <= codepoint <= 0xE01EF)


def _is_extending(char: str) -> bool:
    code = ord(char)
    if _is_variation_selector(code) or code == 0x200D:
        return True
    if 0x1F3FB <= code <= 0x1F3FF:  # Emoji skin tone modifiers
        return True
    return unicodedata.category(char) in {"Mn", "Mc", "Me"}


def split_graphemes(text: str) -> list[str]:
    """Split text into visible grapheme clusters without breaking combining marks."""
    if not text:
        return []
    clusters: list[str] = []
    index = 0
    length = len(text)
    while index < length:
        char = text[index]
        # Keep CRLF as one cluster
        if char == "\r" and index + 1 < length and text[index + 1] == "\n":
            clusters.append("\r\n")
            index += 2
            continue
        start = index
        index += 1
        # Regional indicator pair
        if _is_regional_indicator(ord(char)) and index < length and _is_regional_indicator(ord(text[index])):
            index += 1
        # Attach extending marks, variation selectors, and ZWJ sequences
        while index < length:
            nxt = text[index]
            if nxt == "\u200d":
                index += 1
                if index < length:
                    index += 1
                continue
            if _is_extending(nxt):
                index += 1
                continue
            break
        clusters.append(text[start:index])
    return clusters


def sanitize_display_text(text: str | None) -> str:
    """Normalize and strip unsafe control characters; return empty if blank."""
    if type(text) is not str:
        return ""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    cleaned_chars: list[str] = []
    for char in normalized:
        if char == "\n":
            cleaned_chars.append(char)
            continue
        if char == "\t":
            cleaned_chars.append(" ")
            continue
        cat = unicodedata.category(char)
        if cat == "Cc" or char == "\x00":
            continue
        cleaned_chars.append(char)
    result = "".join(cleaned_chars).strip()
    return result


def cap_transcript_entries(
    entries: Iterable[tuple[str, str]],
    *,
    max_clusters: int = MAX_TRANSCRIPT_CLUSTERS,
) -> list[tuple[str, str]]:
    """Keep only the most recent max_clusters visible grapheme clusters."""
    tokenized: list[tuple[str, list[str]]] = []
    total = 0
    for role, text in entries:
        clusters = split_graphemes(text)
        if not clusters:
            continue
        tokenized.append((role, clusters))
        total += len(clusters)

    if total <= max_clusters:
        return [(role, "".join(clusters)) for role, clusters in tokenized]

    excess = total - max_clusters
    trimmed: list[tuple[str, str]] = []
    for role, clusters in tokenized:
        if excess >= len(clusters):
            excess -= len(clusters)
            continue
        if excess > 0:
            clusters = clusters[excess:]
            excess = 0
        if clusters:
            trimmed.append((role, "".join(clusters)))
    return trimmed


def wrap_clusters_kinsoku(
    clusters: list[str],
    measure_width,
    max_width: int,
) -> list[str]:
    """Wrap grapheme clusters by actual pixel width without leading closing punctuation."""
    lines: list[str] = []
    current: list[str] = []

    for cluster in clusters:
        if cluster in {"\n", "\r\n"}:
            lines.append("".join(current))
            current = []
            continue

        candidate = "".join(current) + cluster
        if not current or measure_width(candidate) <= max_width:
            current.append(cluster)
            continue

        # Overflowed line width: avoid starting the new line with forbidden punctuation.
        if cluster in LINE_START_FORBIDDEN and len(current) >= 2:
            pulled = current.pop()
            next_line = [pulled, cluster]
            if measure_width("".join(next_line)) <= max_width:
                lines.append("".join(current))
                current = next_line
                continue
            current.append(pulled)

        lines.append("".join(current))
        current = [cluster]

    if current or not lines:
        lines.append("".join(current))
    return lines


__all__ = [
    "LINE_START_FORBIDDEN",
    "MAX_TRANSCRIPT_CLUSTERS",
    "cap_transcript_entries",
    "sanitize_display_text",
    "split_graphemes",
    "wrap_clusters_kinsoku",
]
