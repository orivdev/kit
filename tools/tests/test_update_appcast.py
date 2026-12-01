"""Rebuilding each app's live feed, oldest release first, must reproduce it byte for byte."""
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"
SPARKLE = "{http://www.andymatuschak.org/xml-namespaces/sparkle}"


def rebuild(feed: Path, app_name: str) -> str:
    channel = ET.parse(feed).getroot().find("channel")
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "appcast.xml"
        for item in reversed(channel.findall("item")):
            enclosure = item.find("enclosure")
            arguments = [
                sys.executable, "-I", str(TOOLS / "update-appcast.py"), "--appcast", str(out),
                "--app-name", app_name, "--link", channel.findtext("link"),
                "--description", channel.findtext("description"),
                "--version", item.findtext(f"{SPARKLE}shortVersionString"),
                "--build", item.findtext(f"{SPARKLE}version"),
                "--url", enclosure.get("url"), "--date", item.findtext("pubDate"),
                "--signature", f'sparkle:edSignature="{enclosure.get(SPARKLE + "edSignature")}" length="{enclosure.get("length")}"',
            ]
            notes = item.findtext(f"{SPARKLE}releaseNotesLink")
            if notes:
                arguments += ["--notes", notes]
            subprocess.run(arguments, check=True)
        return out.read_text()


class ReleaseNotes(unittest.TestCase):
    CHANGELOG = """# Changelog

## 1.1.0 (2026-12-02)

Intro with `code` & <tags>.

- **Bold.** See [privacy](../privacy.md#a) and [site](https://oriv.dev/).
- **Fixes:**
  - One.
  - Two,
    wrapped.
- Last, [not a link](http://insecure.example/).

## 1.0.1 (2026-11-30)

- Older.
"""

    def add(self, folder, *extra):
        out, changelog = Path(folder) / "appcast.xml", Path(folder) / "CHANGELOG.md"
        changelog.write_text(self.CHANGELOG)
        return out, subprocess.run([
            sys.executable, "-I", str(TOOLS / "update-appcast.py"), "--appcast", str(out), "--app-name", "Oriv Test",
            "--link", "https://oriv.dev/test/", "--version", "1.1.0", "--build", "3",
            "--url", "https://example.invalid/a.dmg", "--signature", 'sparkle:edSignature="c2ln" length="10"',
            "--date", "Wed, 02 Dec 2026 10:00:00 GMT", *[str(changelog) if a == "{changelog}" else a for a in extra],
        ], capture_output=True, text=True)

    def test_embeds_the_changelog_section_as_html(self):
        with tempfile.TemporaryDirectory() as folder:
            out, result = self.add(folder, "--notes-from", "{changelog}",
                                   "--notes-base", "https://github.com/orivdev/test/blob/v1.1.0/docs/releases/",
                                   "--history", "https://github.com/orivdev/test/releases/tag/v1.1.0")
            self.assertEqual(result.returncode, 0, result.stderr)
            item = ET.parse(out).getroot().find("channel/item")
            self.assertIsNone(item.find(f"{SPARKLE}releaseNotesLink"))
            self.assertEqual(item.findtext(f"{SPARKLE}fullReleaseNotesLink"),
                             "https://github.com/orivdev/test/releases/tag/v1.1.0")
            notes = item.findtext("description")
            body = notes[notes.index("</style>") + len("</style>"):]
            self.assertEqual(body,
                "<p>Intro with <code>code</code> &amp; &lt;tags&gt;.</p>"
                "<ul><li><strong>Bold.</strong> See "
                '<a href="https://github.com/orivdev/test/blob/v1.1.0/docs/privacy.md#a">privacy</a> and '
                '<a href="https://oriv.dev/">site</a>.</li>'
                "<li><strong>Fixes:</strong><ul><li>One.</li><li>Two, wrapped.</li></ul></li>"
                "<li>Last, not a link.</li></ul>")
            self.assertNotIn("Older", notes)

    def test_refuses_a_missing_section(self):
        with tempfile.TemporaryDirectory() as folder:
            _, result = self.add(folder, "--notes-from", "{changelog}", "--version", "1.2.0")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("No changelog section for 1.2.0", result.stderr)

    def test_refuses_a_page_and_a_changelog_together(self):
        with tempfile.TemporaryDirectory() as folder:
            _, result = self.add(folder, "--notes-from", "{changelog}", "--notes", "https://example.invalid/notes")
            self.assertIn("not both", result.stderr)


class RebuildFeeds(unittest.TestCase):
    def test_browser(self):
        feed = FIXTURES / "browser-appcast.xml"
        self.assertEqual(rebuild(feed, "Oriv"), feed.read_text())

    def test_pulse(self):
        feed = FIXTURES / "pulse-appcast.xml"
        self.assertEqual(rebuild(feed, "Oriv Pulse"), feed.read_text())


if __name__ == "__main__":
    unittest.main()
