# Platform video specs

The real upload specs for YouTube, TikTok, Instagram Reels and X — every number carrying the page it
was read from, plus a checker that measures an actual file instead of trusting it.

Ask any agent for "the right bitrate for Instagram" and it answers from memory. The number sounds
right, and nothing contradicts it until the video is already up and looking wrong. The official pages
disagree with each other, and the single most repeated figure in the field — the loudness target —
was never published by a platform at all.

So this does three things, none of which is recall:

- **`specs.json`** — 4 platforms, 12 source pages, every number flagged `official` or `NOT official`.
- **`pick.py --check`** — runs ffprobe on the real file and compares. No guessing.
- **`pick.py --cmd`** — prints an ffmpeg line that was run end to end, and whose output passes `--check`.

## Use it

**As a Claude skill** — this repository is also an installable skill (`SKILL.md`):

```
git clone https://github.com/mvipmvv1988/video-platform-specs ~/.claude/skills/video-platform-specs
```

The agent then stops naming bitrates from memory, reports which numbers a platform actually published,
and surfaces the conflicts instead of picking a winner. Works in any agent that reads `SKILL.md`.

**The picker** — `pick.py`, plain Python 3.8+ (only `--check` needs ffprobe):

```
python pick.py                         # the four platforms
python pick.py instagram               # every number, with its source
python pick.py tiktok --check in.mp4   # measure a real file
python pick.py x --cmd in.mp4 out.mp4  # the ffmpeg line
python pick.py --selftest              # every number still names a real source
```

`--check` exits non-zero when something fails, so it drops into a build step.

## Why the flag on every number matters

Each line prints `[official]` or `[NOT official]`. "Instagram reels are 25 Mbps max" is in Meta's own
API reference. "Aim for −14 LUFS" is in no platform document anywhere — it is what engineers measured
from playback, and it is right often enough that it became folklore. Both are useful. Only one is a
rule.

## Where the official pages contradict each other

`pick.py` prints the conflicts rather than resolving them:

| Platform | The disagreement | What satisfies both |
|---|---|---|
| Instagram | Graph API caps a reel at 1920px wide; the Edits blog says export at 2K or 4K | 1080×1920 for 9:16 |
| Instagram | Help Centre: ≥30 fps. Graph API: 23–60 | 30 or 60 |
| X | Help Centre caps the app at 140 s (4 h Premium); the API accepts 20 min (6 h Premium) | the app limit, unless you post through the API |
| X | Media Studio: 8 GB / 3 h. Help Centre: 16 GB / 4 h for Premium | the Media Studio figures |

## The colour bug that passes every other check

A file can be the right size, length, codec and bitrate and still come back washed out. The cause is
almost always a full-range pixel format — ffprobe reports `yuvj420p` instead of `yuv420p`. It really
is 4:2:0, so a codec check passes it, and the platform's re-encode to limited range shifts the picture.

`-pix_fmt yuv420p` on its own does **not** fix it; a full-range source stays full range straight
through that flag. Ending the filter chain with `scale=out_range=tv` does. Anything rendered from a
browser, a canvas or an image sequence arrives full range, so this hits exactly the pipelines that
look most correct otherwise.

## Files

| File | What |
|---|---|
| `specs.json` | the index: four platforms, every number with its source page and an official flag |
| `pick.py` | prints a spec, measures a file against it, or writes the ffmpeg line |
| `SKILL.md` | the skill itself, including the loudness and colour-range notes |

## Scope

Facebook, LinkedIn, Snapchat and Pinterest are not in the index, and neither are ads specs — except
where a platform publishes nothing else, as with TikTok's bitrate guidance, which the index marks on
that line. Every number was read on the date `specs.json` prints; platforms change their pages, so
anything that matters commercially is worth re-reading at the source the skill names.

## Licence

MIT (see `LICENSE`). Contributions welcome — a number that moved, a source page that died, a platform
worth adding.
