#!/usr/bin/env python3
"""Platform video specs, with the source of every number.

  python pick.py                        the platforms this index covers
  python pick.py youtube                every number, and where it came from
  python pick.py tiktok --check in.mp4  measure a real file against the spec
  python pick.py x --cmd in.mp4 out.mp4 the ffmpeg line that lands inside it

--check needs ffprobe on PATH; nothing else does.
"""
import json
import os
import subprocess
import sys

# Arabic, Hebrew, Thai file names turn to mojibake on a Windows console otherwise.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DATA = json.loads(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "specs.json"), encoding="utf-8").read())
SRC = DATA["sources"]
PLATFORMS = DATA["platforms"]


def find(name):
    n = name.lower().strip()
    for p in PLATFORMS:
        if p["id"] == n or n in p["name"].lower():
            return p
    return None


def mark(f):
    """A field is a dict with v/src/official. Say which, every time."""
    tag = "official" if f.get("official") else "NOT official"
    return f"{f['v']}\n      [{tag}] {SRC[f['src']]}"


def show(p):
    print(f"\n{p['name']}   (index read {DATA['read_on']})\n" + "=" * 64)
    order = ["container", "vcodec", "acodec", "audio_kbps", "fps", "frame_px",
             "aspect", "bitrate_mbps", "filesize_mb", "filesize_gb",
             "duration_s", "duration_min"]
    label = {"container": "container", "vcodec": "video codec", "acodec": "audio codec",
             "audio_kbps": "audio kbps", "fps": "frame rate", "frame_px": "frame size",
             "aspect": "aspect", "bitrate_mbps": "video bitrate Mbps",
             "filesize_mb": "max file MB", "filesize_gb": "max file GB",
             "duration_s": "duration s", "duration_min": "duration"}
    for k in order:
        if k in p:
            print(f"  {label[k]:<20}: {mark(p[k])}")
            if p[k].get("note"):
                print(f"      note: {p[k]['note']}")
    for k in ("bitrate_sdr", "bitrate_hdr"):
        if k in p:
            t = p[k]
            print(f"\n  {k.replace('_', ' ')}:")
            for res, val in t.items():
                if isinstance(val, list):
                    print(f"      {res:<8} {val[0]}-{val[1]} Mbps")
            print(f"      note: {t['note']}")
            print(f"      [official] {SRC[t['src']]}")
    ld = p["loudness"]
    print(f"\n  loudness            : {ld['lufs']} LUFS integrated, true peak {ld['tp']} dBTP"
          f"\n      [NOT official] {SRC[ld['src']]}")
    if ld.get("note"):
        print(f"      note: {ld['note']}")
    for c in p.get("conflicts", []):
        print(f"\n  ! conflict: {c}")
    print()


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json",
         "-show_format", "-show_streams", path],
        capture_output=True, text=True)
    if out.returncode:
        sys.exit(f"ffprobe failed on {path}:\n{out.stderr.strip()}")
    d = json.loads(out.stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    if not v:
        sys.exit(f"{path} has no video stream.")
    num, den = (v.get("r_frame_rate") or "0/1").split("/")
    return {
        "w": int(v["width"]), "h": int(v["height"]),
        "fps": round(int(num) / int(den), 3) if int(den) else 0,
        "vcodec": v["codec_name"], "acodec": a["codec_name"] if a else None,
        "pix": v.get("pix_fmt"),
        "dur": float(d["format"].get("duration", 0)),
        "mb": round(int(d["format"]["size"]) / 1e6, 1),
        "mbps": round(int(d["format"].get("bit_rate", 0)) / 1e6, 2),
    }


def check(p, path):
    """Measure the file. Guessing is what this whole skill exists to replace."""
    f = probe(path)
    print(f"\n{os.path.basename(path)}  ->  {p['name']}\n" + "=" * 64)
    print(f"  measured: {f['w']}x{f['h']}  {f['fps']} fps  {f['vcodec']}/{f['acodec']}"
          f"  {f['pix']}  {f['dur']:.1f}s  {f['mb']} MB  {f['mbps']} Mbps\n")
    bad = []

    def say(ok, line):
        print(("  ok   " if ok else "  FAIL ") + line)
        if not ok:
            bad.append(line)

    fps = p["fps"]["v"]
    if p["id"] in ("tiktok", "instagram"):
        say(23 <= f["fps"] <= 60, f"frame rate {f['fps']} against {fps}")
    elif p["id"] == "x":
        say(f["fps"] <= 40, f"frame rate {f['fps']} against {fps}")
    else:
        say(f["fps"] in (24, 25, 30, 48, 50, 60) or 23 <= f["fps"] <= 60,
            f"frame rate {f['fps']} against {fps}")

    if "frame_px" in p and p["id"] == "tiktok":
        say(360 <= min(f["w"], f["h"]) and max(f["w"], f["h"]) <= 4096,
            f"frame {f['w']}x{f['h']} against 360-4096 on both sides")
    if p["id"] == "instagram":
        say(max(f["w"], f["h"]) <= 1920 or min(f["w"], f["h"]) <= 1920,
            f"frame {f['w']}x{f['h']} against at most 1920 horizontal px")

    if "filesize_mb" in p:
        lim = p["filesize_mb"]["v"]
        say(f["mb"] <= lim, f"file {f['mb']} MB against {lim} MB")
    if "filesize_gb" in p:
        lim = p["filesize_gb"]["v"]
        say(f["mb"] <= lim * 1000, f"file {f['mb']} MB against {lim} GB")

    if "duration_s" in p:
        lo, hi = p["duration_s"]["v"]
        say(lo <= f["dur"] <= hi, f"duration {f['dur']:.1f}s against {lo}-{hi}s")

    # yuvj420p IS 4:2:0, but full range. Every platform re-encodes to limited
    # range and the picture comes back washed out or crushed. It is the single
    # most common silent colour bug in a file that otherwise passes every check.
    if f["pix"] == "yuvj420p":
        say(False, "pixel format yuvj420p: 4:2:0 but FULL range. -pix_fmt yuv420p "
                   "alone does NOT fix it (tested); end the filter chain with "
                   "scale=out_range=tv, which remaps the levels")
    else:
        say(f["pix"] in (None, "yuv420p"), f"pixel format {f['pix']} against 4:2:0")
    say(f["vcodec"] in ("h264", "hevc", "vp8", "vp9", "av1"),
        f"video codec {f['vcodec']} against {p['vcodec']['v']}")
    if f["acodec"]:
        say(f["acodec"] == "aac", f"audio codec {f['acodec']} against AAC")

    print(f"\n  {len(bad)} problem(s)." if bad else "\n  Nothing failed.")
    print("  ffprobe cannot read loudness. Measure it:\n"
          f"    ffmpeg -i \"{path}\" -af ebur128=peak=true -f null -\n"
          f"  then aim for {p['loudness']['lufs']} LUFS integrated, "
          f"true peak {p['loudness']['tp']} dBTP.\n")
    return len(bad)


def cmd(p, src, dst):
    """One ffmpeg line that lands inside the spec, with the numbers shown."""
    vertical = p["id"] in ("tiktok", "instagram")
    if p["id"] == "youtube":
        w, h, v, a, fps = 1920, 1080, "12M", "384k", 60
    elif p["id"] == "x":
        w, h, v, a, fps = 1280, 720, "6M", "128k", 30
    else:
        w, h, v, a, fps = 1080, 1920, "8M", "128k", 30
    # scale=out_range=tv is the last link on purpose: a full-range source stays
    # full range through -pix_fmt yuv420p alone, and the platform's re-encode
    # then shifts the picture. Only the remap here makes the output limited range.
    pad = (f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
           f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black,scale=out_range=tv")
    print(f"\n{p['name']}: {w}x{h} at {fps} fps, {v} video, {a} audio\n" + "=" * 64)
    print(f'ffmpeg -i "{src}" \\\n'
          f'  -vf "{pad}" -r {fps} \\\n'
          f'  -c:v libx264 -profile:v high -pix_fmt yuv420p -b:v {v} '
          f'-maxrate {v} -bufsize {v} \\\n'
          f'  -g {fps} -bf 2 -coder 1 \\\n'
          f'  -af loudnorm=I={p["loudness"]["lufs"]}:TP={p["loudness"]["tp"]}:LRA=11 \\\n'
          f'  -c:a aac -b:a {a} -ar 48000 \\\n'
          f'  -movflags +faststart "{dst}"')
    print(f"\n  The bitrate and codec come from {SRC[p['vcodec']['src']]}")
    print(f"  The loudness target does NOT: {SRC[p['loudness']['src']]}")
    if vertical:
        print("  The pad keeps a landscape source whole instead of cropping heads off.")
    print("  Check the result:  python pick.py %s --check \"%s\"\n" % (p["id"], dst))


def _selftest():
    assert len(PLATFORMS) == 4, len(PLATFORMS)
    ids = [p["id"] for p in PLATFORMS]
    assert ids == sorted(ids, key=ids.index) and len(set(ids)) == 4
    for p in PLATFORMS:
        for k, f in p.items():
            if isinstance(f, dict) and "src" in f:
                assert f["src"] in SRC, (p["id"], k, f["src"])
                assert "official" in f, (p["id"], k)
        assert p["loudness"]["official"] is False, p["id"]
    yt = find("youtube")
    assert yt["bitrate_sdr"]["1080p"] == [8, 12], yt["bitrate_sdr"]["1080p"]
    assert find("TikTok")["filesize_gb"]["v"] == 4
    assert find("instagram")["conflicts"], "the Instagram sources disagree; say so"
    assert find("nope") is None
    print("ok")


def main():
    args = sys.argv[1:]
    if args and args[0] == "--selftest":
        return _selftest()
    if not args:
        print(f"\nPlatform video specs, read {DATA['read_on']}\n" + "=" * 64)
        for p in PLATFORMS:
            print(f"  {p['id']:<12} {p['name']}")
        print("\n  python pick.py <platform>"
              "\n  python pick.py <platform> --check video.mp4"
              "\n  python pick.py <platform> --cmd in.mp4 out.mp4\n"
              "\n  Every number prints its source, and says whether the platform"
              "\n  published it or somebody measured it.\n")
        return
    p = find(args[0])
    if not p:
        sys.exit(f"No platform called {args[0]!r}. Run pick.py with no arguments.")
    if "--check" in args:
        i = args.index("--check")
        if i + 1 >= len(args):
            sys.exit("--check needs a file.")
        sys.exit(1 if check(p, args[i + 1]) else 0)
    if "--cmd" in args:
        i = args.index("--cmd")
        if i + 2 >= len(args):
            sys.exit("--cmd needs an input and an output file.")
        return cmd(p, args[i + 1], args[i + 2])
    show(p)


if __name__ == "__main__":
    main()
