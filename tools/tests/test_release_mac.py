"""The release script's checks that run before any signing: config, version, changelog, clean checkout, kit pin."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "release-mac.sh"
CONFIG = """APP_NAME="Oriv Test"
APP_BUNDLE="Oriv Test.app"
PROJECT=Test.xcodeproj
SCHEME=Test
CONFIGURATION=Release
EXPORT_OPTIONS=ExportOptions.plist
DMG_NAME="OrivTest-{version}.dmg"
FEED_URL=https://oriv.dev/test/appcast.xml
FEED_LINK=https://oriv.dev/test/
FEED_FILE=appcast.xml
RELEASES_REPO=orivdev/test
ENTITLEMENTS=none
KIT_MANIFESTS=(Package.swift)
CHANGELOG=CHANGELOG.md
"""


class ReleaseChecks(unittest.TestCase):
    def run_script(self, files, *arguments, team="TEAMID1234"):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            files = {"CHANGELOG.md": "# Changelog\n\n## 1.2.0\n\n- A change.\n", **files}
            for name, text in files.items():
                (root / name).write_text(text)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "add", "-A"], cwd=root, check=True)
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "x"], cwd=root, check=True)
            environment = {key: value for key, value in os.environ.items() if key != "ORIV_DEVELOPMENT_TEAM"}
            if team:
                environment["ORIV_DEVELOPMENT_TEAM"] = team
            return subprocess.run(["bash", str(SCRIPT), "release.env", *arguments], cwd=root, env=environment,
                                  capture_output=True, text=True)

    def project(self, version="1.2.0", build="'7'"):
        return f"targets:\n  App:\n    settings:\n      base:\n        MARKETING_VERSION: '{version}'\n        CURRENT_PROJECT_VERSION: {build}\n"

    def test_refuses_a_missing_setting(self):
        result = self.run_script({"release.env": CONFIG.replace("FEED_URL=https://oriv.dev/test/appcast.xml\n", ""),
                                  "project.yml": self.project(), "Package.swift": ""}, "--verify-only")
        self.assertEqual(result.returncode, 2)
        self.assertIn("doesn't set FEED_URL", result.stderr)

    def test_refuses_an_unknown_entitlement_policy(self):
        result = self.run_script({"release.env": CONFIG.replace("ENTITLEMENTS=none", "ENTITLEMENTS=some"),
                                  "project.yml": self.project(), "Package.swift": ""}, "--verify-only")
        self.assertIn("ENTITLEMENTS must be none or sandbox-icloud", result.stderr)

    def test_needs_the_team_from_the_environment(self):
        result = self.run_script({"release.env": CONFIG, "project.yml": self.project(), "Package.swift": ""},
                                 "--verify-only", team=None)
        self.assertIn("ORIV_DEVELOPMENT_TEAM", result.stderr)

    def test_refuses_an_unreadable_version(self):
        result = self.run_script({"release.env": CONFIG, "project.yml": self.project(version="beta"), "Package.swift": ""},
                                 "--verify-only")
        self.assertIn("Couldn't read the version", result.stderr)

    def test_needs_release_notes_for_the_version(self):
        result = self.run_script({"release.env": CONFIG, "project.yml": self.project(version="1.3.0"), "Package.swift": ""},
                                 "--verify-only")
        self.assertIn('Add a "## 1.3.0" section to CHANGELOG.md', result.stderr)

    def test_refuses_a_local_kit(self):
        manifest = '.package(path: "../../../OrivKit"),\n.product(name: "OrivDesign", package: "OrivKit")\n'
        result = self.run_script({"release.env": CONFIG, "project.yml": self.project(), "Package.swift": manifest},
                                 "--verify-only")
        self.assertIn("must pin orivdev/kit to an exact tagged version", result.stderr)

    def test_refuses_a_kit_on_a_branch(self):
        manifest = '.package(url: "https://github.com/orivdev/kit", branch: "main"),\n'
        result = self.run_script({"release.env": CONFIG, "project.yml": self.project(), "Package.swift": manifest},
                                 "--verify-only")
        self.assertIn("must pin orivdev/kit to an exact tagged version", result.stderr)

    def test_accepts_an_exact_kit_and_reaches_signing(self):
        manifest = '.package(url: "https://github.com/orivdev/kit", exact: "0.2.0"),\n'
        result = self.run_script({"release.env": CONFIG, "project.yml": self.project(), "Package.swift": manifest},
                                 "--verify-only")
        self.assertIn("No Developer ID Application certificate for this team", result.stderr)

    def test_refuses_an_unknown_option(self):
        result = self.run_script({"release.env": CONFIG, "project.yml": self.project(), "Package.swift": ""}, "--fast")
        self.assertIn("Unknown option --fast", result.stderr)


if __name__ == "__main__":
    unittest.main()
