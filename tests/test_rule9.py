# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, rule 9 of AGENTS.md: no versioned file names the company of the
reference program or its programs (RF-20 to RF-22, RF-28).

WHY THE NAMES ARE ASSEMBLED FROM FRAGMENTS. Written whole, this file would be
the one place in the tree still carrying them, and the test would have to
exempt itself (RF-21). Here no name is written whole, so nothing is exempt.
The list is the one the owner accepted on 2026-12-06 (decision S-1): the
company, its programs, and every file extension of its own found in the
material of ``../Referencias/``; it is not written anywhere else.

WHAT IS ALLOWED. The ordinary words of geotechnics that a program borrows
(dip, dips, slide, slides, sliding...) are allowed in any form (owner's
decision of 2026-12-06). So a program named after such a word only counts
with its version glued to it, and an extension made of such a word (the
bare ones of the stereonet program) is not forbidden: ``joint.dip`` is code.

THREE FAMILIES (case is ignored):

1. the company, also with a space, hyphen, underscore or dot between its two
   halves;
2. each program as a proper name: the distinctive ones anywhere, even inside
   another word or a path; the ones made of a short or ordinary word only
   with their version glued to them;
3. each file extension of its own, as ``.ext`` not followed by a letter or a
   digit.

Text is read as UTF-8 and, when it is not, as cp1252; the name and the path
of every file are checked too; binary files are checked by name and path and,
for images and PDF, by their text metadata.
"""

from __future__ import annotations

import os
import re
import struct
import subprocess
import tempfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ------------------------------------------------------------ the names, from fragments (RF-21)

_SEP = r"[ \-_.]"
_R = "r" + "oc"
_COMPANY = rf"{_R}(?:{'sci' + 'ence'})|(?<![a-z]){_R}{_SEP}(?:{'sci' + 'ence'})"
# distinctive halves that follow the company's prefix: slope, plane, topple, fall, data, lab, support
_SUFFIXES = ("slo" + "pe", "pla" + "ne", "top" + "ple", "fa" + "ll", "da" + "ta", "la" + "b", "sup" + "port")
_PREFIXED = (rf"{_R}(?:{'|'.join(_SUFFIXES)})\d*"
             rf"|(?<![a-z]){_R}{_SEP}(?:{'|'.join(_SUFFIXES)})\d*")
# distinctive names, anywhere
_DISTINCT = ("s" + "wedge", "un" + "wedge", "c" + "pillar", "rs" + "pile", "rs" + "wall", "rs" + "data",
             "rs" + "log")
# names made of a short or ordinary word: only with the version glued to them
_VERSIONED = (r"(?<![a-z])" + "sli" + r"de[23](?![0-9a-z])",
              r"(?<![a-z0-9])" + "r" + r"s[23](?![0-9a-z])",
              r"(?<![a-z])" + "pha" + r"se2(?![0-9])",
              r"(?<![a-z])" + "settl" + r"e3(?![0-9])",
              r"(?<![a-z])" + "exam" + r"ine[23]d",
              r"(?<![a-z])" + "di" + r"ps[5-9](?![0-9])")
# their own file extensions, seen in the reference material
_EXTENSIONS = ("rocslo" + "pe2", "roc" + "slo", "rt" + "op", "sw" + "d7", "sw" + "d", "we" + "g5", "we" + "g",
               "dip" + "s6", "dip" + "s7", "dip" + "s8", "dip" + "svs", "dw" + "p", "fe" + "z", "sl" + "df")

FORBIDDEN = re.compile(
    "|".join([_COMPANY, _PREFIXED, *_DISTINCT, *_VERSIONED,
              r"\.(?:" + "|".join(_EXTENSIONS) + r")(?![a-z0-9])"]),
    re.IGNORECASE)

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

    return [(number, match.group(0))
            for number, line in enumerate(text.splitlines(), 1)
            for match in FORBIDDEN.finditer(line)]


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
    """(problems, warnings). ``metadata(path, data)`` gives the (field, text) pairs of a binary
    file and the warnings it raises (RF-22, RF-28)."""

    problems, warnings = [], []
    for path in files:
        relative = path.relative_to(root).as_posix()
        for match in FORBIDDEN.finditer(relative):
            problems.append(f"{relative}: (path) {match.group(0)}")
        data = path.read_bytes()
        if is_binary(path, data):
            fields, warned = metadata(path, data)
            warnings += [f"{relative}: {w}" for w in warned]
            for field, text in fields:
                for match in FORBIDDEN.finditer(text):
                    problems.append(f"{relative}: ({field}) {match.group(0)}")
            continue
        problems += [f"{relative}:{line}: {name}" for line, name in names_in_text(_decode(data))]
    return problems, warnings


# ------------------------------------------------------------ T13: text and paths (RF-20, RF-21)


def _company(sep: str = "") -> str:
    return "Roc" + sep + "science"


def _program(name: str) -> str:
    return {"slope": "Roc" + "Slope2", "wedge": "Un" + "Wedge", "small": "S" + "wedge",
            "stereo": "Dip" + "s8", "fe": "R" + "S2"}[name]


def _write(folder: Path, relative: str, content: bytes | str) -> Path:
    path = folder / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, str):
        content = content.encode("utf-8")
    path.write_bytes(content)
    return path


def test_each_family_is_found_in_text_and_in_paths():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        files = [
            _write(folder, "a.md", f"intro\nmade with {_company()} software\n"),
            _write(folder, "b.md", f"one\ntwo\n{_company('-').upper()} and {_company(' ')}\n"),
            _write(folder, "c.py", f"# compare with {_program('slope')}\nx = '{_program('wedge').lower()}'\n"),
            _write(folder, "d.txt", f"open model.{'we' + 'g5'} then model.{'sw' + 'd7'}, then end\r\nok\r\n"),
            _write(folder, f"copied/{_program('small')}/case.txt", "nothing inside\n"),
            _write(folder, "e.txt", f"the old {_program('stereo')} and {_program('fe')} files\n"),
            _write(folder, "f.txt", f"prefix{_program('wedge')}suffix\n"),  # inside another word
        ]
        problems, _ = violations(folder, files)
    assert problems == [
        f"a.md:2: {_company()}",
        f"b.md:3: {_company('-').upper()}",
        f"b.md:3: {_company(' ')}",
        f"c.py:1: {_program('slope')}",
        f"c.py:2: {_program('wedge').lower()}",
        f"d.txt:1: .{'we' + 'g5'}",
        f"d.txt:1: .{'sw' + 'd7'}",
        f"copied/{_program('small')}/case.txt: (path) {_program('small')}",
        f"e.txt:1: {_program('stereo')}",
        f"e.txt:1: {_program('fe')}",
        f"f.txt:1: {_program('wedge')}",
    ], problems


def test_the_ordinary_words_of_geotechnics_are_allowed():
    text = ("The dip and dip direction of each joint; the block slides; sliding along the dips;\n"
            "slide, slides, Slide; a planar slide 2 m long; joint.dip = 45; plane.dips; the plane dips 8 degrees;\n"
            "a croc slope; proc data; run wedge analysis; Hoek's wedge; the phase 2 of the plan;\n"
            "settle 3 mm; examine 3D views; a RS232 port; ogr_coreblock.geometry\n")
    assert names_in_text(text) == [], names_in_text(text)


def test_cp1252_text_is_read_too():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        path = _write(folder, "old.txt", f"caf\xe9 con {_company()}\r\n".encode("cp1252"))
        problems, _ = violations(folder, [path])
    assert problems == [f"old.txt:1: {_company()}"], problems


def test_this_file_does_not_carry_any_name_whole():
    text = Path(__file__).read_text(encoding="utf-8")
    assert names_in_text(text) == [], names_in_text(text)


def test_the_listing_uses_git_and_falls_back_to_the_tree():
    files, how = versioned_files(ROOT)
    assert how == "git", how
    assert ROOT / "AGENTS.md" in files
    assert not any(".venv" in f.parts for f in files)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        _write(folder, "a.txt", "x")
        _write(folder, ".venv/lib.py", "x")
        files, how = versioned_files(folder)
    assert how == "working tree (git not available)", how
    assert [f.name for f in files] == ["a.txt"], files


# ------------------------------------------------------------ T14: binary files (RF-22, RF-28)


def _png(*chunks: tuple[bytes, bytes]) -> bytes:
    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    header = chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0))
    pixels = chunk(b"IDAT", zlib.compress(b"\x00\x00"))
    return b"\x89PNG\r\n\x1a\n" + header + b"".join(chunk(k, b) for k, b in chunks) + pixels + chunk(b"IEND", b"")


def _jpeg(comment: bytes, app1: bytes = b"") -> bytes:
    def segment(marker: int, body: bytes) -> bytes:
        return bytes([0xFF, marker]) + struct.pack(">H", len(body) + 2) + body

    return b"\xff\xd8" + segment(0xFE, comment) + (segment(0xE1, app1) if app1 else b"") + b"\xff\xda\x00\x02\xff\xd9"


def _pdf(info_title: bytes, metadata: bytes = b"", metadata_filter: bytes = b"/FlateDecode",
         in_object_stream: bool = False) -> bytes:
    parts = [b"%PDF-1.7\n1 0 obj << /Type /Catalog /Pages 2 0 R /Metadata 4 0 R >> endobj\n",
             b"2 0 obj << /Type /Pages /Kids [] /Count 0 >> endobj\n"]
    info = b"<< /Title (" + info_title + b") /Producer (test) >>"
    if in_object_stream:
        body = zlib.compress(b"3 0 " + info)
        parts.append(b"5 0 obj << /Type /ObjStm /N 1 /First 4 /Filter /FlateDecode /Length "
                     + str(len(body)).encode() + b" >>\nstream\n" + body + b"\nendstream endobj\n")
    else:
        parts.append(b"3 0 obj " + info + b" endobj\n")
    if metadata:
        body = zlib.compress(metadata) if metadata_filter == b"/FlateDecode" else metadata
        parts.append(b"4 0 obj << /Type /Metadata /Subtype /XML /Filter " + metadata_filter + b" /Length "
                     + str(len(body)).encode() + b" >>\nstream\n" + body + b"\nendstream endobj\n")
    return b"".join(parts) + b"trailer << /Root 1 0 R /Info 3 0 R >>\n%%EOF\n"


def test_names_in_image_and_pdf_metadata_are_found_and_named_by_field():
    name = _company().encode()
    clean = b"OGR CoreBlock"
    cases = {
        "text.png": _png((b"tEXt", b"Software\0" + name)),
        "compressed.png": _png((b"zTXt", b"Comment\0\0" + zlib.compress(b"made in " + name))),
        "international.png": _png((b"iTXt", b"Author\0\x01\0es\0\0" + zlib.compress(name))),
        "comment.jpg": _jpeg(b"exported from " + name),
        "exif.jpg": _jpeg(b"ok", b"Exif\0\0" + name),
        "info.pdf": _pdf(name),
        "utf16.pdf": _pdf(b"\xfe\xff" + name.decode().encode("utf-16-be")),
        "objstm.pdf": _pdf(name, in_object_stream=True),  # compressed: not in the raw bytes
        "xmp.pdf": _pdf(clean, b"<x:xmpmeta><dc:creator>" + name + b"</dc:creator></x:xmpmeta>"),
    }
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        files = [_write(folder, relative, data) for relative, data in cases.items()]
        problems, warnings = violations(folder, files, binary_metadata)
    company = _company()
    assert problems == [
        f"text.png: (PNG tEXt Software) {company}",
        f"compressed.png: (PNG zTXt Comment) {company}",
        f"international.png: (PNG iTXt Author) {company}",
        f"comment.jpg: (JPEG comment) {company}",
        f"exif.jpg: (JPEG APP1) {company}",
        f"info.pdf: (PDF) {company}",
        f"utf16.pdf: (PDF) {company}",
        f"objstm.pdf: (PDF object stream) {company}",
        f"xmp.pdf: (PDF metadata stream) {company}",
    ], problems
    assert warnings == [], warnings


def test_clean_binaries_pass_and_an_unreadable_pdf_metadata_is_a_warning():
    clean = b"OGR CoreBlock"
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        files = [_write(folder, "a.png", _png((b"tEXt", b"Software\0" + clean))),
                 _write(folder, "b.jpg", _jpeg(clean)),
                 _write(folder, "c.pdf", _pdf(clean, b"<x:xmpmeta/>")),
                 _write(folder, "d.pdf", _pdf(clean, b"LZW bytes nobody reads here", b"/LZWDecode"))]
        problems, warnings = violations(folder, files, binary_metadata)
    assert problems == [], problems
    assert warnings == ["d.pdf: a PDF metadata stream compressed with /LZWDecode could not be read"], warnings


def test_no_versioned_file_names_them():
    files, _ = versioned_files(ROOT)
    problems, warnings = violations(ROOT, files, binary_metadata)
    for warning in warnings:  # RF-28: said, not passed in silence
        print("warning (rule 9):", warning)
    assert not problems, "\n".join(problems)
