# OrivKit

Shared code and tooling for [Oriv](https://oriv.dev) apps: Oriv Browser ([orivdev/browser](https://github.com/orivdev/browser)) and Oriv Pulse ([orivdev/pulse](https://github.com/orivdev/pulse)).

Status: `0.x`, being set up. See [docs/migration.md](docs/migration.md) for the plan and [docs/baseline.md](docs/baseline.md) for the before-state.

| Part | What it is | Used by |
| --- | --- | --- |
| `OrivDesign` (Swift, macOS 26 + iOS 26) | The shared design scale: `OrivSpacing`, `OrivRadius`, `OrivType`, `OrivOutline`, `OrivMotion` | Browser (Mac, iPhone), Pulse |
| `tools/release-mac.sh` | The Developer ID release: archive, export, verify (signature, Hardened Runtime, entitlement policy, feed, version, architectures, pinned kit), notarize, DMG, Sparkle feed entry, GitHub release. Each app supplies `Config/release.env` and a changelog | Both apps, through their `scripts/release*.sh` |
| `tools/update-appcast.py` | Adds a release to an app's Sparkle feed, with that version's changelog section as the notes the update window shows; prints a version's section for the GitHub release | `release-mac.sh` |
| `spec/web-processes.md` | The file Oriv Browser shares with Oriv Pulse, with a golden example both repos test against | Browser (writer), Pulse (reader) |

Add it with Swift Package Manager, pinned to an exact version:

```yaml
# XcodeGen project.yml
packages:
  OrivKit:
    url: https://github.com/orivdev/kit
    exactVersion: 0.3.0
```

## What belongs here

Only code that at least two Oriv apps use today. Something one app needs stays in that app until a second app needs it. Versions stay `0.x` until a third app depends on the kit; apps pin an exact version.

MIT License; see [LICENSE](LICENSE).
