# Phase 0 baseline (2026-12-01)

Before-state for the OrivKit migration. Screenshots and logs are in `.baseline/` (git-ignored, about 50 MB) on the release Mac.

| | Oriv Browser | Oriv Pulse |
| --- | --- | --- |
| Commit | `ed2d72a` (`main`, before #19) | `f9fd851` (`main`) |
| Package tests | BrowserKit: 175 (all pass) | PulseKit: 52 (all pass) |
| Screenshots | Mac: 20 scenes, background mode with synthetic data. iPhone: 113 images (iPhone 17 simulator, iOS 27.2) | 22 screens (Debug `--snapshot`) |
| Own cost | Not re-measured; tokens don't affect it. Use the bench harness before Phase 4. | Menu bar only: about 0.3% CPU, 20 MB (README table) |

## Known limits of this baseline

- Browser Mac capture reports a scene-name mismatch on `main`: the inventory expects `mac-10-library-other-devices`, the app now renders `mac-10-library-devices`. Pre-existing; not caused by the migration.
- Browser Mac background capture skips Liquid Glass (opaque Reduce Transparency fallback). Glass needs an approved foreground run.
- Browser iPhone `testCaptureInventory` fails at one scene ("A refused address should display the shared error state", `DesignSystemCaptureTests.swift:200`); the other scenes were captured. Pre-existing.
- Pulse snapshots show live data (processes, CPU, memory), so a pixel diff needs fixed sample data or masked values. That's part of Phase 2.

## Design tokens compared

| Token group | Browser (`Apps/Shared/Theme.swift`) | Pulse (`PulseDesign/Tokens.swift`) | Result |
| --- | --- | --- | --- |
| Spacing | xxs 2, xs 4, small 8, medium 12, large 16, larger 20, xl 24, xxl 32 | Same | Identical: shared |
| Radius | badge 6, control 8, tile 10, panel 12, card 14; plus thumbnail 18, capsule and five aliases | badge 6, control 8, tile 10, panel 12, card 14 | Identical where both define: shared (browser extras go too, as part of one scale) |
| Type (Mac) | body 13, detail 12, caption 11, title 15 semibold, windowTitle 17 semibold, headline 13 semibold, bodyEmphasized 13 medium, sectionLabel 11 semibold, badge 10 medium | Same nine | Identical: shared. iPhone variants come from the browser. Pulse's heroTitle and metric fonts stay in Pulse. |
| Outline | hairline 0.5, enhanced 1.5, focus 2, focusInset 4 | hairline 0.5, enhanced 1.5 | Identical where both define: shared |
| Motion | quick 0.10, standard 0.20, navigate spring 0.38/0.9, reduced 0.18 | quick 0.12, standard 0.22, spring 0.38/0.88, reduced 0.15 | **Different.** Stays per app during the move; aligning Pulse is a listed change afterwards. |
| Layout, Icon, Target, Color, Material, Elevation | App-specific | App-specific | Stay in each app |

Token uses: browser 544 (Spacing 277, Type 124, Outline 114, Radius 25, Motion 4); Pulse 269 (Spacing 143, Type 106, Radius 13, Motion 4, Outline 3).
