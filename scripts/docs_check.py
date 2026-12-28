# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown-it-py==4.0.0"]
# ///

"""Check documentation links, index coverage and required ADR sections."""

import re
from functools import cache
from html.parser import HTMLParser
from pathlib import Path
from typing import cast
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt
from markdown_it.tree import SyntaxTreeNode

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
ADR_DIRECTORY = DOCS / "architecture/decisions"
DOCS_INDEX = DOCS / "README.md"
ADR_INDEX = ADR_DIRECTORY / "README.md"
ADR_TEMPLATE = ADR_DIRECTORY / "0000-template.md"
MARKDOWN = MarkdownIt("commonmark").enable(["table", "strikethrough"])
HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
ADR_SECTIONS = (
    "Status",
    "Date",
    "Context",
    "Decision",
    "Alternatives considered",
    "Consequences",
)


class Document(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []
        self.anchors: set[str] = set()
        self.heading_ids: set[str] = set()
        self.heading_text: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        destination = {"a": "href", "img": "src"}.get(tag)
        target = attributes.get(destination) if destination is not None else None
        if target is not None:
            self.links.append(target)
        anchor = attributes.get("id") or (
            attributes.get("name") if tag == "a" else None
        )
        if anchor:
            self.anchors.add(anchor)
        if tag in HEADINGS:
            self.heading_text = []

    def handle_data(self, data: str) -> None:
        if self.heading_text is not None:
            self.heading_text.append(data)

    def handle_endtag(self, tag: str) -> None:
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
def read_document(path: Path) -> Document:
    document = Document()
    document.feed(MARKDOWN.render(path.read_text(encoding="utf-8")))
    document.close()
    return document


def indexed_files(index: Path) -> set[Path]:
    tree = SyntaxTreeNode(MARKDOWN.parse(index.read_text(encoding="utf-8")))
    files = set()
    for table in (node for node in tree.children if node.type == "table"):
        head, *bodies = table.children
        header = head.children[0]
        columns = [cell.children[0].content for cell in header.children]
        if "Path" not in columns:
            continue

        path_column = columns.index("Path")
        for body in bodies:
            for row in body.children:
                cell = row.children[path_column].children[0]
                for link in (node for node in cell.children if node.type == "link"):
                    url = urlsplit(cast(str, link.attrs["href"]))
                    path = unquote(url.path)
                    if path and not (url.scheme or url.netloc or path.startswith("/")):
                        files.add((index.parent / path).resolve())
    return files


def main() -> int:
    documents = set(DOCS.rglob("*.md"))
    adrs = set(ADR_DIRECTORY.glob("*.md")) - {ADR_INDEX, ADR_TEMPLATE}

    checked = broken = 0
    for source in (ROOT / "README.md", *sorted(documents)):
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
                    reason = "target does not exist"
                elif (
                    fragment
                    and target.is_file()
                    and target.suffix.lower() == ".md"
                    and (fragment not in read_document(target).anchors)
                ):
                    reason = "Markdown anchor does not exist"
                else:
                    checked += 1
                    continue

            broken += 1
            print(f"BROKEN {source.relative_to(ROOT)}: {link} ({reason})")

    print(f"Valid relative links: {checked} | Broken links: {broken}")

    missing_rows = 0
    for index, expected in (
        (DOCS_INDEX, documents - adrs - {DOCS_INDEX}),
        (ADR_INDEX, adrs),
    ):
        unindexed = expected - indexed_files(index)
        missing_rows += len(unindexed)
        for source in sorted(unindexed):
            print(
                f"UNINDEXED {source.relative_to(ROOT)}: add a Path row in {index.relative_to(ROOT)}"
            )
    print(f"Documentation files missing index rows: {missing_rows}")

    invalid_adrs = 0
    for source in sorted(adrs):
        tokens = MARKDOWN.parse(source.read_text(encoding="utf-8"))
        sections = {
            tokens[index + 1].content
            for index, token in enumerate(tokens)
            if token.type == "heading_open" and token.tag == "h2" and token.level == 0
        }
        missing = [section for section in ADR_SECTIONS if section not in sections]
        if missing:
            invalid_adrs += 1
            print(
                f"ADR {source.relative_to(ROOT)}: missing sections: {', '.join(missing)}"
            )

    print(
        f"ADR files checked: {len(adrs)} | ADRs missing required sections: {invalid_adrs}"
    )
    return int(broken > 0 or missing_rows > 0 or invalid_adrs > 0)


if __name__ == "__main__":
    raise SystemExit(main())
