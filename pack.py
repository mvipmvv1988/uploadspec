#!/usr/bin/env python3
"""Build dist/video-platform-specs.zip for a marketplace.

A packaged script is written to a temp file and run on its own, so it cannot
read a sibling specs.json. This inlines the index into pick.py and rewrites the
few sentences in SKILL.md that point at a file the buyer will not have.
"""
import json
import pathlib
import re
import zipfile

HERE = pathlib.Path(__file__).parent
DIST = HERE / "dist"

TABLE = """| File | What |
|---|---|
| specs.json | the index: four platforms, every number with its source page and an official/not-official flag |
| pick.py | prints a spec, measures a file against it, or writes the ffmpeg line |"""

NEW_TABLE = """| File | What |
|---|---|
| pick.py | everything: the index of four platforms (every number with its source page and an official/not-official flag), the spec printer, the file checker and the ffmpeg writer |"""


def build():
    spec = (HERE / "specs.json").read_text(encoding="utf-8")
    src = (HERE / "pick.py").read_text(encoding="utf-8")

    # Exactly the two-line DATA statement — an earlier version of this regex ate
    # the SRC line that follows it, and the clean-folder test caught it.
    load = re.search(r'DATA = json\.loads\(open\(.*?\.read\(\)\)\n', src, re.S)
    assert load, "the DATA line in pick.py has changed; pack.py has to be updated"
    inline = "DATA = json.loads(r'''" + json.dumps(
        json.loads(spec), ensure_ascii=False) + "''')\n"
    src = src.replace(load.group(0), inline)
    assert "specs.json" not in src.replace('"specs.json"', ""), "a path survived"
    src = src.replace("os.path.dirname(os.path.abspath(__file__))", "")

    doc = (HERE / "SKILL.md").read_text(encoding="utf-8")
    assert TABLE in doc, "the Files table in SKILL.md has changed; update pack.py"
    doc = doc.replace(TABLE, NEW_TABLE)
    doc = doc.replace(
        "1. `specs.json` carries each number with the exact page it was read from, and a\n   flag saying",
        "1. The index inside `pick.py` carries each number with the exact page it was\n   read from, and a flag saying")

    DIST.mkdir(exist_ok=True)
    out = DIST / "video-platform-specs.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("video-platform-specs/SKILL.md", doc)
        z.writestr("video-platform-specs/pick.py", src)
    print(f"{out}  ({out.stat().st_size // 1024 or 1} KB)")
    for name in ("SKILL.md", "pick.py"):
        assert "specs.json" not in zipfile.ZipFile(out).read(
            f"video-platform-specs/{name}").decode("utf-8").replace(
            '"specs.json"', ""), name


if __name__ == "__main__":
    build()
