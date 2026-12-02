"""Separate actionable links from speech without another model or network call."""

import re


_HOST = r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:[a-z]{2,63}|xn--[a-z0-9-]+)"
_LINK = re.compile(
    r"(?:[a-z][a-z0-9+.-]{1,30}://|mailto:|tel:|sms:|geo:|www\.)[^\s<>\"“”]+"
    r"|(?<![\w@/])[\w.+-]+@" + _HOST +
    r"|(?<![\w@/])" + _HOST + r"(?::\d{1,5})?(?:[/?#][^\s<>\"“”]*)?",
    re.I,
)
_FILE_EXTENSIONS = {"pdf", "jpg", "jpeg", "png", "gif", "webp", "ogg", "mp3", "mp4", "docx", "xlsx", "json", "txt", "md"}


def separate(text):
    """Return spoken information and an ordered, deduplicated text companion.

    Keep URL bytes (including queries and fragments) exactly as generated.
    Sentence punctuation and Markdown wrappers are presentation, not URL data.
    The complete original response remains the caller's text-only fallback.
    """
    speech, remainder, links, seen, previous = [], [], [], set(), 0
    for match in _LINK.finditer(text):
        start, end = match.span()
        url = match.group().rstrip(".,;!…")
        for opening, closing in (("(", ")"), ("[", "]"), ("{", "}")):
            while url.endswith(closing) and url.count(closing) > url.count(opening):
                url = url[:-1]
        # Bare file names and version numbers are not addresses.
        if not url or ":" not in url and "/" not in url and "@" not in url and url.rsplit(".", 1)[-1].lower() in _FILE_EXTENSIONS:
            continue
        end = start + len(url)
        label = ""
        markdown = re.search(r"\[([^\]\n]{1,200})\]\($", text[:start])
        if markdown and text[end:end + 1] == ")":
            start, end, label = markdown.start(), end + 1, markdown.group(1)
        elif text[start - 1:start] == "<" and text[end:end + 1] == ">":
            start, end = start - 1, end + 1
        speech.extend((text[previous:start], label or "el enlace que te envío por texto"))
        remainder.append(text[previous:start])
        if url not in seen:
            links.append((label + ":\n" if label else "") + url)
            seen.add(url)
        previous = end
    if not links:
        return text, ""
    speech.append(text[previous:])
    remainder.append(text[previous:])
    # A link-only reply should not reserve or synthesize a meaningless voice note.
    spoken = "".join(speech).strip() if re.search(r"\w", "".join(remainder)) else ""
    return spoken, ("Enlace:\n" if len(links) == 1 else "Enlaces:\n") + "\n\n".join(links)
