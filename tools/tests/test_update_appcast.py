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


class RebuildFeeds(unittest.TestCase):
    def test_browser(self):
        feed = FIXTURES / "browser-appcast.xml"
        self.assertEqual(rebuild(feed, "Oriv"), feed.read_text())

    def test_pulse(self):
        feed = FIXTURES / "pulse-appcast.xml"
        self.assertEqual(rebuild(feed, "Oriv Pulse"), feed.read_text())


if __name__ == "__main__":
    unittest.main()
