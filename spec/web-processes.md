# Oriv Browser → Oriv Pulse: web-processes.json (version 1)

macOS names every WebKit content process "<App> Web Content", so a monitor can't tell which site a process is showing. Oriv Browser shares that with Oriv Pulse through one small file. This is the contract between installed versions of the two apps: old and new releases of each must keep working together, so version 1 never changes incompatibly.

## Where

`~/Library/Containers/<browser bundle ID>/Data/Library/Caches/Oriv Pulse/web-processes.json`, inside the browser's own sandbox container. macOS lets apps signed by the same team (H8MS56JU2Z) read another app's container without asking; builds signed differently (ad hoc, other teams) can't, and Pulse then shows only "Web Content" labels.

## Writer (Oriv Browser)

- Writes only while Pulse (`dev.oriv.pulse` or `dev.oriv.pulse.debug`) is running, and removes the file at launch, at quit and when Pulse quits.
- At most one write a second, skipped when nothing changed; written atomically.
- Lists regular tabs only. Private tabs are never included.
- Sites are host names of `http`/`https` pages, lowercased, without a leading `www.`; no paths, queries or other schemes.
- Encoding: JSON with sorted keys, processes sorted by `pid`, sites in tab order. The bytes for a given input are fixed; see [`web-processes-v1.json`](web-processes-v1.json), the encoding of `{42: ["github.com"], 7: ["apple.com", "swift.org"]}`.

## Reader (Oriv Pulse)

- Reads only for apps whose own `com.apple.WebKit.WebContent` processes it's showing, re-reads only when the modification date changes, and keeps names in memory only, never in history.
- Rejects files over 256 KB and any `version` other than 1. Ignores keys it doesn't know.
- Uses at most 2,000 processes and 50 sites per process. Drops entries whose `pid` isn't positive and sites that aren't host names (letters, digits, `.` and `-`, 1–253 bytes).

## Schema

```json
{"processes":[{"pid":7,"sites":["apple.com","swift.org"]},{"pid":42,"sites":["github.com"]}],"version":1}
```

| Key | Type | Meaning |
| --- | --- | --- |
| `version` | integer | Always `1` for this format |
| `processes` | array | One entry per web content process showing at least one regular tab |
| `processes[].pid` | integer | The process identifier |
| `processes[].sites` | array of strings | Host names of the tabs in that process |

## Changing it

New optional keys are compatible: readers ignore them. Anything else (renaming, retyping or removing a key, changing meanings) needs `version: 2`, with the writer still able to produce version 1 until every supported Pulse reads version 2.

Both repos test against the golden file: the browser's encoder must produce it byte for byte (`WebContentProcessesTests`), and Pulse must parse it to the expected sites (`BrowserSitesTests`).
