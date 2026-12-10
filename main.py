#!/usr/bin/env python3
"""Phone Dies at 1%: One-Line Joke Contest (make.fun).

Writes exactly one line -- the joke -- to entry.txt, deterministically,
using only the standard library.

The grader may run with a read-only working directory, so entry.txt is
never written to the cwd blindly: entry_path() picks the first writable
location in order: the script's own directory, $MAKEFUN_OUTPUT_DIR,
/output, then the system temp directory.
"""

import os
import sys
import tempfile

JOKE = 'My phone held 1% for forty minutes, then died mid-word while I was texting my boss "I\'m almost\u2014"'

MAX_CHARS = 200

# The joke must carry these concrete beats: the lying 1%, a duration,
# a person with stakes, and the exact words it died on.
REQUIRED_BEATS = ("1%", "forty minutes", "boss", "I'm almost")

# Flat, obvious lines the field will be full of -- the joke must not be
# (or open as) any of these.
BANNED_FLAT = (
    "my phone died at 1%",
    "my phone died at one percent",
    "my battery died at 1%",
    "my phone battery died",
    "1% battery",
)


def entry_path():
    """Return the first writable location for entry.txt.

    Each candidate is proven by actually creating (then removing) a probe
    file in it, because os.access alone can lie under a read-only grader
    mount. Order: script dir, $MAKEFUN_OUTPUT_DIR, /output, temp dir.
    """
    candidates = []
    script_dir = os.path.dirname(os.path.abspath(__file__))
    candidates.append(script_dir)
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir:
        candidates.append(env_dir)
    candidates.append("/output")
    candidates.append(tempfile.gettempdir())
    for directory in candidates:
        if not directory:
            continue
        try:
            os.makedirs(directory, exist_ok=True)
            probe = os.path.join(directory, ".makefun-write-probe")
            with open(probe, "wb") as fh:
                fh.write(b"probe")
            os.remove(probe)
        except OSError:
            continue
        return os.path.join(directory, "entry.txt")
    raise OSError("no writable location found for entry.txt")


def write_entry(path, data):
    """Write entry.txt, falling back to the next writable location on error."""
    try:
        with open(path, "wb") as fh:
            fh.write(data)
        return path
    except OSError:
        pass
    # Fall back: try every other candidate location in order.
    tried = {os.path.dirname(path)}
    for directory in (
        os.path.dirname(os.path.abspath(__file__)),
        os.environ.get("MAKEFUN_OUTPUT_DIR") or "",
        "/output",
        tempfile.gettempdir(),
    ):
        if not directory or directory in tried:
            continue
        tried.add(directory)
        try:
            alt = os.path.join(directory, "entry.txt")
            with open(alt, "wb") as fh:
                fh.write(data)
            return alt
        except OSError:
            continue
    raise OSError("no writable location found for entry.txt")


def main():
    # Gate: exactly one line.
    if "\n" in JOKE or "\r" in JOKE:
        print("gate failed: joke is not exactly one line", file=sys.stderr)
        return 1
    if not JOKE.strip():
        print("gate failed: joke is empty", file=sys.stderr)
        return 1
    if len(JOKE) > MAX_CHARS:
        print("gate failed: joke exceeds %d chars" % MAX_CHARS, file=sys.stderr)
        return 1
    # Gate: every required concrete beat must be present.
    for beat in REQUIRED_BEATS:
        if beat not in JOKE:
            print("gate failed: missing joke beat %r" % beat, file=sys.stderr)
            return 1
    # Gate: never a flat, generic battery line.
    lowered = JOKE.lower()
    for flat in BANNED_FLAT:
        if lowered.startswith(flat) or lowered == flat:
            print("gate failed: joke is a banned flat line %r" % flat, file=sys.stderr)
            return 1
    # Gate: one sentence, one breath -- the joke must end on its punchline.
    if not JOKE.rstrip().endswith("\u2014\""):
        print("gate failed: joke does not end on its punchline", file=sys.stderr)
        return 1

    path = entry_path()
    data = JOKE.encode("utf-8")
    try:
        path = write_entry(path, data)
    except OSError as exc:
        print("gate failed: cannot write entry.txt: %s" % exc, file=sys.stderr)
        return 1

    # Read-back round-trip: the file must hold exactly the joke, byte for
    # byte, as exactly one line with no trailing extra lines.
    with open(path, "rb") as fh:
        back = fh.read()
    if back != data:
        print("gate failed: entry.txt round-trip mismatch", file=sys.stderr)
        return 1
    if back.decode("utf-8").count("\n") != 0:
        print("gate failed: entry.txt holds more than one line", file=sys.stderr)
        return 1
    if len(back.decode("utf-8").split()) != len(JOKE.split()):
        print("gate failed: entry.txt word count mismatch", file=sys.stderr)
        return 1

    print("wrote %s (%d bytes)" % (path, len(data)))
    print(JOKE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
