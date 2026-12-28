# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown-it-py==4.0.0"]
# ///

"""Check documentation links, Markdown anchors and required ADR sections."""

import re
from functools import cache
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
ADR_DIRECTORY = DOCS / "architecture/decisions"
INDEXES = (DOCS / "README.md", ADR_DIRECTORY / "README.md")
PLANNED_ROW = re.compile(r"\| *\[`([^`\n]+)`\]\([^)\n]+\) *\| *Planned *\| *$", re.MULTILINE)
MARKDOWN = MarkdownIt("commonmark").enable(["table", "strikethrough"])
HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
ADR_SECTIONS = ("Status", "Date", "Context", "Decision", "Alternatives considered", "Consequences")


class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.anchors = set()
        self.heading_ids = set()
        self.heading_text = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        destination = {"a": "href", "img": "src"}.get(tag)
        if destination in attrs and attrs[destination] is not None:
            self.links.append(attrs[destination])
        anchor = attrs.get("id") or (attrs.get("name") if tag == "a" else None)
        if anchor:
            self.anchors.add(anchor)
        if tag in HEADINGS:
            self.heading_text = []

    def handle_data(self, data):
        if self.heading_text is not None:
            self.heading_text.append(data)

    def handle_endtag(self, tag):
        if tag not in HEADINGS or self.heading_text is None:
            return
        title = "".join(self.heading_text).strip().lower()
        base = re.sub(r"[^\w -]", "", title).replace(" ", "-")
        slug = base
        suffix = 1
        while slug in self.heading_ids:
            slug = f"{base}-{suffix}"
            suffix += 1
        self.heading_ids.add(slug)
        self.anchors.add(slug)
        self.heading_text = None


@cache
def read_document(path):
    document = Document()
    document.feed(MARKDOWN.render(path.read_text(encoding="utf-8")))
    document.close()
    return document


def main():
    planned = {
        (index.parent / match[1]).resolve()
        for index in INDEXES
        for match in PLANNED_ROW.finditer(index.read_text(encoding="utf-8"))
    }
    pending = set()
    checked = broken = 0
    for source in (ROOT / "README.md", *sorted(DOCS.rglob("*.md"))):
        for link in read_document(source).links:
            url = urlsplit(link)
            if url.scheme:
                continue

            path = unquote(url.path)
            if url.netloc or path.startswith("/"):
                reason = "use a relative path instead of a leading slash"
            else:
                target = (source.parent / path).resolve() if path else source
                fragment = unquote(url.fragment)
                if not target.is_relative_to(ROOT):
                    reason = "target is outside the repository"
                elif not target.exists():
                    if target in planned:
                        pending.add(target)
                        continue
                    reason = "target does not exist"
                elif fragment and target.is_file() and target.suffix.lower() == ".md" and (
                    fragment not in read_document(target).anchors
                ):
                    reason = "Markdown anchor does not exist"
                else:
                    checked += 1
                    continue

            broken += 1
            print(f"BROKEN {source.relative_to(ROOT)}: {link} ({reason})")

    for target in sorted(pending):
        print(f"PENDING {target.relative_to(ROOT)}")
    print(f"Valid relative links: {checked} | Pending files: {len(pending)} | Broken links: {broken}")

    adr_count = invalid_adrs = 0
    for source in sorted(ADR_DIRECTORY.glob("*.md")):
        if source.name in {"README.md", "0000-template.md"}:
            continue
        adr_count += 1
        tokens = MARKDOWN.parse(source.read_text(encoding="utf-8"))
        sections = {
            tokens[index + 1].content
            for index, token in enumerate(tokens)
            if token.type == "heading_open" and token.tag == "h2" and token.level == 0
        }
        missing = [section for section in ADR_SECTIONS if section not in sections]
        if missing:
            invalid_adrs += 1
            print(f"ADR {source.relative_to(ROOT)}: missing sections: {', '.join(missing)}")

    print(f"ADR files checked: {adr_count} | ADRs missing required sections: {invalid_adrs}")
    return int(broken > 0 or invalid_adrs > 0)


if __name__ == "__main__":
    raise SystemExit(main())
