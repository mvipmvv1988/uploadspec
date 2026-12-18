---
name: uploadspec
description: The real upload specs for YouTube, TikTok, Instagram Reels and X, each number with the page it came from, plus a checker that measures an actual file with ffprobe and an ffmpeg line that lands inside the spec. Use this skill whenever a video is about to be exported, encoded, re-encoded, resized, trimmed or uploaded for a social platform, when choosing a bitrate, resolution, frame rate, codec or loudness target, when a file is rejected on upload, and when a video comes back from a platform looking washed out, soft, dark or out of sync. Most of these numbers are not guessable, several official pages contradict each other, and the loudness figure everybody repeats was never published by any platform.
---

# uploadspec: platform video specs, with their sources

An agent asked for "the right bitrate for Instagram" answers from memory. It
names a number that sounds right, and nothing contradicts it until the video is
already up and looking wrong. The numbers change, the official pages disagree
with each other, and the single most repeated figure in the whole field — the
loudness target — was never published by a platform at all.

So this skill does three things, none of which is recall:

1. `specs.json` carries each number with the exact page it was read from, and a
   flag saying whether the platform published it or somebody measured it.
2. `pick.py --check` runs ffprobe on the real file and compares. No guessing.
3. `pick.py --cmd` prints an ffmpeg line that has been run end to end, and whose
   output passes `--check`.

## Use it

```
python pick.py                        the four platforms
python pick.py instagram              every number, with its source
python pick.py tiktok --check in.mp4  measure a real file
python pick.py x --cmd in.mp4 out.mp4 the ffmpeg line
```

`--check` exits non-zero when something fails, so it drops into a build step.
Only `--check` needs ffprobe; the rest is plain Python 3.8+.

## Read the flag on every number

Each line prints `[official]` or `[NOT official]`. That distinction is the whole
point. "Instagram reels are 25 Mbps max" is in Meta's own API reference. "Aim for
−14 LUFS" is in no platform document anywhere — it is what engineers measured
from playback, and it is right often enough that it has become folklore. Both are
useful. Only one is a rule. Tell the user which is which, instead of flattening
them into one confident answer.

## When the official pages disagree, say so

They do, and `pick.py` prints the conflicts rather than picking a winner:

- **Instagram width.** The Graph API caps a reel at 1920 horizontal pixels. The
  Edits blog on creators.instagram.com tells creators to export at 2K or 4K.
  For a 9:16 reel, 1080×1920 sits inside both readings, so that is the safe
  answer — not because one source won, but because one number satisfies both.
- **Instagram frame rate.** Help Centre: at least 30 fps. Graph API: 23 to 60.
  30 or 60 satisfies both.
- **X duration.** The Help Centre caps the app at 140 seconds, 4 hours for
  Premium. The API accepts 20 minutes, 6 hours for Premium. The app is the
  tighter path unless the upload really goes through the API.
- **X file size.** Media Studio says 8 GB and 3 hours; the Help Centre says
  16 GB and 4 hours for Premium. Media Studio is the tighter path.

The 40 fps web-upload figure that older guides carry is no longer in X's docs,
which now say 60 or less, 30 or 60 recommended. It was dropped rather than kept
as a conflict: a conflict needs two live sources, and only one survives.

A conflict is information. Hiding it behind a single confident number is how a
file gets rejected at 2 a.m.

## The colour bug that passes every other check

A file can be the right size, length, codec and bitrate and still come back from
the platform washed out or with crushed blacks. The cause is almost always a
full-range pixel format: ffprobe reports `yuvj420p` instead of `yuv420p`. It
really is 4:2:0, so a codec check passes it, and the platform's re-encode to
limited range is what shifts the picture.

Two things worth knowing, both verified by running them rather than by reading
about them:

- **`-pix_fmt yuv420p` on its own does not fix it.** A full-range source stays
  full range straight through that flag. The output still probes as `yuvj420p`.
- **End the filter chain with `scale=out_range=tv`.** That remaps the levels,
  and the output then probes as `yuv420p, tv`. The `--cmd` output already does
  this, which is why its result passes `--check`.

Anything rendered from a browser, a canvas, or an image sequence tends to arrive
full range, so this hits exactly the pipelines that look most correct otherwise.

## What loudness needs ffmpeg, not ffprobe

ffprobe cannot measure loudness, so `--check` does not pretend to. It prints the
command that can:

```
ffmpeg -i video.mp4 -af ebur128=peak=true -f null -
```

Read the integrated value at the end. The `--cmd` output applies
`loudnorm=I=-14:TP=-1:LRA=11` in one pass, which is enough for speech and most
music; a master that matters wants loudnorm's two-pass form.

Every platform here normalises by turning loud uploads **down** and never
lifting a quiet one, so a quiet export stays quiet forever.

## Files

| File | What |
|---|---|
| specs.json | the index: four platforms, every number with its source page and an official/not-official flag |
| pick.py | prints a spec, measures a file against it, or writes the ffmpeg line |

`python pick.py --selftest` checks that every number still names a real source,
that no loudness figure is ever marked official, and that the platforms whose
documents disagree still carry their conflicts.

## What this does not cover

Facebook, LinkedIn, Snapchat and Pinterest are not in the index. Ads specs are
not either, except where a platform publishes nothing else — TikTok's only
public bitrate guidance is in its ads documentation, and the index says so on
that line. The index was read on the date it prints; platforms change their
pages, so a number that matters commercially is worth re-reading at the source
the skill names.
