#!/usr/bin/env python3
"""Maintain an Oriv app's Sparkle appcast, and read release notes from its changelog.

Add or replace a release (newest first):
  update-appcast.py --appcast ../oriv.dev/site/pulse/appcast.xml --app-name "Oriv Pulse" \
      --link https://oriv.dev/pulse/ --version 1.1.0 --build 3 \
      --url <dmg url> --signature 'sparkle:edSignature="…" length="…"' \
      --notes-from docs/CHANGELOG.md --notes-base <URL the changelog's relative links resolve against> \
      --history <release page url>
--notes-from puts the version's changelog section in the feed as HTML, so the update window shows
it directly; --history becomes Sparkle's full release notes link. Older feed entries used
--notes <release page url>, which makes the update window load that page instead.
Print one version's changelog section, for GitHub release notes:
  update-appcast.py --changelog docs/CHANGELOG.md --version 1.1.0

--app-name, --link and --description only matter when the feed file doesn't exist yet; the item
title is always "<app name> <version>".
"""
import argparse
import email.utils
import html
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urljoin

SPARKLE = "http://www.andymatuschak.org/xml-namespaces/sparkle"
ET.register_namespace("sparkle", SPARKLE)
MINIMUM_SYSTEM = "26.0"


def sparkle(tag: str) -> str:
    return f"{{{SPARKLE}}}{tag}"


# Sparkle shows the notes in a small web view; this keeps them in the system font, in both
# appearances, without the browser's default margins.
NOTES_STYLE = ("<style>:root{color-scheme:light dark}body{font:13px -apple-system,sans-serif;margin:0 4px}"
               "ul{padding-left:18px;margin:6px 0}li{margin:4px 0}p{margin:6px 0}"
               "code{font:12px ui-monospace,monospace}</style>")


def changelog_section(path: str, version: str) -> str:
    text = Path(path).read_text()
    match = re.search(rf"^## {re.escape(version)}(?=[ \t]|$).*?\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    if not match or not match.group(1).strip():
        sys.exit(f"No changelog section for {version} in {path}")
    return match.group(1).strip()


def inline(text: str, base: str) -> str:
    """Escape text and turn `code`, **bold** and [links](url) into HTML."""
    parts = re.split(r"(`[^`]+`)", text)
    out = []
    for part in parts:
        if part.startswith("`") and part.endswith("`") and len(part) > 1:
            out.append(f"<code>{html.escape(part[1:-1])}</code>")
            continue
        part = html.escape(part, quote=False)
        part = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", part)

        def link(match):
            url = urljoin(base, html.unescape(match.group(2))) if base else html.unescape(match.group(2))
            if not url.startswith(("https://", "mailto:")):
                return match.group(1)
            return f'<a href="{html.escape(url)}">{match.group(1)}</a>'
        out.append(re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, part))
    return "".join(out)


def notes_html(markdown: str, base: str = "") -> str:
    """Changelog Markdown (paragraphs and nested "- " lists) as HTML for Sparkle's update window."""
    out, depths, paragraph = [], [], []

    def close_paragraph():
        if paragraph:
            out.append(f"<p>{inline(' '.join(paragraph), base)}</p>")
            paragraph.clear()

    def close_lists(to: int):
        while len(depths) > to:
            depths.pop()
            out.append("</li></ul>")

    for line in markdown.splitlines():
        if not line.strip():
            close_paragraph()
            continue
        bullet = re.match(r"^(\s*)[-*] (.*)$", line)
        if bullet:
            close_paragraph()
            indent, text = len(bullet.group(1)), bullet.group(2)
            if depths and indent > depths[-1]:
                depths.append(indent)
                out.append("<ul><li>")
            else:
                while depths and indent < depths[-1]:
                    depths.pop()
                    out.append("</li></ul>")
                if depths:
                    out.append("</li><li>")
                else:
                    depths.append(indent)
                    out.append("<ul><li>")
            out.append(inline(text, base))
        elif depths and line.startswith(" "):
            out.append(" " + inline(line.strip(), base))
        else:
            close_lists(0)
            paragraph.append(line.strip())
    close_paragraph()
    close_lists(0)
    return NOTES_STYLE + "".join(out)


def empty_feed(args) -> ET.ElementTree:
    rss = ET.Element("rss", {"version": "2.0"})
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = args.app_name
    ET.SubElement(channel, "link").text = args.link
    ET.SubElement(channel, "description").text = args.description or f"Updates for {args.app_name}."
    ET.SubElement(channel, "language").text = "en"
    return ET.ElementTree(rss)


def update(args) -> None:
    match = re.fullmatch(r'\s*sparkle:edSignature="([^"]+)"\s+(?:sparkle:)?length="(\d+)"\s*', args.signature)
    if not match:
        sys.exit('--signature must be sign_update output: sparkle:edSignature="…" length="…"')
    signature, length = match.groups()
    if not re.fullmatch(r"\d+(\.\d+){1,2}", args.version) or not args.build.isdigit():
        sys.exit("--version must look like 1.2.3 and --build must be a number")
    for name in ("url", "notes", "history", "notes_base"):
        value = getattr(args, name)
        if value and not value.startswith("https://"):
            sys.exit(f"--{name.replace('_', '-')} must be an https URL")
    if args.notes and args.notes_from:
        sys.exit("Use --notes (a page) or --notes-from (a changelog), not both: Sparkle would show only the page.")
    path = Path(args.appcast)
    tree = ET.parse(path) if path.exists() else empty_feed(args)
    channel = tree.getroot().find("channel")
    for item in channel.findall("item"):
        if item.findtext(sparkle("version")) == args.build:
            channel.remove(item)
        elif int(item.findtext(sparkle("version")) or 0) > int(args.build):
            sys.exit(f"The appcast already has a newer build than {args.build}")
    item = ET.Element("item")
    ET.SubElement(item, "title").text = f"{args.app_name} {args.version}"
    ET.SubElement(item, "pubDate").text = args.date or email.utils.formatdate(usegmt=True)
    ET.SubElement(item, sparkle("version")).text = args.build
    ET.SubElement(item, sparkle("shortVersionString")).text = args.version
    ET.SubElement(item, sparkle("minimumSystemVersion")).text = MINIMUM_SYSTEM
    if args.notes:
        ET.SubElement(item, sparkle("releaseNotesLink")).text = args.notes
    if args.history:
        ET.SubElement(item, sparkle("fullReleaseNotesLink")).text = args.history
    if args.notes_from:
        ET.SubElement(item, "description").text = notes_html(changelog_section(args.notes_from, args.version),
                                                             args.notes_base or "")
    ET.SubElement(item, "enclosure", {
        "url": args.url, "length": length, "type": "application/octet-stream",
        sparkle("edSignature"): signature,
    })
    first = next((index for index, child in enumerate(channel) if child.tag == "item"), len(channel))
    channel.insert(first, item)
    ET.indent(tree, space="  ")
    tree.write(path, encoding="utf-8", xml_declaration=True)
    with path.open("a") as handle:
        handle.write("\n")


def changelog(args) -> None:
    print(changelog_section(args.changelog, args.version))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--appcast")
    parser.add_argument("--changelog")
    parser.add_argument("--app-name")
    parser.add_argument("--link")
    parser.add_argument("--description")
    parser.add_argument("--version", required=True)
    parser.add_argument("--build")
    parser.add_argument("--url")
    parser.add_argument("--notes")
    parser.add_argument("--notes-from")
    parser.add_argument("--notes-base")
    parser.add_argument("--history")
    parser.add_argument("--signature")
    parser.add_argument("--date", help=argparse.SUPPRESS)  # fixed pubDate, for tests
    args = parser.parse_args()
    if args.changelog:
        changelog(args)
    elif args.appcast and args.app_name and args.link and args.build and args.url and args.signature:
        update(args)
    else:
        parser.error("use --changelog, or --appcast with --app-name, --link, --build, --url and --signature")


if __name__ == "__main__":
    main()
