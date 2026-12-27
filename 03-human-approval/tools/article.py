"""A tool that fetches a web page and returns its readable text."""

from html.parser import HTMLParser

import httpx
from langchain.tools import tool

MAX_CHARS = 12_000  # text handed to the model
MAX_HTML_CHARS = 2_000_000  # HTML parsed, so a huge page can't stall the run
SKIPPED_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "header", "form"}


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self.parts: list[str] = []
        self._skip_depth = 0
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in SKIPPED_TAGS:
            self._skip_depth += 1
        elif tag == "title":
            self._in_title = True

    def handle_endtag(self, tag: str) -> None:
        if tag in SKIPPED_TAGS and self._skip_depth:
            self._skip_depth -= 1
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        text = data.strip()
        if not text:
            return
        if self._in_title:
            self.title += text
        elif not self._skip_depth:
            self.parts.append(text)


@tool(parse_docstring=True)
async def read_article(url: str) -> str:
    """Fetch a web page, such as a blog post or release notes, and return its title and text.

    Args:
        url: The full URL of the page, starting with http:// or https://.
    """
    if not url.startswith(("http://", "https://")):
        return f"Could not read {url}: only http:// and https:// links are supported."
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=20.0) as client:
            response = await client.get(url, headers={"User-Agent": "launch-posts-agent"})
    except httpx.HTTPError as error:
        return f"Could not read {url}: {error.__class__.__name__}."
    if response.status_code >= 400:
        return f"Could not read {url}: the site answered with HTTP {response.status_code}."
    content_type = response.headers.get("content-type", "text/html")
    if not content_type.startswith(("text/", "application/xhtml")):
        return f"Could not read {url}: it isn't a web page ({content_type})."

    parser = _TextExtractor()
    parser.feed(response.text[:MAX_HTML_CHARS])
    text = "\n".join(parser.parts)[:MAX_CHARS]
    return f"Title: {parser.title or 'unknown'}\nURL: {response.url}\n\n{text}"
