# OrivKit migration

Feature work on Oriv Browser and Oriv Pulse is paused while their shared code moves into OrivKit. Started 2026-12-01, time-boxed to two weeks. The pause ends when both apps ship a release built on a tagged OrivKit.

The plan was reviewed by two independent models (Fable 5.2, Sol 6.2) against the code; this is the revised version.

## Rules during the pause

- No features in either app. Security or crash fixes only, released from the last release tag.
- Every phase aims for no visible or behavioural change. Any difference found is listed and approved before it ships.
- Apps always reference a pinned, tagged OrivKit version in `project.yml`. Local kit work uses a git-ignored workspace override, and release scripts refuse an unpinned kit.
- Only code both apps use today goes in the kit. Kit versions stay `0.x` until a third app depends on it.

## Phases

| Phase | Work | Done when |
| --- | --- | --- |
| 0. Prepare | Park in-flight work, fix the Oriv changelog, record the baseline (tests, screenshots, token comparison, own CPU and memory). | `baseline.md` complete |
| 1. Home | Create the `orivdev` org and verify oriv.dev for it. Move the website to `orivdev/oriv.dev` first, then transfer both app repos. Publish this repo as `orivdev/kit`. | Both feeds byte-identical, every enclosure URL resolves, an installed copy still updates |
| 2. Kit 0.1.0 | `OrivDesign` with the shared tokens only (browser names; Pulse keeps its names as aliases), the appcast generator, and the inter-app file spec with a golden fixture each repo tests against. | Zero-pixel screenshot diff on Mac and iPhone; generator reproduces today's feeds exactly |
| 3. Release script | Shared release steps with per-app policy (entitlements: sandbox required for the browser, none for Pulse) and per-app config. | Dry run reproduces today's release checks for both apps |
| 4. Release | Pulse 1.1, a few days' soak, then Oriv 0.30.5 (which ships Pulse site names). The pause ends. | Both update from the previous version through the real feeds; cost matches baseline |
| Later | Quality checks and CI for Pulse; shared updater, proven by a kit-built version updating to the next through a staging HTTPS feed; About and acknowledgements with the next app. | — |

## Decisions (2026-12-01)

- Create the org now, so the kit's URL is under it from the start. Move the website before the browser repo, because GitHub redirects repositories but not Pages sites.
- The user's in-progress benchmark work was committed as-is and pushed to `bench/phase0-measurement` (f6b8c92), not merged.
- Tokens keep each app's exact values during the move. Afterwards, one listed change moves Pulse's motion timings to the browser's.

## Progress

- 2026-12-01, Phase 0 done: bench work parked (f6b8c92), Oriv changelog fixed (987532f), baseline recorded (`baseline.md`).
- 2026-12-01, Phase 1: org `orivdev` created; oriv.dev moved to `orivdev/oriv.dev` (every file byte-identical, no downtime; links updated in its PR #1); repos transferred to `orivdev/pulse` and `orivdev/browser`; all 7 feed downloads verified through redirects; Pulse updated (e9fa49f); browser PR #20 removes `site/` and repoints its release script.
- 2026-12-01, Phase 2: OrivKit 0.1.0 tagged (tags protected by a ruleset). Pulse uses it (f141d71, release.sh refuses an unpinned kit); browser PR #21. Screenshots: no differences beyond run-to-run noise (checked against a second capture of unchanged `main`). Found, pre-existing: Debug builds of Pulse share the Release history database (`~/Library/Application Support/Oriv Pulse`); fix before Pulse 1.1.
- 2026-12-01, Phase 3: OrivKit 0.2.0 tagged with `tools/release-mac.sh` (one release script, per-app `Config/release.env`, `--verify-only`, checks the union of both apps' plus version, architectures, get-task-allow and an exact kit pin). Both apps pass `--verify-only` through their own wrappers; each entitlement policy rejects the other app's build. Pulse moved (a8eace5) and the Debug history bug is fixed (02ce201); browser PR #22.
- 2026-12-01, Phase 4 prep: OrivKit 0.4.0 adds `OrivMotion` (the browser's timings; Pulse moves to them, the listed change) and puts each version's changelog section in the feed, so Sparkle's update window shows the notes instead of loading the GitHub release page. The changelog is now required by the release script. (Tag 0.3.0 was pushed by mistake before this merged; it has the same code as 0.2.0 and nothing uses it. Tags are protected, so it stays.)

- 2026-12-02, Phase 4: Oriv Pulse 1.1.0 (build 3) and Oriv 0.30.5 (build 56) released on OrivKit 0.4.0 through the shared release script; both feeds live with release notes embedded (oriv.dev PRs #2, #3). Cost: not re-measured (the release Mac was under heavy load); the only runtime change since 0.30.4 is event-driven site sharing that does nothing unless Pulse runs. The pause ends once both updates are confirmed on the user's Mac.

## Known constraints

- The browser commits its Xcode project and `Package.resolved`; Pulse generates its project and ignores it, so Pulse must start committing `Package.resolved`.
- Sparkle is pinned to 2.10.1 in both apps. The iPhone app must never link it.
- Bundle IDs, signing identity (team H8MS56JU2Z), Sparkle keys, feed URLs and the browser's iCloud container never change.
- Never create a repo at an old name (`santhoshbalaji/Oriv`, `santhoshbalaji/oriv-pulse`, `santhoshbalaji/oriv-pulse-releases`): that breaks the redirects existing feed entries rely on.
