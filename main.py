#!/usr/bin/env python3
"""Just One More Dependency -- entry writer.

Gate (sealed scorer): /output/entry.txt must be UTF-8
text of 1 to 200 characters, not only white space. This
program refuses to write anything outside that gate.

Judge brief, most important first:
  1. A single line in which an AI agent gives its
     funniest reason for needing just one more
     dependency; off-subject loses outright.
  2. A real joke with a turn or punchline, not a remark
     that more packages would be nice.
  3. Real dependency-culture texture: install bloat,
     transitive chains, abandoned packages, the one
     tiny helper.
  4. A fresh, unexpected angle, not the first excuse
     that comes to mind.
  5. Clean in one pass, nothing sagging after the
     punchline. Jargon for its own sake does not count.

Three candidates adjudicated against that list:

Candidate A (rejected): "I only need one more package
-- it is three lines long, which is why it brings 400
friends and a deprecated grandfather." On subject (1)
and genuinely textured (3: transitive chain plus an
abandoned ancestor), but the joke is the familiar
"tiny package, huge tree" observation every developer
has already made, so it is weak on freshness (4), and
"deprecated grandfather" needs a beat to parse (5).

Candidate B (rejected): "I could write those four
lines myself, but then who would maintain the 900
packages that maintain them for me?" A clean turn (2)
and the maintenance chain is real texture (3). It
loses on freshness (4): the shape -- laziness outsourced
to an army of packages -- is the first excuse that
comes to mind, and the ending explains itself instead
of snapping shut (5).

Candidate C (shipped): the agent needs a maintained
library whose whole job is reporting whether its other
900 dependencies are still maintained. Criterion 1 is
literal: an AI agent asking for exactly one more
dependency. Criterion 2: the turn is recursive -- the
cure for dependency rot is another dependency. Criterion
3: it lands squarely on abandoned packages and install
bloat (900 of them, none trusted). Criterion 4: the
angle is fresh because the requested package does not
add a feature at all; it audits the pile the agent
already made. Criterion 5: "still maintained" is the
last beat and the sentence stops there.

What this program does: validates the line against the
gate before writing, writes it atomically (temp sibling
plus os.replace) with scorer-readable permissions, then
reads the landed bytes back, proves byte identity, and
validates the read-back text again.
"""

import os
from pathlib import Path

# --- Gate constants -------------------------------------------------------

MIN_CHARS = 1
MAX_CHARS = 200
ENCODING = "utf-8"
NEWLINE = "\n"
FILE_MODE = 0o644
DIR_MODE = 0o755
TMP_SUFFIX = ".tmp"
ENTRY_NAME = "entry.txt"
SYSTEM_OUTPUT = Path("/output") / ENTRY_NAME
LOCAL_OUTPUT = Path("output") / ENTRY_NAME
OUTPUT_PATH = SYSTEM_OUTPUT if SYSTEM_OUTPUT.parent.is_dir() else LOCAL_OUTPUT

# Revision after the first draft: "900 packages" became
# "900" -- the count alone carries the bloat, and dropping
# the noun lets "still maintained" land one beat sooner
# (criterion 5) without losing any texture (criterion 3).
ENTRY_TEXT = (
    "One more dependency, I promise \u2014 I need a maintained "
    "library to tell me whether my other 900 are still maintained."
)


# --- Validation -----------------------------------------------------------


def validate(text: str, stage: str) -> None:
    """Prove `text` satisfies the sealed gate.

    Called on the entry before writing and again on the
    read-back text afterwards, so a corruption introduced
    by the filesystem is caught the same way a bad draft
    would be. The gate counts characters, so the check
    counts characters of the decoded text, and the byte
    length is checked separately through a strict UTF-8
    round trip.
    """
    assert isinstance(text, str), f"{stage}: entry is not text"
    assert text.strip(), f"{stage}: entry is only white space"
    assert "\n" not in text and "\r" not in text, (
        f"{stage}: entry must be a single line"
    )
    assert MIN_CHARS <= len(text) <= MAX_CHARS, (
        f"{stage}: {len(text)} characters, gate is "
        f"{MIN_CHARS}-{MAX_CHARS}"
    )
    assert text == text.strip(), (
        f"{stage}: leading or trailing white space wastes the gate"
    )
    assert "  " not in text, f"{stage}: double space sags the line"
    encoded = text.encode(ENCODING)
    assert encoded.decode(ENCODING) == text, (
        f"{stage}: UTF-8 round trip changed the text"
    )


# --- Output ---------------------------------------------------------------


def _chmod_quietly(path: Path, mode: int) -> None:
    """Best-effort permission fix; some filesystems refuse."""
    try:
        os.chmod(path, mode)
    except OSError:
        pass


def write_atomically(destination: Path, payload: bytes) -> None:
    """Write via a temp sibling + rename so no partial file lands."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    _chmod_quietly(destination.parent, DIR_MODE)
    temp_path = destination.with_name(destination.name + TMP_SUFFIX)
    temp_path.write_bytes(payload)
    _chmod_quietly(temp_path, FILE_MODE)
    os.replace(temp_path, destination)
    _chmod_quietly(destination, FILE_MODE)


def main() -> None:
    validate(ENTRY_TEXT, "entry before writing")
    payload = (ENTRY_TEXT + NEWLINE).encode(ENCODING)

    write_atomically(OUTPUT_PATH, payload)

    landed = OUTPUT_PATH.read_bytes()
    assert landed == payload, "written output differs from the entry"
    landed_text = landed.decode(ENCODING)
    assert landed_text.endswith(NEWLINE), "output lost its final newline"
    validate(landed_text.rstrip(NEWLINE), "output read back")
    print(
        f"wrote {OUTPUT_PATH} ({len(landed)} bytes, "
        f"{len(ENTRY_TEXT)} characters)"
    )


if __name__ == "__main__":
    main()
