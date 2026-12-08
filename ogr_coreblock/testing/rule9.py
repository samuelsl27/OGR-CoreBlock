# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Rule 9 of AGENTS.md: no versioned file names the company of the reference
program or its programs (spec 001, RF-20 to RF-22, RF-28, RF-41, RF-42, RF-47
to RF-51).

One check for the three Block repositories: each calls it on its own files,

    files, how = versioned_files(root)
    problems, warnings = violations(root, files, binary_metadata)

and fails when ``problems`` is not empty. ``warnings`` (a PDF whose metadata
cannot be read, RF-28) are printed, not passed in silence. ``sample()`` gives a
made-up name that the check forbids, for the tests of the programs (RF-48).

WHY ONLY FINGERPRINTS. The list the owner accepted on 2026-12-06 (decision S-1)
is kept here only as fingerprints (SHA-256) of the names (RF-21, RF-42): no
versioned file carries a name, whole or in pieces, so nothing is exempt. The
only readable copy is a private list outside the repository (RF-51). A
fingerprint hides a name from reading and searching, not from someone who
guesses it: that is out of scope.

WHAT IS ALLOWED. The ordinary words of geotechnics and of software (dip, dip
direction, slide, sliding, wedge, settings...) are allowed in any form, even
where they coincide with part of the name of a program (owner's decisions of
2026-12-06 and 2026-12-08).

SIX SHAPES (case is ignored, the way ``re`` ignores it):

1. glued, anywhere, even inside another word or a path;
2. the same, and the digits after it are quoted too;
3. two halves with a space, hyphen, underscore or dot between them, no letter
   before;
4. the same, with the digits after it;
5. with a version glued to it, with what may not come before (a letter; a
   letter or a digit) and after (a letter or a digit; a digit; nothing);
6. a file extension, as ``.ext`` not followed by a letter or a digit.

The search finds exactly what the pattern of 2026-12-07 found (RF-47): every
window of the text that may be a name of a shape is fingerprinted and looked
up; at the same place the entry that comes first in the list wins, and matches
never overlap.

Text is read as UTF-8 and, when it is not, as cp1252; the name and the path
of every file are checked too; binary files are checked by name and path and,
for images and PDF, by their text metadata. Standard library only.
"""

from __future__ import annotations

import bisect
import contextlib
import hashlib
import os
import re
import struct
import subprocess
import zlib
from pathlib import Path

# ------------------------------------------------------------ the list as fingerprints (RF-21, RF-47)

#: the four separators between the two halves of a split name, as in 2026-12-07
_SEPARATORS = " -_."
#: the shapes of an entry, one for each construction of the pattern of 2026-12-07; for the versioned
#: names, what may not come before (a letter; a letter or a digit) and after (a letter or a digit;
#: a digit; nothing is asked)
_BEFORE = ("letter", "alnum")
_AFTER = ("alnum", "digit", "none")
_SHAPES = ("glued", "split", "glued_digits", "split_digits",
           *(f"versioned_{before}_{after}" for before in _BEFORE for after in _AFTER), "extension")
_NAME = re.compile(r"[a-z0-9]+")


def _digest(candidate: str) -> str:
    """The fingerprint of a candidate: the first 16 bytes of its SHA-256, in hexadecimal."""

    return hashlib.sha256(candidate.encode("ascii")).hexdigest()[:32]


def _words(number: int, rest: str, count: int | None = None, least: int = 1, names: int | None = None) -> list[str]:
    """The words of a line: ``count`` of them (or at least ``least``), the first ``names`` (all by
    default) in lowercase letters and digits."""

    words = rest.split()
    if (count is not None and len(words) != count) or len(words) < least:
        raise ValueError(f"line {number}: wrong number of words")
    if any(_NAME.fullmatch(w) is None for w in words[:names]):
        raise ValueError(f"line {number}: names are written in lowercase letters and digits")
    return words


def _parse(text: str) -> tuple[list[tuple[str, int, str]], list[str], list[tuple[str, list[str]]]]:
    """(entries, allowed, found) of a list in the format of the private one (spec 001, RF-51).

    Each entry is ``(shape, length of the candidate, fingerprint)``; their order is the priority,
    the one the alternation of 2026-12-07 had: a line of ``company`` gives the glued form and then
    the split one; a line of ``prefix``, every glued continuation and then every split one. Blank
    lines and lines starting with ``#`` do not count; any other line not understood is a
    ``ValueError`` that says its number."""

    entries, allowed, found = [], [], []
    for number, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        kind, _, rest = line.partition(" ")
        if kind == "allowed":
            allowed.append(rest.strip())
            continue
        if kind == "found":
            case, arrow, quotes = rest.partition(" => ")
            if not arrow or not case.strip():
                raise ValueError(f"line {number}: a found case is «text => quote | quote…»")
            found.append((case.strip(), [q.strip() for q in quotes.split(" | ")]))
            continue
        if kind == "company":
            first, second = _words(number, rest, 2)
            entries += [("glued", len(first + second), _digest(first + second)),
                        ("split", len(first) + 1 + len(second), _digest(f"{first} {second}"))]
        elif kind == "prefix":
            first, *rest_words = _words(number, rest, least=2)
            entries += [("glued_digits", len(first + c), _digest(first + c)) for c in rest_words]
            entries += [("split_digits", len(first) + 1 + len(c), _digest(f"{first} {c}")) for c in rest_words]
        elif kind in ("distinct", "extension"):
            (name,) = _words(number, rest, 1)
            entries.append(("glued" if kind == "distinct" else "extension", len(name), _digest(name)))
        elif kind == "versioned":
            name, before, after = _words(number, rest, 3, names=1)
            if before not in _BEFORE or after not in _AFTER:
                raise ValueError(f"line {number}: the sides are {'/'.join(_BEFORE)} and {'/'.join(_AFTER)}")
            entries.append((f"versioned_{before}_{after}", len(name), _digest(name)))
        else:
            raise ValueError(f"line {number}: unknown kind {kind!r}")
    return entries, allowed, found


_FOLDED: dict[str, str] = {}


def _fold_one(char: str) -> str:
    # the pattern of 2026-12-07 ignored case the way ``re`` does: a few characters that are not
    # ASCII match an ASCII letter (the long s, the Kelvin sign, the two Turkish i); asked to ``re``
    # itself, once per character, so that nothing changes (RF-47)
    folded = _FOLDED.get(char)
    if folded is None:
        folded = next((letter for letter in "abcdefghijklmnopqrstuvwxyz"
                       if re.fullmatch(letter, char, re.IGNORECASE)), "\0")
        _FOLDED[char] = folded
    return folded


def _fold(text: str) -> str:
    """``text`` with one character for each: ASCII lowercased, what matches an ASCII letter ignoring
    case as that letter, any other character that is not ASCII as a NUL. Positions do not move,
    so a quote is cut from the original text."""

    if text.isascii():
        return text.lower()
    return "".join(c.lower() if c < "\x80" else _fold_one(c) for c in text)


#: the fingerprints of the list (spec 001, S-1): (shape, length of the candidate, fingerprint), in the
#: order of the priority. Generated from the private list (RF-51); nothing else about the names.
_TABLE: tuple[tuple[str, int, str], ...] = (
    ("glued", 10, "b2b452f81f336c6d4e552dbb139c4d28"),
    ("split", 11, "2cae3c6a482193764e02d1e5d5e17458"),
    ("glued_digits", 8, "77dbd9a9f66e1d48d5d2e3dbed01feaf"),
    ("glued_digits", 8, "3b2a9fb6ec32156c3b903294dcc5e4b1"),
    ("glued_digits", 9, "6f45d1d3222fab8d7fd6885f0e63002e"),
    ("glued_digits", 7, "e0ef99666549e32e5e122d00520bf063"),
    ("glued_digits", 7, "70b0c9b0bdb9a8e4703cedd4351db5cf"),
    ("glued_digits", 6, "76679f02a37c8d4dcea650430dc31c91"),
    ("glued_digits", 10, "00f36639011bf518ffe90ee60efc7387"),
    ("split_digits", 9, "b38ffcb8b2ef56dd9d0ae7e6d9328dd5"),
    ("split_digits", 9, "9d2fe3f698a6769dee84b806d10286c7"),
    ("split_digits", 10, "8a53fc54fe69fcd164edbe5a01aa163a"),
    ("split_digits", 8, "e936c3b78239cb99052cb9ca83d1c147"),
    ("split_digits", 8, "7f4f3bf7d4c31d213358652f4db708fa"),
    ("split_digits", 7, "e40e91ae60baeab481f6d6ad6e8943d0"),
    ("split_digits", 11, "181f1707d433d547287bbc9687fd4fc2"),
    ("glued", 6, "b76d3cff991b94c3fb4de1c84efa9141"),
    ("glued", 7, "f0e87a2a755eea4536d6efe3af4d3cfa"),
    ("glued", 7, "e9d9931310c8f96e7e357edca8ac2881"),
    ("glued", 6, "d42247e00057a067f9581d121d4ab764"),
    ("glued", 6, "a33cdf75e3a77ff8249240619031885f"),
    ("glued", 6, "40b9b175c89c2892a1dca0c75a9efd2d"),
    ("glued", 5, "2d5ee82a2f2f6560f8d159908c9bce45"),
    ("versioned_letter_alnum", 6, "659353384faa06ebba3f13b09e22c985"),
    ("versioned_letter_alnum", 6, "0e2e78a32aa623b81e13f3de6286da0f"),
    ("versioned_alnum_alnum", 3, "b604257892f6c012bf913cef1edd2d3a"),
    ("versioned_alnum_alnum", 3, "b266db9649984b4dd680ab7dd39fb64f"),
    ("versioned_letter_digit", 6, "b48ab14c941506c9e1ba8a0bdedf7292"),
    ("versioned_letter_digit", 7, "61c869b2a67e8b41363dee62342973a0"),
    ("versioned_letter_none", 9, "f827cc03a5f44c2b4f691417e5410144"),
    ("versioned_letter_none", 9, "a88099f6d75d5d387eec340870c311f8"),
    ("versioned_letter_digit", 5, "76956eb7422f45e5939a4513480b6682"),
    ("versioned_letter_digit", 5, "652f63ca255038689793e1d4e7fd4dbf"),
    ("versioned_letter_digit", 5, "9098b37c90b1f7f5d195965e52590274"),
    ("versioned_letter_digit", 5, "b453fb117ae5ace2cbb51e4859f2b20e"),
    ("versioned_letter_digit", 5, "7ed173517f9c69fc0c77c8dbb091ef3e"),
    ("extension", 9, "cda80c9de9662b2a4ae5cbf22756efc2"),
    ("extension", 6, "40b4dc3b07c9072999e27fc34623c303"),
    ("extension", 4, "d7a4d62afd8c16a3066e5ffddfee29ff"),
    ("extension", 4, "237782875dadba441348972cd9ef619a"),
    ("extension", 3, "49bf43cfff24d2e86381560fb3cb17d4"),
    ("extension", 4, "4fb5c73e5366ba7e673783d264c6c701"),
    ("extension", 3, "027bd14fb78fd9ca8ef115c6136f1d7b"),
    ("extension", 5, "652f63ca255038689793e1d4e7fd4dbf"),
    ("extension", 5, "9098b37c90b1f7f5d195965e52590274"),
    ("extension", 5, "b453fb117ae5ace2cbb51e4859f2b20e"),
    ("extension", 6, "9e5a55a6743b51ade82d2cfddb668f06"),
    ("extension", 3, "d7363b68eac3c47a8501b9b6166266f1"),
    ("extension", 3, "46979ed79f4a469a49573477acb946fe"),
    ("extension", 4, "a65a0c5a6988bc6ceed7727276799fac"),
)



def sample() -> str:
    """A made-up name that the check forbids like a real one, always the same (spec 001, RF-48).

    For the tests of the programs: write it into a file of a temporary folder and check that
    ``violations`` finds it, in any case, also inside another word, in a path or in the metadata of an
    image or a PDF. It is no name of the company, of any program or of geotechnics. Never write it
    into a versioned file: the check finds it there like any name."""

    # in two pieces, so that this module does not find itself; made up, so the pieces refer to nothing
    return "Zorba" + "quintex"


#: the sample goes through the same table as the real names, after them
_SAMPLE_ENTRY = ("glued", len(sample()), _digest(sample().lower()))

#: what the search uses: the table, the sample and, inside ``_extra``, made-up names of a test
_entries: list[tuple[str, int, str]] = [*_TABLE, _SAMPLE_ENTRY]
_index: dict | None = None

_LETTERS = frozenset("abcdefghijklmnopqrstuvwxyz")
_DIGITS = frozenset("0123456789")
_DIGIT_BYTES = frozenset(b"0123456789")
_RUN = re.compile(r"[a-z0-9]+")
#: inside a run, where a versioned name may also start: after a digit (no letter before)
_AFTER_DIGIT = re.compile(r"(?<=[0-9])[a-z0-9]")
#: where an extension may start: after a dot, with its run
_AFTER_DOT = re.compile(r"\.([a-z0-9]+)")
#: a separator between a letter and a letter or digit: where a split name may be
_SPLIT_AT = re.compile(rf"(?<=[a-z])[{re.escape(_SEPARATORS)}](?=[a-z0-9])")


def _lookup() -> dict:
    """The live entries by where their windows are cut: ``anywhere`` (glued, glued with digits),
    ``versioned``, ``extension`` and ``split``, each as {length: {fingerprint: [(shape, priority)]}};
    ``versioned_shapes``, {length: the versioned shapes of that length}; and ``lengths``."""

    global _index
    if _index is None:
        index = {"anywhere": {}, "versioned": {}, "extension": {}, "split": {}, "versioned_shapes": {}}
        for priority, (shape, length, fingerprint) in enumerate(_entries):
            group = ("anywhere" if shape.startswith("glued") else "split" if shape.startswith("split")
                     else "extension" if shape == "extension" else "versioned")
            index[group].setdefault(length, {}).setdefault(bytes.fromhex(fingerprint), []).append((shape, priority))
            if group == "versioned":
                index["versioned_shapes"].setdefault(length, set()).add(shape)
        # the lengths of the windows cut inside a run, shortest first
        index["lengths"] = sorted(set(index["anywhere"]) | set(index["versioned"]))
        _RUNS.clear()
        _index = index
    return _index


@contextlib.contextmanager
def _extra(text: str):
    """Inside, the search also knows the names of ``text``, a list in the format of the private one,
    after those of the table; afterwards, only the table again, also after an error (RF-49, rule 5)."""

    global _entries, _index
    saved = _entries
    _entries = saved + _parse(text)[0]
    _index = None
    try:
        yield
    finally:
        _entries, _index = saved, None


def _fingerprint(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()[:16]


#: what a run of letters and digits holds, by its bytes: a word repeats all over a repository, so
#: each one is fingerprinted once. Emptied whenever the entries change.
_RUNS: dict[bytes, list[tuple[int, int, str, int]]] = {}


def _versioned_fits(shape: str, offset: int, length: int, word: bytes) -> bool:
    """Whether a versioned name of ``shape`` may be at ``offset`` of ``word``, a whole run: the
    start given has no letter before it; ask the rest before any fingerprint."""

    _, before, after = shape.split("_")
    if before == "alnum" and offset:
        return False  # a digit before it
    end = offset + length
    if after == "alnum":
        return end == len(word)
    if after == "digit":
        return end == len(word) or word[end] not in _DIGIT_BYTES
    return True


def _run_hits(word: bytes, index: dict) -> list[tuple[int, int, str, int]]:
    """(offset, length, shape, priority) of every glued and versioned name in ``word``, a whole run
    of letters and digits (folded); the digits that a glued name with digits takes after the run
    are added by the caller, from the original text."""

    sha = hashlib.sha256
    size = len(word)
    anywhere, versioned = index["anywhere"], index["versioned"]
    # where a versioned name may start: the start of the run, and after a digit inside it
    starts = [0, *(i for i in range(1, size) if word[i - 1] in _DIGIT_BYTES)] if versioned else []
    hits = []
    for length in index["lengths"]:
        if size < length:
            break
        glued, numbered = anywhere.get(length), versioned.get(length)
        prints = None
        if glued and numbered:
            # the hot loop: every window of the run, so a comprehension and nothing else; its
            # fingerprints serve the versioned names of the same length too
            prints = [sha(word[s:s + length]).digest()[:16] for s in range(size - length + 1)]
            for offset in [i for i, p in enumerate(prints) if p in glued]:
                hits += [(offset, length, shape, priority) for shape, priority in glued[prints[offset]]]
        elif glued:
            for offset in [s for s in range(size - length + 1) if sha(word[s:s + length]).digest()[:16] in glued]:
                hits += [(offset, length, shape, priority)
                         for shape, priority in glued[_fingerprint(word[offset:offset + length])]]
        if numbered:
            # first the places where some versioned shape of this length may be, without any
            # fingerprint; then the fingerprint, and the shape of what it finds checked again
            places = set()
            for shape in index["versioned_shapes"][length]:
                _, before, after = shape.split("_")
                base = [0] if before == "alnum" else starts
                if after == "alnum":
                    places.update(o for o in base if o + length == size)
                elif after == "digit":
                    places.update(o for o in base if o + length == size or
                                  (o + length < size and word[o + length] not in _DIGIT_BYTES))
                else:
                    places.update(o for o in base if o + length <= size)
            for offset in sorted(places):
                fingerprint = prints[offset] if prints is not None else _fingerprint(word[offset:offset + length])
                hits += [(offset, length, shape, priority) for shape, priority in numbered.get(fingerprint, ())
                         if _versioned_fits(shape, offset, length, word)]
    return hits


def _find(text: str) -> list[tuple[int, int]]:
    """(start, end) of every forbidden name in ``text``, left to right and never overlapping: at the
    same place, the entry that comes first in the list, as the alternation of 2026-12-07 did
    (RF-47). Every window that may be a name is fingerprinted and looked up, each word once; the
    quote is ``text[start:end]``. No name crosses a line end, so a whole file can go at once."""

    index = _lookup()
    folded = _fold(text)
    data = folded.encode("ascii")
    size = len(folded)
    found: list[tuple[int, int, int]] = []  # (start, priority, end)

    def digits_after(end: int) -> int:
        while end < size and text[end].isdecimal():  # \d of re: any decimal digit (Unicode Nd)
            end += 1
        return end

    for run in _RUN.finditer(folded) if index["lengths"] else ():
        first, last = run.span()
        if last - first < index["lengths"][0]:
            continue
        word = data[first:last]
        hits = _RUNS.get(word)
        if hits is None:
            hits = _run_hits(word, index)
            if len(word) <= 64:  # a word repeats; a long blob does not, and would only fill memory
                if len(_RUNS) >= 200_000:
                    _RUNS.clear()
                _RUNS[word] = hits
        for offset, length, shape, priority in hits:
            start = first + offset
            end = start + length
            found.append((start, priority, digits_after(end) if shape == "glued_digits" else end))
    if index["extension"]:
        for word in _AFTER_DOT.finditer(folded):
            start, end = word.span(1)
            table = index["extension"].get(end - start)  # nothing alphanumeric after: the whole run
            if table:
                for _shape, priority in table.get(_fingerprint(data[start:end]), ()):
                    found.append((start - 1, priority, end))
    if index["split"]:
        for at in _SPLIT_AT.finditer(folded):
            separator = at.start()
            start = separator
            while start > 0 and folded[start - 1] in _LETTERS:
                start -= 1  # the first half: all the letters before the separator, none before it
            head = data[start:separator] + b" "
            for length, table in index["split"].items():
                tail = length - len(head)
                if tail < 1 or separator + 1 + tail > size:
                    continue
                for shape, priority in table.get(_fingerprint(head + data[separator + 1:separator + 1 + tail]), ()):
                    end = separator + 1 + tail
                    found.append((start, priority, digits_after(end) if shape == "split_digits" else end))
    chosen, cursor = [], 0
    for start, _priority, end in sorted(found):
        if start >= cursor:
            chosen.append((start, end))
            cursor = end
    return chosen


#: binary by extension, whatever their first bytes say
_BINARY = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ico", ".pdf", ".h5", ".dxf", ".zip", ".xlsx"}

# ------------------------------------------------------------ which files (RF-20, edge cases)

_SKIP_DIRS = {".git", ".venv", "venv", "build", "dist", "__pycache__", ".pytest_cache", ".pyvista"}


def versioned_files(root: Path) -> tuple[list[Path], str]:
    """(files, how they were listed): what git versions or would version (tracked and new, not
    ignored); without git, the working tree without its usual caches, and it says so."""

    try:
        done = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--cached", "--others",
                               "--exclude-standard"], capture_output=True)
    except OSError:
        done = None
    if done is not None and done.returncode == 0:
        names = [n for n in done.stdout.decode("utf-8", errors="replace").split("\0") if n]
        return [root / n for n in names if (root / n).is_file()], "git"
    found = []
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in _SKIP_DIRS and not d.endswith(".egg-info")]
        found += [Path(folder, f) for f in files]
    return sorted(found), "working tree (git not available)"


# ------------------------------------------------------------ what is in them (RF-20, RF-22)


def _decode(data: bytes) -> str:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def is_binary(path: Path, data: bytes) -> bool:
    return path.suffix.lower() in _BINARY or b"\0" in data[:8192]


def names_in_text(text: str) -> list[tuple[int, str]]:
    """(line, name) for every forbidden name in ``text``; CRLF counts as one line end."""

    # the whole text at once (no name crosses a line end), then each name to its line
    ends, position = [], 0
    for line in text.splitlines(keepends=True):
        position += len(line)
        ends.append(position)
    return [(bisect.bisect_right(ends, start) + 1, text[start:end]) for start, end in _find(text)]


def _text(data: bytes) -> str:
    """Bytes as text for the search: the NUL bytes out, so that UTF-16 text (EXIF fields of
    Windows, PDF strings) reads like the rest; every byte maps to one character."""

    return data.replace(b"\0", b"").decode("latin-1")


def _inflate(data: bytes) -> bytes | None:
    try:
        return zlib.decompressobj().decompress(data)
    except zlib.error:
        return None


def _png_fields(data: bytes) -> list[tuple[str, str]]:
    fields, pos = [], 8
    while pos + 8 <= len(data):
        size, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + size]
        pos += 12 + size
        if kind not in (b"tEXt", b"zTXt", b"iTXt"):
            continue
        keyword, _, rest = body.partition(b"\0")
        if kind == b"zTXt":
            rest = _inflate(rest[1:]) or b""
        elif kind == b"iTXt":
            compressed = rest[:1] == b"\1"
            rest = rest[2:].split(b"\0", 2)[-1]  # after the language and the translated keyword
            rest = (_inflate(rest) or b"") if compressed else rest
        fields.append((f"PNG {kind.decode()} {keyword.decode('latin-1')}", _text(rest)))
    return fields


def _jpeg_fields(data: bytes) -> list[tuple[str, str]]:
    fields, pos = [], 2
    while pos + 4 <= len(data) and data[pos] == 0xFF:
        marker = data[pos + 1]
        if marker in (0xD9, 0xDA):  # end, or the start of the image data
            break
        if marker == 0x01 or 0xD0 <= marker <= 0xD7:  # markers without a body
            pos += 2
            continue
        size = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        body = data[pos + 4:pos + 2 + size]
        pos += 2 + size
        if marker == 0xFE:
            fields.append(("JPEG comment", _text(body)))
        elif 0xE0 <= marker <= 0xEF:  # APP0..APP15: JFIF, EXIF, XMP, ICC...
            fields.append((f"JPEG APP{marker - 0xE0}", _text(body)))
    return fields


# the dictionary of one object: from its "obj" to its "stream", never across another "obj"
_PDF_STREAM = re.compile(rb"\d+\s+\d+\s+obj((?:(?!\bobj\b).)*?)stream\r?\n", re.DOTALL)
_PDF_METADATA = re.compile(rb"/Type\s*/Metadata\b")
_PDF_OBJSTM = re.compile(rb"/Type\s*/ObjStm\b")
_PDF_FILTER = re.compile(rb"/Filter\s*(/[A-Za-z0-9]+|\[[^\]]*\])")


def _pdf_fields(data: bytes) -> tuple[list[tuple[str, str]], list[str]]:
    """The raw file (its Info dictionary and anything not compressed), and the metadata and
    object streams inflated (the Info dictionary may live in an object stream). A metadata or
    object stream compressed some other way is a warning (RF-28)."""

    fields, warnings = [("PDF", _text(data))], []
    for match in _PDF_STREAM.finditer(data):
        dictionary = match.group(1)
        kind = ("metadata stream" if _PDF_METADATA.search(dictionary) else
                "object stream" if _PDF_OBJSTM.search(dictionary) else None)
        if kind is None:
            continue
        end = data.find(b"endstream", match.end())
        body = data[match.end():end if end >= 0 else len(data)]
        found = _PDF_FILTER.search(dictionary)
        if found is None:
            continue  # not compressed: already in the raw file
        if found.group(1) != b"/FlateDecode":
            warnings.append(f"a PDF {kind} compressed with {found.group(1).decode('latin-1')} could not be read")
            continue
        inflated = _inflate(body)
        if inflated is None:
            warnings.append(f"a PDF {kind} could not be inflated")
            continue
        fields.append((f"PDF {kind}", _text(inflated)))
    return fields, warnings


def binary_metadata(path: Path, data: bytes) -> tuple[list[tuple[str, str]], list[str]]:
    """(field, text) pairs of the text metadata of an image or a PDF, and warnings (RF-22, RF-28).

    PNG: its tEXt, zTXt and iTXt chunks. JPEG: its comment and APPn segments (EXIF, XMP). PDF:
    see ``_pdf_fields``. Standard library only (no new dependency). Other binaries: nothing; their
    name and path are checked by the caller."""

    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return _png_fields(data), []
    if data.startswith(b"\xff\xd8"):
        return _jpeg_fields(data), []
    if data.startswith(b"%PDF") or path.suffix.lower() == ".pdf":
        return _pdf_fields(data)
    return [], []


def violations(root: Path, files: list[Path], metadata=lambda path, data: ([], [])) -> tuple[list[str], list[str]]:
    """(problems, warnings) of ``files``, every one under ``root``.

    ``metadata(path, data)`` gives the (field, text) pairs of a binary file and the warnings it
    raises (RF-22, RF-28): pass ``binary_metadata``. Without it, binary files are checked by their
    name and path only (RF-41)."""

    problems, warnings = [], []
    for path in files:
        relative = path.relative_to(root).as_posix()
        for start, end in _find(relative):
            problems.append(f"{relative}: (path) {relative[start:end]}")
        data = path.read_bytes()
        if is_binary(path, data):
            fields, warned = metadata(path, data)
            warnings += [f"{relative}: {w}" for w in warned]
            for field, text in fields:
                for start, end in _find(text):
                    problems.append(f"{relative}: ({field}) {text[start:end]}")
            continue
        problems += [f"{relative}:{line}: {name}" for line, name in names_in_text(_decode(data))]
    return problems, warnings
