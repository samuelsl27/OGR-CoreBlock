# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, rule 9 of AGENTS.md: no versioned file names the company of the
reference program or its programs (RF-20 to RF-22, RF-28, RF-47 to RF-51).

The check itself, and the list of names as fingerprints, live in
``ogr_coreblock.testing.rule9`` (RF-41, RF-42), so that OGR SupraBlock and OGR
InfraBlock run the same check on their own files. This file keeps the cases
that prove it, and runs it on this repository.

No real name is written here, whole or in pieces (RF-21, RF-49): the cases use
made-up names that go through the same search (``INVENTED``, ``sample()``).
The real ones are proven against the private list, where it is (RF-51).
"""

from __future__ import annotations

import hashlib
import random
import re
import struct
import tempfile
import time
import unittest
import zlib
from pathlib import Path

import ogr_coreblock.testing.rule9 as rule9_module
from ogr_coreblock.testing.rule9 import binary_metadata, names_in_text, versioned_files, violations

ROOT = Path(__file__).resolve().parent.parent

#: the times of the RNF «Tiempo de la regla 9» (cambio del 2026-12-08): at the end, on their own
TIMED = (
    "test_the_whole_repository_is_checked_in_less_than_three_seconds",
    "test_a_million_characters_without_a_separator_in_less_than_ten_seconds",
)

# ------------------------------------------------------------ T13: text and paths (RF-20, RF-21)


def _write(folder: Path, relative: str, content: bytes | str) -> Path:
    path = folder / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, str):
        content = content.encode("utf-8")
    path.write_bytes(content)
    return path


def test_each_family_is_found_in_text_and_in_paths():
    with tempfile.TemporaryDirectory() as tmp, rule9_module._extra(INVENTED):
        folder = Path(tmp)
        files = [
            _write(folder, "a.md", "intro\nmade with Zorbex software\n"),
            _write(folder, "b.md", "one\ntwo\nZOR-BEX and Zor bex\n"),
            _write(folder, "c.py", "# compare with Kelram2\nx = 'quodle'\n"),
            _write(folder, "d.txt", "open model.zqx then model.ZQX, then end\r\nok\r\n"),
            _write(folder, "copied/Smorgle/case.txt", "nothing inside\n"),
            _write(folder, "e.txt", "the old frob2 and gnu3 files\n"),
            _write(folder, "f.txt", "prefixQuodlesuffix\n"),  # inside another word
        ]
        problems, _ = violations(folder, files)
    assert problems == [
        "a.md:2: Zorbex",
        "b.md:3: ZOR-BEX",
        "b.md:3: Zor bex",
        "c.py:1: Kelram2",
        "c.py:2: quodle",
        "d.txt:1: .zqx",
        "d.txt:1: .ZQX",
        "copied/Smorgle/case.txt: (path) Smorgle",
        "e.txt:1: frob2",
        "e.txt:1: gnu3",
        "f.txt:1: Quodle",
    ], problems


def test_the_ordinary_words_of_geotechnics_and_software_are_allowed():
    # only plain words here: the cases that exist because they look like a real name are in the
    # private list (RF-49, RF-51)
    text = ("The dip and dip direction of each joint; the block slides; sliding along the dips;\n"
            "slide, slides, Slide; a planar slide; joint.dip = 45; plane.dips; the plane dips steeply;\n"
            "run wedge analysis; Hoek's wedge; the slope, the plane and the support; data; settings;\n"
            "phase, settle, examine; ogr_coreblock.geometry\n")
    assert names_in_text(text) == [], names_in_text(text)


def test_cp1252_text_is_read_too():
    sample = rule9_module.sample()
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        path = _write(folder, "old.txt", f"caf\xe9 con {sample}\r\n".encode("cp1252"))
        problems, _ = violations(folder, [path])
    assert problems == [f"old.txt:1: {sample}"], problems


def test_this_file_makes_no_reference():
    text = Path(__file__).read_text(encoding="utf-8")
    assert names_in_text(text) == [], names_in_text(text)


def test_the_module_that_keeps_the_list_makes_no_reference():
    # RF-21, RF-42: the list lives in one module of the package, as fingerprints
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
    sample = rule9_module.sample()
    name = sample.encode()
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
    assert problems == [
        f"text.png: (PNG tEXt Software) {sample}",
        f"compressed.png: (PNG zTXt Comment) {sample}",
        f"international.png: (PNG iTXt Author) {sample}",
        f"comment.jpg: (JPEG comment) {sample}",
        f"exif.jpg: (JPEG APP1) {sample}",
        f"info.pdf: (PDF) {sample}",
        f"utf16.pdf: (PDF) {sample}",
        f"objstm.pdf: (PDF object stream) {sample}",
        f"xmp.pdf: (PDF metadata stream) {sample}",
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


# ------------------------------------------------------------ T34: the list as fingerprints (RF-47, RF-49)

#: a made-up list in the format of the private one (RF-49): none of these words is a real name
INVENTED = """\
# a made-up list: one entry of every shape
company zor bex

prefix kel ram tun
distinct quodle
distinct smorgle
distinct zorbexqu
versioned frob2 letter alnum
versioned gnu3 alnum alnum
versioned blat5 letter digit
versioned wibble2d letter none
extension zqx
allowed the frob 2 and the gnu 3 of a skel ram
found made with Zorbex and ZOR-BEX => Zorbex | ZOR-BEX
"""


def test_the_list_gives_one_fingerprint_per_shape_in_the_order_of_its_lines():
    entries, allowed, found = rule9_module._parse(INVENTED)
    d = rule9_module._digest
    assert entries == [
        ("glued", 6, d("zorbex")), ("split", 7, d("zor bex")),
        ("glued_digits", 6, d("kelram")), ("glued_digits", 6, d("keltun")),
        ("split_digits", 7, d("kel ram")), ("split_digits", 7, d("kel tun")),
        ("glued", 6, d("quodle")), ("glued", 7, d("smorgle")), ("glued", 8, d("zorbexqu")),
        ("versioned_letter_alnum", 5, d("frob2")), ("versioned_alnum_alnum", 4, d("gnu3")),
        ("versioned_letter_digit", 5, d("blat5")), ("versioned_letter_none", 8, d("wibble2d")),
        ("extension", 3, d("zqx")),
    ], entries
    assert allowed == ["the frob 2 and the gnu 3 of a skel ram"], allowed
    assert found == [("made with Zorbex and ZOR-BEX", ["Zorbex", "ZOR-BEX"])], found
    # a fingerprint is 16 bytes of SHA-256, in hexadecimal, and nothing of the name
    assert len(d("zorbex")) == 32 and set(d("zorbex")) <= set("0123456789abcdef")


def test_a_line_of_the_list_that_is_not_understood_is_named_by_its_number():
    for text, number in (("# fine\n\ncompany zor\n", 3), ("distinct quodle\nwhatever x\n", 2),
                         ("versioned frob2 letter sideways\n", 1), ("distinct Quo-dle\n", 1),
                         ("found no arrow here\n", 1), ("prefix kel\n", 1)):
        try:
            rule9_module._parse(text)
        except ValueError as error:
            assert f"line {number}" in str(error), (text, error)
        else:
            raise AssertionError(f"not refused: {text!r}")


def test_folding_keeps_every_position_and_matches_like_the_old_pattern():
    # one character for one: what matches an ASCII letter ignoring case becomes that letter (also the
    # long s, the Kelvin sign and the two Turkish i); every other character that is not ASCII is \0
    text = "\u017f\u212a \u0130\u0131 Ab-\u00e9\u0663.Z9"
    folded = rule9_module._fold(text)
    assert len(folded) == len(text)
    assert folded == "sk ii ab-\0\0.z9", repr(folded)


# ------------------------------------------------------------ T35: the search by fingerprints (RF-47, RF-49)


def _quotes(text: str) -> list[str]:
    return [text[start:end] for start, end in rule9_module._find(text)]


def test_each_shape_matches_where_it_should_and_not_where_it_should_not():
    cases = {
        # glued, anywhere: also inside another word, in any case
        "made with Zorbex": ["Zorbex"], "xzorbexy": ["zorbex"], "preQUODLEsuf": ["QUODLE"],
        # split: one of the four separators, no letter before
        "ZOR-BEX, zor bex, zor_bex, Zor.Bex": ["ZOR-BEX", "zor bex", "zor_bex", "Zor.Bex"],
        "xzor bex": [], "2zor bex": ["zor bex"], "zor  bex": [], "zor/bex": [],
        # prefix: the digits after it are quoted, glued anywhere or split
        "Kelram12 and kel-tun3x": ["Kelram12", "kel-tun3"], "akel ram": [], "skelram": ["kelram"],
        # versioned, with what may come before and after
        "frob2": ["frob2"], "frob2x": [], "afrob2": [], "1frob2": ["frob2"], "frob23": [], "frob2.": ["frob2"],
        "gnu3": ["gnu3"], "1gnu3": [], "agnu3": [], "gnu3x": [],
        "blat5x": ["blat5"], "blat55": [], "xblat5": [],
        "wibble2dx": ["wibble2d"], "wibble2 d": [],
        # extension: after a dot, nothing alphanumeric after it
        "file.zqx": [".zqx"], "file.ZQX, ok": [".ZQX"], "file.zqx2": [], "zqx": [], "a .zqxs": [],
        # what case folding brings, as before: the Kelvin sign and the long s
        "\u212aelram": ["\u212aelram"], "\u017fmorgle and SMORGLE": ["\u017fmorgle", "SMORGLE"],
        # the digits of a prefix may be any decimal digit, as \d was
        "kelram\u0663\u0664x": ["kelram\u0663\u0664"],
        # two at once, one after the other, never overlapping
        "zorbexquodle": ["zorbex", "quodle"],
        # at the same place, the first of the list wins (the company before a longer distinct name)
        "zorbexqu": ["zorbex"],
    }
    with rule9_module._extra(INVENTED):
        got = {text: _quotes(text) for text in cases}
    assert got == cases, {t: g for t, g in got.items() if g != cases[t]}


def test_the_cases_of_the_list_give_what_they_say():
    _, allowed, found = rule9_module._parse(INVENTED)
    with rule9_module._extra(INVENTED):
        assert [_quotes(text) for text in allowed] == [[]]
        assert [(text, _quotes(text)) for text, _ in found] == found


def test_the_extra_names_go_away_afterwards_also_after_an_error():
    assert _quotes("Zorbex") == []
    with rule9_module._extra(INVENTED):
        assert _quotes("Zorbex") == ["Zorbex"]
    assert _quotes("Zorbex") == []
    try:
        with rule9_module._extra(INVENTED):
            raise KeyError("inside")
    except KeyError:
        pass
    assert _quotes("Zorbex") == []


# ------------------------------------------------------------ T37: the sample for the programs (RF-48)


def test_the_sample_is_always_the_same_made_up_name():
    sample = rule9_module.sample()
    assert isinstance(sample, str) and sample == rule9_module.sample()
    assert sample.isascii() and sample.isalpha() and len(sample) >= 8, sample


def test_the_sample_is_found_like_any_name_in_text_paths_and_metadata():
    sample = rule9_module.sample()
    assert _quotes(f"as the {sample} manual says") == [sample]
    assert _quotes(f"pre{sample.upper()}post") == [sample.upper()]
    assert _quotes(f"copied/{sample.lower()}/case.txt") == [sample.lower()]
    name = sample.encode()
    for path, data in (("a.png", _png((b"tEXt", b"Software\0" + name))), ("b.jpg", _jpeg(b"from " + name)),
                       ("c.pdf", _pdf(name)), ("d.pdf", _pdf(b"clean", b"<dc:creator>" + name + b"</dc:creator>"))):
        fields, _ = binary_metadata(Path(path), data)
        assert any(_quotes(text) for _, text in fields), path


# ------------------------------------------------------------ T39: the table and the private list (RF-50, RF-51)

#: RF-50: how many fingerprints of each shape the table has, and a checksum of the whole table in its
#: order (the order is the priority). A change of the list is approved by the owner and changes, in
#: the same commit, the table of rule9.py and these two values (the test of RF-51 prints them).
TABLE_COUNTS = {"glued": 8, "split": 1, "glued_digits": 7, "split_digits": 7, "versioned_letter_alnum": 2,
                "versioned_alnum_alnum": 2, "versioned_letter_digit": 7, "versioned_letter_none": 2,
                "extension": 14}
TABLE_CHECKSUM = "3d462a7055582a6ff737060efe484f64b9d85807f99eef8d421b85ddc0eb0979"

#: RF-51: the only readable copy of the list, outside every repository, on the owner's PC
PRIVATE_LIST = ROOT.parent / "Referencias" / "regla9-lista-privada.txt"


def _counts(table) -> dict[str, int]:
    counts: dict[str, int] = {}
    for shape, _length, _fingerprint in table:
        counts[shape] = counts.get(shape, 0) + 1
    return counts


def _checksum(table) -> str:
    return hashlib.sha256("\n".join(f"{s} {n} {h}" for s, n, h in table).encode("ascii")).hexdigest()


def test_the_table_has_not_changed_by_accident():
    table = rule9_module._TABLE
    assert _counts(table) == TABLE_COUNTS, _counts(table)
    assert set(TABLE_COUNTS) <= set(rule9_module._SHAPES), TABLE_COUNTS
    assert _checksum(table) == TABLE_CHECKSUM, _checksum(table)
    # the sample counts apart: it goes after the table, not in it
    assert rule9_module._SAMPLE_ENTRY not in table
    assert rule9_module._entries == [*table, rule9_module._SAMPLE_ENTRY]


def _private_list() -> str:
    if not PRIVATE_LIST.is_file():
        raise unittest.SkipTest(f"the private list of rule 9 is not at {PRIVATE_LIST}: it lives only on the "
                                "owner's PC, never in a repository (spec 001, RF-51)")
    return PRIVATE_LIST.read_text(encoding="utf-8")


def _table_to_paste(entries) -> str:
    rows = "".join(f'    ("{s}", {n}, "{h}"),\n' for s, n, h in entries)
    return (f"in ogr_coreblock/testing/rule9.py:\n_TABLE: tuple[tuple[str, int, str], ...] = (\n{rows})\n"
            f"in tests/test_rule9.py:\nTABLE_COUNTS = {_counts(entries)!r}\nTABLE_CHECKSUM = {_checksum(entries)!r}")


def test_the_table_is_that_of_the_private_list():
    entries, _, _ = rule9_module._parse(_private_list())
    assert entries == list(rule9_module._TABLE), (
        "the fingerprints of rule9.py are not those of the private list; if the list changed on "
        "purpose, with the owner's approval, paste this:\n" + _table_to_paste(entries))


def _examples(text: str) -> list[tuple[str, str]]:
    """(text, what it must quote) for every name of a list in the format of the private one: each
    shape written the way it is found. Generic: it knows the format, not the names."""

    examples = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        kind, *words = line.split()
        if kind == "company":
            first, second = words
            examples += [(f"x {first}{second} y", f"{first}{second}"),
                         (f"x{first.upper()}{second}y", f"{first.upper()}{second}")]
            examples += [(f"x {first}{sep}{second.upper()} y", f"{first}{sep}{second.upper()}") for sep in " -_."]
        elif kind == "prefix":
            first, *rest = words
            for word in rest:
                examples += [(f"pre{first}{word}12 y", f"{first}{word}12"), (f"x {first}-{word.upper()}3", f"{first}-{word.upper()}3")]
        elif kind == "distinct":
            examples += [(f"pre{words[0].upper()}post", words[0].upper()), (f"x {words[0]} y", words[0])]
        elif kind == "versioned":
            examples.append((f"x {words[0]} y", words[0]))
        elif kind == "extension":
            examples.append((f"model.{words[0]} y", f".{words[0]}"))
    return examples


def test_every_name_of_the_private_list_is_found_and_its_cases_give_what_they_say():
    text = _private_list()
    _, allowed, found = rule9_module._parse(text)
    examples = _examples(text)
    assert len(examples) > len(rule9_module._TABLE), len(examples)
    wrong = [(case, _quotes(case), quote) for case, quote in examples if _quotes(case) != [quote]]
    wrong += [(case, _quotes(case), []) for case in allowed if _quotes(case)]
    wrong += [(case, _quotes(case), quotes) for case, quotes in found if _quotes(case) != quotes]
    assert not wrong, "\n".join(f"{case!r}: found {got}, the list says {want}" for case, got, want in wrong)
    # and in paths, through violations: a folder named by each example
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        files = []
        for number, (case, quote) in enumerate(examples):
            relative = f"{number}/{quote}/case.txt" if not quote.startswith(".") else f"{number}/model{quote}"
            files.append(_write(folder, relative, "nothing inside\n"))
        problems, _ = violations(folder, files)
    want = [f"{number}/{quote}/case.txt: (path) {quote}" if not quote.startswith(".") else
            f"{number}/model{quote}: (path) {quote}" for number, (_, quote) in enumerate(examples)]
    assert sorted(problems) == sorted(want), sorted(set(want) ^ set(problems))


# ------------------------------------------------------------ T40: the same as the pattern of 2026-12-07 (RF-47, RF-51)

#: the constructions of the pattern of 2026-12-07, by shape: what may not come before and after
_PATTERN_BEFORE = {"letter": "(?<![a-z])", "alnum": "(?<![a-z0-9])"}
_PATTERN_AFTER = {"alnum": "(?![0-9a-z])", "digit": "(?![0-9])", "none": ""}


def _pattern(text: str) -> re.Pattern:
    """The pattern of 2026-12-07, built from a list in the format of the private one: the reference
    the search by fingerprints must match (RF-47). Generic: it knows the format, not the names."""

    separator = r"[ \-_.]"
    parts, extensions = [], []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        kind, *words = line.split()
        if kind == "company":
            first, second = map(re.escape, words)
            parts.append(rf"{first}(?:{second})|(?<![a-z]){first}{separator}(?:{second})")
        elif kind == "prefix":
            first, rest = re.escape(words[0]), "|".join(map(re.escape, words[1:]))
            parts.append(rf"{first}(?:{rest})\d*|(?<![a-z]){first}{separator}(?:{rest})\d*")
        elif kind == "distinct":
            parts.append(re.escape(words[0]))
        elif kind == "versioned":
            parts.append(_PATTERN_BEFORE[words[1]] + re.escape(words[0]) + _PATTERN_AFTER[words[2]])
        elif kind == "extension":
            extensions.append(re.escape(words[0]))
    if extensions:
        parts.append(r"\.(?:" + "|".join(extensions) + r")(?![a-z0-9])")
    return re.compile("|".join(parts), re.IGNORECASE)


def _corpus(text: str, count: int, seed: int) -> list[str]:
    """``count`` texts made of the names of the list: mixed case, the four separators, letters,
    digits, dots and characters of Unicode before, after and inside (the long s, the Kelvin sign,
    the Turkish i, digits that are not ASCII), and several names one after the other."""

    names = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        kind, *words = line.split()
        if kind == "company":
            names += [words[0] + words[1], *(words[0] + s + words[1] for s in " -_.")]
        elif kind == "prefix":
            names += [words[0] + w for w in words[1:]] + [words[0] + s + w for w in words[1:] for s in " -_."]
        elif kind == "extension":
            names += ["." + words[0], words[0]]
        elif kind in ("distinct", "versioned"):
            names.append(words[0])
    pieces = list("abkszAKSZ019.-_ /") + ["ſ", "K", "İ", "ı", "é", "ß",
                                          "٣", "²", "٠", "Ａ"]
    rng = random.Random(seed)  # its own generator: the global one is left alone (rule 5)

    def mangle(name: str) -> str:
        out = []
        for char in name:
            r = rng.random()
            char = (char.upper() if r < 0.3 else "ſ" if r < 0.33 and char == "s" else
                    "K" if r < 0.36 and char == "k" else rng.choice("İı") if r < 0.38 and char == "i"
                    else char)
            out.append(char)
        return "".join(out)

    def around() -> str:
        return "".join(rng.choice(pieces) for _ in range(rng.randint(0, 3)))

    texts = []
    for _ in range(count):
        case = around() + "".join(mangle(rng.choice(names)) + around() for _ in range(rng.randint(1, 3)))
        if rng.random() < 0.2:  # a version, a digit or a letter cut into it
            cut = rng.randint(0, len(case))
            case = case[:cut] + rng.choice(["2", "3", "5", "8", "23", "d", "x", "٣"]) + case[cut:]
        texts.append(case)
    return texts


def test_the_search_finds_what_the_pattern_of_the_private_list_finds():
    text = _private_list()
    pattern = _pattern(text)
    differ = []
    for case in _corpus(text, 20_000, 20261208):
        want = [(m.start(), m.end()) for m in pattern.finditer(case)]
        if rule9_module._find(case) != want:
            differ.append(f"{case!r}: the pattern finds {[case[a:b] for a, b in want]}, the search "
                          f"{_quotes(case)}")
    assert not differ, f"{len(differ)} texts differ, the first ones:\n" + "\n".join(differ[:10])


def test_the_comparison_sees_a_difference_of_the_list():
    # the reference is only worth something if a wrong list shows: an invented list against itself
    # agrees, and against the same list with one side changed it does not
    changed = INVENTED.replace("versioned gnu3 alnum alnum", "versioned gnu3 letter alnum")
    with rule9_module._extra(INVENTED):
        same = [rule9_module._find(c) == [(m.start(), m.end()) for m in _pattern(INVENTED).finditer(c)]
                for c in _corpus(INVENTED, 3000, 1)]
        other = [rule9_module._find(c) == [(m.start(), m.end()) for m in _pattern(changed).finditer(c)]
                 for c in _corpus(INVENTED, 3000, 1)]
    assert all(same), same.count(False)
    assert not all(other), "a changed side of a versioned name does not show"


# ------------------------------------------------------------ T41: times (RNF «Tiempo de la regla 9»)


def test_the_whole_repository_is_checked_in_less_than_three_seconds():
    start = time.perf_counter()
    files, _ = versioned_files(ROOT)
    violations(ROOT, files, binary_metadata)
    took = time.perf_counter() - start
    assert took < 3.0, f"{took:.2f} s for {len(files)} files"


def test_a_million_characters_without_a_separator_in_less_than_ten_seconds():
    # the worst case: one word as long as a big file, every window of it fingerprinted
    rng = random.Random(8)
    text = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(1_000_000))
    start = time.perf_counter()
    names_in_text(text)
    took = time.perf_counter() - start
    assert took < 10.0, f"{took:.2f} s"
