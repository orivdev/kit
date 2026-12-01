# OrivKit

Shared code and tooling for [Oriv](https://oriv.dev) apps: Oriv Browser ([orivdev/browser](https://github.com/orivdev/browser)) and Oriv Pulse ([orivdev/pulse](https://github.com/orivdev/pulse)).

Status: being set up. See [docs/migration.md](docs/migration.md) for the plan and [docs/baseline.md](docs/baseline.md) for the before-state.

## What belongs here

Only code that at least two Oriv apps use today. Something one app needs stays in that app until a second app needs it. Versions stay `0.x` until a third app depends on the kit; apps pin an exact version.

MIT License; see [LICENSE](LICENSE).
