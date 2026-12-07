# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, rule 9 of AGENTS.md: no versioned file names the company of the
reference program or its programs (RF-20 to RF-22, RF-28).

The check itself, and the list of names assembled from fragments, live in
``ogr_coreblock.testing.rule9`` (RF-41, RF-42), so that OGR SupraBlock and OGR
InfraBlock run the same check on their own files. This file keeps the cases
that prove it, and runs it on this repository.

No name is written whole here either (RF-21): the cases build theirs from
fragments too.
"""

from __future__ import annotations

import struct
import tempfile
import zlib
from pathlib import Path

import ogr_coreblock.testing.rule9 as rule9_module
from ogr_coreblock.testing.rule9 import binary_metadata, names_in_text, versioned_files, violations

ROOT = Path(__file__).resolve().parent.parent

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


def test_the_module_that_assembles_the_list_does_not_carry_any_name_whole():
    # RF-21, RF-42: the list lives in one module of the package, built from fragments
    path = Path(rule9_module.__file__)
    assert path.parent.name == "testing" and path.parent.parent.name == "ogr_coreblock", path
    text = path.read_text(encoding="utf-8")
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
