#!/usr/bin/env python3
"""S6-T3: where an index directory's bytes go, and what each remedy would save.

Reads a `searchd` index directory section by section, by the layouts in the
format documents, and splits every file into parts. The parts of each file are
checked to sum to its size (`budget` refuses otherwise), so every byte is
accounted for. Every file of the directory is in the budget, every
generation's; each file carries its generation (null for `MANIFEST`,
`INDEX-STATE.json`, `WRITER.LOCK`), and `budget` also prints the bytes per
generation (with whether it is complete and whether `MANIFEST` binds it), the
unnumbered bytes, the directory's total and `manifest_generation`. The other
commands decode the generation `MANIFEST` binds and print it as `generation`.
A file it cannot read (unknown magic, a length that disagrees with the file,
line maps that do not end where the header says, an empty directory, no
`MANIFEST`) stops the script with one line that names it.

S7-T3a: reads what the engine writes today and every older format a
directory can still hold:

- documents (`documents-N.hybseg`): record v1 and v2 (read with the widths of
  `segment.zig`'s decoder: 12 and 24 bytes), v3 and v4 (`docs/segment-format-v4.md`),
  v5 (`docs/documents-v5-source-v2-format.md`);
- file-name catalog (`filenames-N.hybseg`): record v3, v6 (`docs/filename-catalog-format-v6.md`);
- lexical (`lexical-N.hyblex`, `filename-lexical-N.hyblex`): `HYBLEX01`, `HYBLEX02`
  (`docs/lexical-segment-format-v2.md`), `HYBLEX03` (`docs/lexical-segment-format-v3.md`),
  `HYBLEX04` (`docs/lexical-segment-format-v4.md`);
- source (`source-N.hybsrc`): `HYBSRC01` (`docs/source-section-v1.md`), `HYBSRC02`
  (`docs/documents-v5-source-v2-format.md`);
- state (`state-N.hybstate`): `HYBSTA01` (JSON, one part), `HYBSTA02`
  (`docs/state-section-format-v2.md`), `HYBSTA03` (`docs/state-section-format-v3.md`).

Not done here: splitting `MANIFEST` (`docs/manifest-format-v2.md`) and the
profile section (`docs/profile.md`) into parts. Each is one part, "whole file"
(its magic is checked), as are `INDEX-STATE.json` and `WRITER.LOCK`.

Commands (each prints a JSON document; `--out FILE` writes it there too):

    python3 -I scripts/index_size_budget.py budget INDEX_DIR [--out FILE]
    python3 -I scripts/index_size_budget.py duplication INDEX_DIR [--out FILE]
    python3 -I scripts/index_size_budget.py candidates INDEX_DIR [--lz4] [--out FILE]
    python3 -I scripts/index_size_budget.py codec-blocks INDEX_DIR --blocks-dir DIR
    python3 -I scripts/index_size_budget.py tables RAW_DIR [--out FILE]

- `budget`: bytes per file and per part; counts (chunks, terms, postings,
  tokens, files).
- `duplication`: text stored more than once, measured: chunk text against
  the source section's bytes (each chunk located in its file's lines by the
  line map), chunk overlap inside the documents section, and the fields the
  state, source, documents and file-name sections share.
- `candidates`: prototype re-encodings of the existing section bytes (no
  engine change): chunk records that refer to source spans, a block-
  compressed source text area (deflate from the standard library, and with
  `--lz4` an LZ4-style block coder written below), tighter dictionary,
  posting, length and position coding, positions left out, a state section
  that refers to the source table. Each candidate's bytes are produced by an
  encoder here and counted, and the span candidate is decoded back and
  compared with every chunk's stored text.

`duplication`, `candidates` and `codec-blocks` measure text kept twice and the
lexical remedies `HYBLEX01`/`02` lack; they refuse an index that keeps text once
(documents record v5 with `HYBSRC02`) or whose lexical file is `HYBLEX03` or
`HYBLEX04`.

Invented corpora only; nothing here reads outside the index directory.
"""
import argparse
import array
import hashlib
import json
import re
import struct
import sys
import time
import zlib
from pathlib import Path

LE = sys.byteorder == "little"


# ---------------------------------------------------------------- varints

def vlen(value: int) -> int:
    """Bytes of `value` as an unsigned LEB128 varint."""
    return 1 if value < 0x80 else (value.bit_length() + 6) // 7


def put_varint(out: bytearray, value: int) -> None:
    while value >= 0x80:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    out.append(value)


def read_varint(buf, pos: int):
    result = shift = 0
    while True:
        byte = buf[pos]
        pos += 1
        result |= (byte & 0x7F) << shift
        if byte < 0x80:
            return result, pos
        shift += 7


def u32_array(data: bytes) -> array.array:
    values = array.array("I")
    values.frombytes(data)
    if not LE:
        values.byteswap()
    return values


# ---------------------------------------------------------------- sections

class Budget:
    """Named parts of one file; `check` proves they sum to its size."""

    def __init__(self, name: str, size: int):
        self.name, self.size, self.parts, self.counts = name, size, {}, {}

    def add(self, part: str, nbytes: int) -> None:
        self.parts[part] = self.parts.get(part, 0) + nbytes

    def check(self) -> None:
        total = sum(self.parts.values())
        if total != self.size:
            raise SystemExit(f"{self.name}: parts sum to {total}, file is {self.size}")

    generation = None

    def as_json(self) -> dict:
        return {"file": self.name, "generation": self.generation, "bytes": self.size, "parts": self.parts,
                "counts": self.counts}


def parse_segment(data: bytes, name: str):
    """HYBSEG01: the budget and the decoded records. Documents record v3 (28-byte fixed part), v4 (44-byte fixed
    part, `docs/segment-format-v4.md`) and v5 (`docs/documents-v5-source-v2-format.md`); catalog record v3 and v6
    (`docs/filename-catalog-format-v6.md`: v3's layout with the id and text lengths zero)."""
    if data[:8] != b"HYBSEG01":
        raise SystemExit(f"{name}: not HYBSEG01")
    version = struct.unpack_from("<H", data, 8)[0]
    if version == 5:
        return parse_segment_v5(data, name)
    _version, _flags, count, dims, payload = struct.unpack_from("<HHIIQ", data, 8)
    if 36 + payload != len(data):
        raise SystemExit(f"{name}: payload length mismatch")
    b = Budget(name, len(data))
    b.add("header", 36)
    records = []
    pos = 36
    for _ in range(count):
        if version == 4:
            (id_len, path_len, text_len, vec_len, start, end, lab_len, chunker, depth,
             heading, src_index, sp_len) = struct.unpack_from("<IIIIIIIHHIII", data, pos)
            fixed = 44
            b.add("record lengths (id, path, text, vector, labels, section path: 6 x u32)", 24)
            b.add("record lines (start, end, heading: 3 x u32)", 12)
            b.add("record chunker index and section depth (2 x u16)", 4)
            b.add("record source_doc_index (u32)", 4)
        elif version == 1:
            # The decoder's record: id, text and vector lengths (3 x u32); no path, lines or labels.
            id_len, text_len, vec_len = struct.unpack_from("<III", data, pos)
            path_len = start = end = lab_len = 0
            chunker = depth = heading = 0
            src_index, sp_len = 0xFFFFFFFF, 0
            fixed = 12
            b.add("record lengths (id, text, vector: 3 x u32)", 12)
        elif version == 2:
            # id, path, text, vector lengths, start and end line (6 x u32); no labels.
            id_len, path_len, text_len, vec_len, start, end = struct.unpack_from("<IIIIII", data, pos)
            lab_len = 0
            chunker = depth = heading = 0
            src_index, sp_len = 0xFFFFFFFF, 0
            fixed = 24
            b.add("record lengths (id, path, text, vector: 4 x u32)", 16)
            b.add("record lines (start, end: 2 x u32)", 8)
        elif version in (3, 6):
            id_len, path_len, text_len, vec_len, start, end, lab_len = struct.unpack_from("<IIIIIII", data, pos)
            chunker = depth = heading = 0
            src_index, sp_len = 0xFFFFFFFF, 0
            fixed = 28
            b.add("record lengths (id, path, text, vector, labels: 5 x u32)", 20)
            b.add("record lines (start, end: 2 x u32)", 8)
        else:
            raise SystemExit(f"{name}: record version {version} is not read here")
        pos += fixed
        rid = data[pos:pos + id_len]; pos += id_len
        path = data[pos:pos + path_len]; pos += path_len
        text = data[pos:pos + text_len]; pos += text_len
        pos += lab_len
        pos += vec_len * 4
        section_path = data[pos:pos + sp_len]; pos += sp_len
        b.add("chunk ids (20 hex)", id_len)
        b.add("paths", path_len)
        b.add("chunk text", text_len)
        b.add("required labels", lab_len)
        b.add("vectors", vec_len * 4)
        b.add("section paths (heading texts)", sp_len)
        records.append({"id": rid, "path": path, "text": text, "start": start, "end": end,
                        "src": src_index, "sp_len": sp_len, "lab_len": lab_len,
                        "heading": heading, "chunker": chunker, "depth": depth, "vec": vec_len})
    if pos != len(data):
        raise SystemExit(f"{name}: trailing bytes")
    b.counts = {"record_version": version, "records": count, "vector_dimensions": dims}
    b.check()
    return b, records


def parse_segment_v5(data: bytes, name: str):
    """Documents record v5: a 56-byte header, a file table (shared prefix, suffix, chunk count and retained bit per
    file), then one varint-coded record per chunk. Layout: `docs/documents-v5-source-v2-format.md`."""
    (version, _flags, count, dims, nfiles, table_bytes, records_bytes, path_bytes) = struct.unpack_from(
        "<HHIIIQQQ", data, 8)
    if 56 + table_bytes + records_bytes != len(data):
        raise SystemExit(f"{name}: payload length mismatch")
    b = Budget(name, len(data))
    b.add("header", 56)
    pos = 56
    table_end = pos + table_bytes
    shared_b = suffix_len_b = suffix_b = cr_b = 0
    files = []
    previous = b""
    retained_ordinal = 0
    for _ in range(nfiles):
        q = pos
        shared, pos = read_varint(data, pos)
        shared_b += pos - q
        q = pos
        suffix_len, pos = read_varint(data, pos)
        suffix_len_b += pos - q
        path = previous[:shared] + data[pos:pos + suffix_len]
        pos += suffix_len
        suffix_b += suffix_len
        q = pos
        cr, pos = read_varint(data, pos)
        cr_b += pos - q
        retained = cr & 1
        files.append((path, cr >> 1, retained, retained_ordinal if retained else 0xFFFFFFFF))
        retained_ordinal += retained
        previous = path
    if pos != table_end:
        raise SystemExit(f"{name}: file table length mismatch")
    if sum(len(f[0]) for f in files) != path_bytes:
        raise SystemExit(f"{name}: decoded path bytes mismatch")
    b.add("file table: shared prefix length (varint)", shared_b)
    b.add("file table: suffix length (varint)", suffix_len_b)
    b.add("file table: path suffix bytes", suffix_b)
    b.add("file table: chunk count and retained bit (varint)", cr_b)
    acc = dict.fromkeys(("flags", "id", "text_len", "start", "span", "chunker", "depth", "heading", "sp_len",
                         "labels", "vectors", "text", "sp"), 0)
    records = []
    for path, chunks, _retained, src_index in files:
        for _ in range(chunks):
            q = pos
            flags, pos = read_varint(data, pos)
            acc["flags"] += pos - q
            if flags & 1:
                q = pos
                id_len, pos = read_varint(data, pos)
                rid = data[pos:pos + id_len]
                pos += id_len
                acc["id"] += pos - q
            else:
                rid = data[pos:pos + 10].hex().encode("ascii")
                pos += 10
                acc["id"] += 10
            values = []
            for key in ("text_len", "start", "span", "chunker", "depth", "heading"):
                q = pos
                value, pos = read_varint(data, pos)
                acc[key] += pos - q
                values.append(value)
            text_len, start, span, chunker, depth, heading = values
            sp_len = 0
            if depth > 0:
                q = pos
                sp_len, pos = read_varint(data, pos)
                acc["sp_len"] += pos - q
            lab_len = 0
            if flags & 4:
                q = pos
                lab_len, pos = read_varint(data, pos)
                pos += lab_len
                acc["labels"] += pos - q
            vec = dims if flags & 2 else 0
            pos += 4 * vec
            acc["vectors"] += 4 * vec
            text = data[pos:pos + text_len]
            pos += text_len
            acc["text"] += text_len
            pos += sp_len
            acc["sp"] += sp_len
            records.append({"id": rid, "path": path, "text": text, "start": start, "end": start + span,
                            "src": src_index, "sp_len": sp_len, "lab_len": lab_len,
                            "heading": heading, "chunker": chunker, "depth": depth, "vec": vec})
    if pos != len(data):
        raise SystemExit(f"{name}: records length mismatch")
    if len(records) != count:
        raise SystemExit(f"{name}: chunk counts do not sum to the document count")
    b.add("record flags (varint)", acc["flags"])
    b.add("chunk ids (10 raw bytes, or varint length + bytes)", acc["id"])
    b.add("record text length (varint)", acc["text_len"])
    b.add("record start line (varint)", acc["start"])
    b.add("record line span (varint)", acc["span"])
    b.add("record chunker index (varint)", acc["chunker"])
    b.add("record section depth (varint)", acc["depth"])
    b.add("record heading back (varint)", acc["heading"])
    b.add("record section path length (varint)", acc["sp_len"])
    b.add("required labels (varint length + bytes)", acc["labels"])
    b.add("vectors", acc["vectors"])
    b.add("chunk text", acc["text"])
    b.add("section paths (heading texts)", acc["sp"])
    b.counts = {"record_version": version, "records": count, "vector_dimensions": dims, "files": nfiles,
                "retained_files": retained_ordinal}
    b.check()
    return b, records


def varint_run(region: bytes, pos: int, end: int, name: str, what: str):
    """Read varints from region[pos:end] to the end exactly; return them."""
    values = []
    while pos < end:
        value, pos = read_varint(region, pos)
        values.append(value)
    if pos != end:
        raise SystemExit(f"{name}: {what} do not end at their section's end")
    return values


def parse_positions(region: bytes, tfs, name: str):
    """Section 4: per posting, its tf ordinals as varints, the first absolute, the rest gaps; no count is stored,
    the posting's tf gives it. (v2, v3 and v4 alike.) Returns (first-ordinal bytes, gap bytes)."""
    ends = [i for i, byte in enumerate(region) if byte < 0x80]
    if len(ends) != sum(tfs) or (ends and ends[-1] != len(region) - 1):
        raise SystemExit(f"{name}: positions do not parse")
    first_bytes = 0
    k = 0
    prev_end = -1
    for tf in tfs:
        first_bytes += ends[k] - prev_end
        k += tf
        prev_end = ends[k - 1]
    return first_bytes, len(region) - first_bytes


def parse_lexical(data: bytes, name: str):
    """HYBLEX01 to HYBLEX04: the budget and the decoded index. v3 and v4 (`docs/lexical-segment-format-v3.md`,
    `docs/lexical-segment-format-v4.md`): an 88-byte header; varint document lengths; a front-coded dictionary;
    gap-coded postings; positions as v2; offsets as v2 (v3) or one byte per token (v4)."""
    magic = data[:8]
    if magic in (b"HYBLEX03", b"HYBLEX04"):
        (_v, _f, docs, terms, postings, _avg, s1, s2, s3, s4, s5, _term_text) = struct.unpack_from(
            "<HHIIQIQQQQQQ", data, 8)
        header = 88
        coded = True
    elif magic == b"HYBLEX02":
        (_v, _f, docs, terms, postings, _avg, s1, s2, s3, s4, s5) = struct.unpack_from("<HHIIQIQQQQQ", data, 8)
        header = 80
        coded = False
    elif magic == b"HYBLEX01":
        (_v, _f, docs, terms, postings, _avg, s1, s2, s3) = struct.unpack_from("<HHIIQIQQQ", data, 8)
        s4 = s5 = 0
        header = 64
        coded = False
    else:
        raise SystemExit(f"{name}: not HYBLEX01 to HYBLEX04")
    if header + s1 + s2 + s3 + s4 + s5 != len(data):
        raise SystemExit(f"{name}: section lengths do not sum to the file's size")
    b = Budget(name, len(data))
    b.add("header", header)
    pos = header
    if coded:
        doc_lengths = varint_run(data, pos, pos + s1, name, "document lengths")
        if len(doc_lengths) != docs:
            raise SystemExit(f"{name}: document length count mismatch")
    else:
        doc_lengths = u32_array(data[pos:pos + s1])
    pos += s1
    b.add("1 document lengths (varints)" if coded else "1 document lengths (u32 each)", s1)
    dict_start = pos
    term_list, dfs, list_bytes = [], [], []
    if coded:
        shared_b = suffix_len_b = suffix_b = df_b = list_b = 0
        previous = b""
        for _ in range(terms):
            q = pos
            shared, pos = read_varint(data, pos)
            shared_b += pos - q
            q = pos
            suffix_len, pos = read_varint(data, pos)
            suffix_len_b += pos - q
            term = previous[:shared] + data[pos:pos + suffix_len]
            pos += suffix_len
            suffix_b += suffix_len
            q = pos
            df, pos = read_varint(data, pos)
            df_b += pos - q
            q = pos
            listed, pos = read_varint(data, pos)
            list_b += pos - q
            term_list.append(term)
            dfs.append(df)
            list_bytes.append(listed)
            previous = term
        if pos - dict_start != s2:
            raise SystemExit(f"{name}: dictionary length mismatch")
        b.add("2 dictionary: shared prefix length (varint)", shared_b)
        b.add("2 dictionary: suffix length (varint)", suffix_len_b)
        b.add("2 dictionary: suffix bytes", suffix_b)
        b.add("2 dictionary: df (varint)", df_b)
        b.add("2 dictionary: list bytes (varint)", list_b)
        term_bytes = sum(len(t) for t in term_list)
    else:
        for _ in range(terms):
            tlen, df, _start, _count = struct.unpack_from("<IIQQ", data, pos)
            pos += 24
            term_list.append(data[pos:pos + tlen]); pos += tlen
            dfs.append(df)
        if pos - dict_start != s2:
            raise SystemExit(f"{name}: dictionary length mismatch")
        term_bytes = sum(len(t) for t in term_list)
        b.add("2 dictionary: term length + df (2 x u32)", 8 * terms)
        b.add("2 dictionary: posting start + count (2 x u64)", 16 * terms)
        b.add("2 dictionary: term bytes", term_bytes)
    if coded:
        gap_b = tf_b = 0
        ids = array.array("I")
        tfs = array.array("I")
        for df, listed in zip(dfs, list_bytes):
            list_end = pos + listed
            doc = 0
            for k in range(df):
                q = pos
                value, pos = read_varint(data, pos)
                gap_b += pos - q
                doc = (value >> 1) if k == 0 else doc + (value >> 1)
                if value & 1:
                    tf = 1
                else:
                    q = pos
                    tf, pos = read_varint(data, pos)
                    tf_b += pos - q
                ids.append(doc)
                tfs.append(tf)
            if pos != list_end:
                raise SystemExit(f"{name}: a posting list does not end where its dictionary entry says")
        if pos - (dict_start + s2) != s3 or len(ids) != postings:
            raise SystemExit(f"{name}: postings length mismatch")
        b.add("3 postings: document gap, tf==1 in the low bit (varint)", gap_b)
        b.add("3 postings: term frequency when not 1 (varint)", tf_b)
        pairs_ids, pairs_tfs = ids, tfs
    else:
        pairs = u32_array(data[pos:pos + s3]); pos += s3
        b.add("3 postings: document index (u32)", s3 // 2)
        b.add("3 postings: term frequency (u32)", s3 // 2)
        pairs_ids, pairs_tfs = pairs[0::2], pairs[1::2]
    counts = {"documents": docs, "terms": terms, "postings": postings, "tokens": sum(doc_lengths),
              "term_bytes": term_bytes}
    lex = {"doc_lengths": doc_lengths, "terms": term_list, "dfs": dfs, "doc_ids": pairs_ids,
           "tfs": pairs_tfs, "positions": b"", "offsets": b"", "offsets_v4": magic == b"HYBLEX04", "coded": coded}
    if s4:
        # Per posting, its tf ordinals as varints: the first absolute, the
        # rest gaps. No count is stored; the posting's tf gives it.
        region = data[pos:pos + s4]
        first_bytes, later_bytes = parse_positions(region, pairs_tfs, name)
        b.add("4 positions: first ordinal per posting (varint)", first_bytes)
        b.add("4 positions: later ordinal gaps (varints)", later_bytes)
        lex["positions"] = region
        pos += s4
    if s5 and magic == b"HYBLEX04":
        # Per document: its token count (varint), then per token one byte (gap and length nibbles) and at most two
        # escape varints.
        region = data[pos:pos + s5]
        p = 0
        count_b = token_b = escape_b = 0
        for d in range(docs):
            q = p
            n, p = read_varint(region, p)
            count_b += p - q
            if n != doc_lengths[d]:
                raise SystemExit(f"{name}: offsets token count differs from the document length")
            for _ in range(n):
                byte = region[p]
                p += 1
                token_b += 1
                for field in (byte & 0x0F, byte >> 4):
                    if field == 15:
                        q = p
                        _, p = read_varint(region, p)
                        escape_b += p - q
        if p != s5:
            raise SystemExit(f"{name}: offsets do not parse")
        b.add("5 offsets: token count per document (varint)", count_b)
        b.add("5 offsets: token bytes (gap and length nibbles)", token_b)
        b.add("5 offsets: escape varints", escape_b)
        lex["offsets"] = region
        pos += s5
    elif s5:
        region = data[pos:pos + s5]
        p = 0
        start_bytes = length_bytes = 0
        for _ in range(docs):
            (n,) = struct.unpack_from("<I", region, p)
            p += 4
            for _ in range(n):
                q = p
                while region[p] >= 0x80:
                    p += 1
                p += 1
                start_bytes += p - q
                q = p
                while region[p] >= 0x80:
                    p += 1
                p += 1
                length_bytes += p - q
        if p != s5:
            raise SystemExit(f"{name}: offsets do not parse")
        b.add("5 offsets: token count per document (u32)", 4 * docs)
        b.add("5 offsets: start gap varints", start_bytes)
        b.add("5 offsets: length varints", length_bytes)
        lex["offsets"] = region
        pos += s5
    if pos != len(data):
        raise SystemExit(f"{name}: trailing bytes")
    b.counts = counts
    b.check()
    return b, lex


def parse_source(data: bytes, name: str):
    """HYBSRC01 (`docs/source-section-v1.md`: file table with paths, line maps, the text of every file) or HYBSRC02
    (`docs/documents-v5-source-v2-format.md`: per retained file a record without its path, line maps, the residual
    bytes no chunk holds)."""
    if data[:8] == b"HYBSRC02":
        return parse_source_v2(data, name)
    if data[:8] != b"HYBSRC01":
        raise SystemExit(f"{name}: not HYBSRC01 or HYBSRC02")
    _v, _f, file_count, table_bytes, map_bytes, text_bytes = struct.unpack_from("<HHIQQQ", data, 8)
    b = Budget(name, len(data))
    b.add("header", 48)
    pos = 48
    files = []
    path_total = 0
    for _ in range(file_count):
        plen, toff, tlen, lines, moff = struct.unpack_from("<IQQIQ", data, pos)
        sha = data[pos + 32:pos + 64]
        encoding = data[pos + 64]
        pos += 68
        path = data[pos:pos + plen]; pos += plen
        path_total += plen
        files.append({"path": path, "toff": toff, "tlen": tlen, "lines": lines, "moff": moff,
                      "sha": sha, "encoding": encoding})
    b.add("file table: offsets, lengths, line count (u32 + 3 x u64 + u32)", 32 * file_count)
    b.add("file table: sha256 (32 bytes)", 32 * file_count)
    b.add("file table: encoding + reserved (4 bytes)", 4 * file_count)
    b.add("file table: paths", path_total)
    if pos != 48 + table_bytes:
        raise SystemExit(f"{name}: table length mismatch")
    maps = data[pos:pos + map_bytes]; pos += map_bytes
    walked = 0
    for f in files:
        q = f["moff"]
        if q != walked:
            raise SystemExit(f"{name}: a file's line map does not start where the previous one ends")
        for _ in range(f["lines"] + 1):
            if q >= map_bytes:
                raise SystemExit(f"{name}: line maps end before the file table's line counts say")
            _, q = read_varint(maps, q)
        walked = q
    if walked != map_bytes:
        raise SystemExit(f"{name}: line maps do not end where the header says")
    b.add("line maps (varints)", map_bytes)
    text = data[pos:pos + text_bytes]; pos += text_bytes
    b.add("text (original file bytes)", text_bytes)
    if pos != len(data):
        raise SystemExit(f"{name}: trailing bytes")
    b.counts = {"files": file_count, "lines": sum(f["lines"] for f in files)}
    b.check()
    return b, {"files": files, "maps": maps, "text": text}


def parse_source_v2(data: bytes, name: str):
    _v, _f, file_count, records_bytes, map_bytes, residual_bytes = struct.unpack_from("<HHIQQQ", data, 8)
    if 48 + records_bytes + map_bytes + residual_bytes != len(data):
        raise SystemExit(f"{name}: area lengths do not sum to the file's size")
    b = Budget(name, len(data))
    b.add("header", 48)
    pos = 48
    flags_b = len_b = lines_b = chunks_b = recipe_b = 0
    whole_files = whole_bytes = lines_total = recipe_total = 0
    line_counts = []
    for _ in range(file_count):
        pos += 32
        q = pos
        flags, pos = read_varint(data, pos)
        flags_b += pos - q
        q = pos
        text_len, pos = read_varint(data, pos)
        len_b += pos - q
        q = pos
        lines, pos = read_varint(data, pos)
        lines_b += pos - q
        lines_total += lines
        line_counts.append(lines)
        if flags & 2:
            whole_files += 1
            whole_bytes += text_len
        else:
            q = pos
            chunks, pos = read_varint(data, pos)
            chunks_b += pos - q
            q = pos
            for _ in range(chunks):
                _, pos = read_varint(data, pos)
            recipe_b += pos - q
            recipe_total += chunks
    if pos != 48 + records_bytes:
        raise SystemExit(f"{name}: records length mismatch")
    if whole_bytes > residual_bytes:
        raise SystemExit(f"{name}: files kept whole hold more bytes than the residual area")
    # Line maps, record by record: line count + 1 varints each; the walk must end where the header says the maps end.
    maps_end = pos + map_bytes
    for lines in line_counts:
        for _ in range(lines + 1):
            if pos >= maps_end:
                raise SystemExit(f"{name}: line maps end before the records' line counts say")
            _, pos = read_varint(data, pos)
    if pos != maps_end:
        raise SystemExit(f"{name}: line maps do not end where the header says (the boundary with the residual)")
    b.add("file records: sha256 (32 bytes)", 32 * file_count)
    b.add("file records: flags (varint)", flags_b)
    b.add("file records: text length (u64 varint)", len_b)
    b.add("file records: line count (varint)", lines_b)
    b.add("file records: chunk count (varint)", chunks_b)
    b.add("file records: recipe, one varint per chunk", recipe_b)
    b.add("line maps (varints)", map_bytes)
    b.add("residual: files kept whole", whole_bytes)
    b.add("residual: gaps and tails of rebuilt files", residual_bytes - whole_bytes)
    b.counts = {"files": file_count, "lines": lines_total, "files_kept_whole": whole_files,
                "files_rebuilt": file_count - whole_files, "recipe_values": recipe_total}
    b.check()
    return b, {"v2": True, "files": [], "maps": b"", "text": b""}


def parse_state(data: bytes, name: str):
    """HYBSTA02 (`docs/state-section-format-v2.md`) and HYBSTA03 (`docs/state-section-format-v3.md`: a file whose
    bytes the source section holds may be a 36-byte record that refers to its source record); HYBSTA01 is JSON."""
    b = Budget(name, len(data))
    if data[:8] == b"HYBSTA01":
        b.add("JSON payload (HYBSTA01)", len(data))
        b.check()
        return b, None
    if data[:8] not in (b"HYBSTA02", b"HYBSTA03"):
        raise SystemExit(f"{name}: not HYBSTA01, HYBSTA02 or HYBSTA03")
    if len(data) < 32 or 32 + struct.unpack_from("<Q", data, 16)[0] != len(data):
        raise SystemExit(f"{name}: the header's payload length disagrees with the file's size")
    b.add("header", 32)
    p = 32
    (_sv, _r, _gen, _an, strings, roots, files, label_refs, _r2) = struct.unpack_from("<IIQIIIIII", data, p)
    p += 40
    b.add("payload header", 40)
    lengths = struct.unpack_from(f"<{strings}I", data, p)
    b.add("string table", 4 * strings + sum(lengths))
    p += 4 * strings + sum(lengths)
    b.add("roots (24 bytes each)", 24 * roots)
    p += 24 * roots
    recs = []
    full = referenced = 0
    for _ in range(files):
        (flags,) = struct.unpack_from("<I", data, p + 4)
        if flags & 0x40:
            (root, flags, mtime, chunks, chunker, labels, source_record, mlen) = struct.unpack_from(
                "<IIqIIIII", data, p)
            recs.append({"size": None, "chunks": chunks, "plen": 0, "mlen": mlen, "sha": None,
                         "flags": flags, "source_record": source_record})
            p += 36
            referenced += 1
        else:
            (root, flags, size, mtime, chunks, chunker, labels, plen, mlen) = struct.unpack_from("<IIQqIIIII", data, p)
            sha = data[p + 44:p + 76]
            recs.append({"size": size, "chunks": chunks, "plen": plen, "mlen": mlen, "sha": sha,
                         "flags": flags, "source_record": None})
            p += 76
            full += 1
    b.add("file records: sha256 (32 bytes)", 32 * full)
    b.add("file records: root, flags, size, mtime, chunks, chunker, labels, lengths (44 bytes)", 44 * full)
    b.add("file records: referring to a source record (36 bytes)", 36 * referenced)
    b.add("label references", 4 * label_refs)
    p += 4 * label_refs
    paths = []
    for rec in recs:
        paths.append(data[p:p + rec["plen"]])
        p += rec["plen"] + rec["mlen"]
    b.add("paths (and moved_from)", sum(r["plen"] + r["mlen"] for r in recs))
    if p != len(data):
        raise SystemExit(f"{name}: trailing bytes ({p} of {len(data)})")
    b.counts = {"files": files, "strings": strings, "roots": roots, "files_referring_to_source": referenced}
    b.check()
    return b, {"records": recs, "paths": paths}


def generation_of(name: str):
    """The generation number in a section file's name (`documents-12.hybseg` is 12), or None for a file that has no
    number (`MANIFEST`, `INDEX-STATE.json`, `WRITER.LOCK`, anything else)."""
    for prefix, suffix in (("documents-", ".hybseg"), ("filenames-", ".hybseg"), ("lexical-", ".hyblex"),
                           ("filename-lexical-", ".hyblex"), ("source-", ".hybsrc"), ("state-", ".hybstate"),
                           ("profile-", ".hybprf")):
        if name.startswith(prefix) and name.endswith(suffix):
            number = name[len(prefix):-len(suffix)]
            return int(number) if number.isdigit() else None
    return None


def manifest_generation(data: bytes, name: str) -> int:
    """The generation `MANIFEST` binds: the N of its documents file name (`docs/manifest-format-v2.md`: a 88-byte
    header for HYBMAN01; 104 bytes for HYBMAN02, +48 with flag bit 3, +16 with flag bit 4; then length-prefixed
    strings: analyzer id, model id, the documents file name)."""
    if data[:8] == b"HYBMAN01":
        header = 88
    elif data[:8] == b"HYBMAN02":
        (flags,) = struct.unpack_from("<H", data, 10)
        header = 104 + (48 if flags & 0x08 else 0) + (16 if flags & 0x10 else 0)
    else:
        raise SystemExit(f"{name}: not HYBMAN01 or HYBMAN02")
    try:
        pos = header
        found = []
        for _ in range(3):
            (n,) = struct.unpack_from("<I", data, pos)
            found.append(data[pos + 4:pos + 4 + n])
            pos += 4 + n
        match = re.fullmatch(rb"documents-(\d+)\.hybseg", found[2])
    except struct.error:
        match = None
    if match is None:
        raise SystemExit(f"{name}: does not name a documents file where the layout says")
    return int(match.group(1))


MAGICS = {"profile-": (".hybprf", b"HYBPRF01")}


def load_index(index: Path) -> dict:
    """Every file of the directory, parsed where its kind is known. Every generation's files are in the budget
    (the directory's bytes). The decoded sections the other commands use are the generation `MANIFEST` binds
    (`loaded["generation"]`), not the highest-numbered one present."""
    if not index.is_dir():
        raise SystemExit(f"{index.name}: not a directory")
    entries = sorted(p for p in index.iterdir() if p.is_file())
    if not entries:
        raise SystemExit(f"{index.name}: not an index directory: it holds no files")
    if not (index / "MANIFEST").is_file():
        raise SystemExit(f"{index.name}: not an index directory: no MANIFEST")
    manifest = (index / "MANIFEST").read_bytes()
    bound = manifest_generation(manifest, "MANIFEST")
    out = {"budgets": [], "files": {}, "generation": bound}
    decoded = {}
    for path in entries:
        data = path.read_bytes()
        name = path.name
        key = None
        parsed = None
        try:
            if name.startswith("documents-") and name.endswith(".hybseg"):
                key = "documents"
                parsed = parse_segment(data, name)
                budget = parsed[0]
            elif name.startswith("filenames-") and name.endswith(".hybseg"):
                key = "catalog"
                parsed = parse_segment(data, name)
                budget = parsed[0]
            elif name.startswith("lexical-") and name.endswith(".hyblex"):
                key = "lexical"
                budget, parsed = parse_lexical(data, name)
            elif name.startswith("filename-lexical-") and name.endswith(".hyblex"):
                key = "filename_lexical"
                budget, parsed = parse_lexical(data, name)
            elif name.startswith("source-") and name.endswith(".hybsrc"):
                key = "source"
                budget, parsed = parse_source(data, name)
            elif name.startswith("state-") and name.endswith(".hybstate"):
                key = "state"
                budget, parsed = parse_state(data, name)
            else:
                if name == "MANIFEST":
                    manifest_generation(data, name)
                elif name.startswith("profile-") and name.endswith(".hybprf") and data[:8] != b"HYBPRF01":
                    raise SystemExit(f"{name}: not HYBPRF01")
                budget = Budget(name, len(data))
                budget.add("whole file", len(data))
        except (IndexError, struct.error, ValueError) as error:
            raise SystemExit(f"{name}: does not read by its format's layout ({type(error).__name__}: {error})")
        if key is not None:
            decoded.setdefault(key, {})[generation_of(name)] = parsed
        budget.generation = generation_of(name)
        out["budgets"].append(budget)
        out["files"][name] = budget
    if bound not in decoded.get("documents", {}):
        raise SystemExit(f"MANIFEST binds generation {bound}, but documents-{bound}.hybseg is not in the directory"
                         if decoded.get("documents") else
                         f"{index.name}: not an index directory: MANIFEST has no section files beside it")
    for key, by_generation in decoded.items():
        if bound in by_generation:
            out[key] = by_generation[bound]
    out["total"] = sum(b.size for b in out["budgets"])
    # Per generation: the bytes and whether it is complete (has a documents and a lexical file) and bound.
    generations = {}
    for b in out["budgets"]:
        if b.generation is not None:
            g = generations.setdefault(b.generation, {"generation": b.generation, "bytes": 0, "files": 0,
                                                      "kinds": set()})
            g["bytes"] += b.size
            g["files"] += 1
            g["kinds"].add(_kind(b.name))
    for g in generations.values():
        g["complete"] = {"documents", "lexical"} <= g.pop("kinds")
        g["bound"] = g["generation"] == bound
    out["generations"] = [generations[n] for n in sorted(generations)]
    out["unnumbered_bytes"] = sum(b.size for b in out["budgets"] if b.generation is None)
    return out


# ---------------------------------------------------------------- budget

def cmd_budget(index: Path) -> dict:
    loaded = load_index(index)
    return {"index": index.name, "total_bytes": loaded["total"], "manifest_generation": loaded["generation"],
            "generations": loaded["generations"], "unnumbered_bytes": loaded["unnumbered_bytes"],
            "files": [b.as_json() for b in loaded["budgets"]]}


# ---------------------------------------------------------------- duplication

def line_starts(maps: bytes, f: dict) -> list:
    """Line-start offsets of one file, with its length last (line_count + 1 values)."""
    p = f["moff"]
    value = 0
    out = []
    for _ in range(f["lines"] + 1):
        gap, p = read_varint(maps, p)
        value += gap
        out.append(value)
    return out


def locate_chunks(loaded: dict) -> list:
    """For every chunk record, (file index, byte offset in the file) when its
    text is a contiguous run of its file's bytes inside its own lines, else
    None. Proves the span candidate: the text is recoverable from source."""
    src = loaded["source"]
    files, text, maps = src["files"], src["text"], src["maps"]
    starts_cache = {}
    located = []
    for rec in loaded["documents"][1]:
        i = rec["src"]
        if i == 0xFFFFFFFF or i >= len(files):
            located.append(None)
            continue
        f = files[i]
        if i not in starts_cache:
            starts_cache.clear()
            starts_cache[i] = line_starts(maps, f)
        starts = starts_cache[i]
        body = text[f["toff"]:f["toff"] + f["tlen"]]
        lo = starts[rec["start"] - 1]
        hi = starts[min(rec["end"], f["lines"])]
        at = body.find(rec["text"], lo, hi)
        located.append((i, at) if at >= 0 else None)
    return located


def bound_file(loaded: dict, prefix: str) -> "Budget":
    """The budget of the bound generation's file that starts with `prefix` (`source-`, `lexical-`, ...)."""
    return next(b for b in loaded["budgets"]
                if b.name.startswith(prefix) and b.generation == loaded["generation"])


def require_text_twice(loaded: dict, command: str) -> None:
    """`duplication`, `candidates` and `codec-blocks` measure text stored twice (chunk text and the source section's
    copy of each file) and the remedies that lexical files of `HYBLEX01` and `HYBLEX02` still lack. An index with
    documents record v5 and `HYBSRC02` stores the text once; one whose lexical file is `HYBLEX03` or `HYBLEX04`
    already holds the lexical remedies. Either way there are no savings to print, so they say so; `budget` reads
    every format."""
    lexical_files = [loaded[k] for k in ("lexical", "filename_lexical") if k in loaded]
    if loaded["documents"][0].counts.get("record_version") == 5 or loaded.get("source", {}).get("v2"):
        raise SystemExit(f"{command}: this index stores each file's text once (documents record v5, HYBSRC02); "
                         "the command measures an index written before S6-T7 (HYBSRC01). `budget` reads this one.")
    if any(lex.get("coded") for lex in lexical_files):
        raise SystemExit(f"{command}: this index's lexical file is HYBLEX03 or HYBLEX04, which already hold the "
                         "re-encodings the command measures; it would print savings the file does not have. "
                         "`budget` reads this one.")


def cmd_duplication(index: Path) -> dict:
    loaded = load_index(index)
    require_text_twice(loaded, "duplication")
    budget_docs, records = loaded["documents"]
    src = loaded.get("source")
    out = {"index": index.name, "generation": loaded["generation"], "total_bytes": loaded["total"]}
    text_bytes = sum(len(r["text"]) for r in records)
    out["chunk_text_bytes"] = text_bytes
    out["source_text_bytes"] = len(src["text"]) if src else 0
    if src:
        located = locate_chunks(loaded)
        in_source = [(r, loc) for r, loc in zip(records, located) if loc is not None]
        out["chunks"] = len(records)
        out["chunks_found_in_source"] = len(in_source)
        out["chunk_text_bytes_found_in_source"] = sum(len(r["text"]) for r, _ in in_source)
        out["chunk_text_bytes_not_found"] = text_bytes - out["chunk_text_bytes_found_in_source"]
        # Overlap: per file, bytes covered by more than one chunk.
        by_file = {}
        for r, (i, at) in in_source:
            by_file.setdefault(i, []).append((at, at + len(r["text"])))
        covered = 0
        for spans in by_file.values():
            spans.sort()
            end = -1
            for a, z in spans:
                if a > end:
                    covered += z - a
                    end = z
                elif z > end:
                    covered += z - end
                    end = z
        out["distinct_file_bytes_covered_by_chunks"] = covered
        out["chunk_overlap_bytes"] = out["chunk_text_bytes_found_in_source"] - covered
        out["source_bytes_not_in_any_chunk"] = len(src["text"]) - covered
    # Paths, ids and hashes held by more than one section.
    paths_docs = sum(len(r["path"]) for r in records)
    distinct_paths = {r["path"] for r in records}
    out["paths"] = {
        "documents (one per chunk)": paths_docs,
        "distinct paths in documents": sum(len(p) for p in distinct_paths),
        "source file table": sum(len(f["path"]) for f in src["files"]) if src else 0,
    }
    state = loaded.get("state")
    if state:
        out["paths"]["state"] = sum(len(p) for p in state["paths"])
        out["state_repeats"] = {
            "sha256 also in source table (32 B per file)": 32 * len(state["records"]),
            "paths also in source table": sum(len(p) for p in state["paths"]),
            "size also source text_length (8 B per file)": 8 * len(state["records"]),
            "chunks count also derivable from documents (4 B per file)": 4 * len(state["records"]),
            "chunker also in documents chunker_index (4 B per file)": 4 * len(state["records"]),
        }
        if src:
            same_sha = sum(1 for rec, f in zip(state["records"], src["files"]) if rec["sha"] == f["sha"])
            out["state_repeats"]["files whose state sha256 equals the source table's"] = same_sha
    if "catalog" in loaded:
        _, cat = loaded["catalog"]
        out["filename_catalog_repeats"] = {
            "paths": sum(len(r["path"]) for r in cat),
            "chunk ids copied from body anchors": sum(len(r["id"]) for r in cat),
            "stems (record text, derivable from paths)": sum(len(r["text"]) for r in cat),
            "records": len(cat),
        }
    lex = loaded["lexical"]
    out["dictionary_redundant"] = {
        "posting count equals df (u64 per term)": 8 * len(lex["terms"]),
        "posting start equals running sum of counts (u64 per term)": 8 * len(lex["terms"]),
    }
    out["section_paths_bytes"] = sum(r["sp_len"] for r in records)
    return out


# ---------------------------------------------------------------- candidates

def _lz4_extra(out: bytearray, value: int) -> None:
    value -= 15
    while value >= 255:
        out.append(255)
        value -= 255
    out.append(value)


def lz4_compress(data: bytes) -> bytes:
    """`data` as one LZ4 block (the LZ4 block format: token, literal-length
    extension, literals, 16-bit offset, match-length extension; greedy, a
    4-byte hash, 64 KiB window, the last five bytes literals). A stand-in for
    a small in-tree codec; `codec-blocks` writes it for the Zig probe, which
    decodes it and compares every byte."""
    n = len(data)
    out = bytearray()
    table = {}
    anchor = 0
    i = 0
    limit = n - 12
    while i < limit:
        key = data[i:i + 4]
        candidate = table.get(key)
        table[key] = i
        if candidate is not None and i - candidate < 65536:
            length = 4
            while i + length < n - 5 and data[candidate + length] == data[i + length]:
                length += 1
            literals = i - anchor
            out.append((min(literals, 15) << 4) | min(length - 4, 15))
            if literals >= 15:
                _lz4_extra(out, literals)
            out += data[anchor:i]
            out += (i - candidate).to_bytes(2, "little")
            if length - 4 >= 15:
                _lz4_extra(out, length - 4)
            for j in range(i + 1, min(i + length, limit)):
                table[data[j:j + 4]] = j
            i += length
            anchor = i
        else:
            i += 1
    literals = n - anchor
    out.append(min(literals, 15) << 4)
    if literals >= 15:
        _lz4_extra(out, literals)
    out += data[anchor:]
    return bytes(out)


def lz4_block_size(data: bytes) -> int:
    return len(lz4_compress(data))


def compress_blocks(text: bytes, block: int, level: int) -> dict:
    """Raw deflate per block; block table 8 B per block (compressed offset u32,
    compressed length u32)."""
    total = 0
    count = 0
    started = time.perf_counter()
    blocks = []
    for at in range(0, len(text), block):
        piece = text[at:at + block]
        c = zlib.compressobj(level, zlib.DEFLATED, -15)
        packed = c.compress(piece) + c.flush()
        blocks.append(packed)
        total += len(packed)
        count += 1
    compress_s = time.perf_counter() - started
    started = time.perf_counter()
    for packed in blocks:
        zlib.decompress(packed, -15)
    decompress_s = time.perf_counter() - started
    return {"block_bytes": block, "level": level, "blocks": count, "compressed": total,
            "block_table": 8 * count, "section_text_after": total + 8 * count,
            "compress_ms": round(compress_s * 1000, 1),
            "decompress_ms_all": round(decompress_s * 1000, 1),
            "decompress_us_per_block": round(decompress_s * 1e6 / max(count, 1), 1)}


def per_file_compress(src: dict, level: int) -> dict:
    total = 0
    text = src["text"]
    for f in src["files"]:
        piece = text[f["toff"]:f["toff"] + f["tlen"]]
        c = zlib.compressobj(level, zlib.DEFLATED, -15)
        total += len(c.compress(piece) + c.flush())
    return {"per_file_level": level, "compressed": total, "file_table_extra": 8 * len(src["files"]),
            "section_text_after": total + 8 * len(src["files"])}


def file_aligned_compress(src: dict, block: int, level: int) -> dict:
    """Raw deflate of blocks that hold whole files: consecutive files are
    packed until the next would pass `block` bytes; a file larger than
    `block` is cut into `block`-sized pieces of its own. A one-file update
    then recompresses only the blocks of the changed file (and its packed
    neighbours). Block table 8 B per block."""
    text = src["text"]
    pieces = []
    current = 0
    start = 0
    for f in src["files"]:
        if f["tlen"] > block:
            if current:
                pieces.append((start, current))
            for at in range(0, f["tlen"], block):
                pieces.append((f["toff"] + at, min(block, f["tlen"] - at)))
            start, current = f["toff"] + f["tlen"], 0
            continue
        if current and current + f["tlen"] > block:
            pieces.append((start, current))
            start, current = f["toff"], 0
        if not current:
            start = f["toff"]
        current += f["tlen"]
    if current:
        pieces.append((start, current))
    if sum(n for _, n in pieces) != len(text):
        raise SystemExit("file-aligned blocks do not cover the text")
    total = 0
    for at, n in pieces:
        c = zlib.compressobj(level, zlib.DEFLATED, -15)
        total += len(c.compress(text[at:at + n]) + c.flush())
    return {"block_bytes": block, "level": level, "blocks": len(pieces), "compressed": total,
            "block_table": 8 * len(pieces), "section_text_after": total + 8 * len(pieces)}


def deflate_size(data: bytes) -> int:
    c = zlib.compressobj(6, zlib.DEFLATED, -15)
    return len(c.compress(bytes(data)) + c.flush())


def lexical_coding(lex: dict, lb: "Budget") -> dict:
    """C1-C6 on one lexical section: each re-encoding's bytes, counted."""
    terms, dfs = lex["terms"], lex["dfs"]
    front = 0
    prev = b""
    for t, df in zip(terms, dfs):
        shared = 0
        limit = min(len(prev), len(t))
        while shared < limit and prev[shared] == t[shared]:
            shared += 1
        front += vlen(shared) + vlen(len(t) - shared) + (len(t) - shared) + vlen(df)
        prev = t
    dict_before = sum(v for k, v in lb.parts.items() if k.startswith("2 "))
    plain_varint_dict = sum(vlen(len(t)) + len(t) + vlen(df) for t, df in zip(terms, dfs))
    gaps = tf_v = folded = 0
    start = 0
    ids, tfs = lex["doc_ids"], lex["tfs"]
    for df in dfs:
        last = -1
        for k in range(start, start + df):
            d = ids[k]
            gap = d - last - 1 if last >= 0 else d
            gaps += vlen(gap)
            last = d
            tf = tfs[k]
            tf_v += vlen(tf)
            folded += vlen((gap << 1) | (1 if tf == 1 else 0)) + (0 if tf == 1 else vlen(tf))
        start += df
    postings_before = 8 * len(ids)
    lengths_before = 4 * len(lex["doc_lengths"])
    lengths_v = sum(vlen(x) for x in lex["doc_lengths"])
    positions_before = len(lex["positions"])
    offsets_before = len(lex["offsets"])
    out = {
        "lexical_before": lb.size,
        "C1 dictionary: front-coded terms + df varint (start, count derived)": {
            "before": dict_before, "after": front, "saved": dict_before - front,
            "without front coding (length + bytes + df varints)": plain_varint_dict},
        "C2 postings: document gap varint + tf varint": {
            "before": postings_before, "after": gaps + tf_v, "saved": postings_before - gaps - tf_v,
            "gap_varint_bytes": gaps, "tf_varint_bytes": tf_v},
        "C2b postings: gap varint with tf==1 folded into its low bit, else + tf varint": {
            "before": postings_before, "after": folded, "saved": postings_before - folded},
        "C3 document lengths as varints": {"before": lengths_before, "after": lengths_v,
                                            "saved": lengths_before - lengths_v},
        "C5 offsets section left out (highlights re-tokenized from the hit text)": {
            "before": offsets_before, "saved": offsets_before},
        "C6 positions and offsets both left out (no phrase find)": {
            "before": positions_before + offsets_before, "saved": positions_before + offsets_before},
        "deflate of each part (reference: what redundancy is left)": {
            "postings": deflate_size(lex["doc_ids"].tobytes()) + deflate_size(lex["tfs"].tobytes()),
            "positions": deflate_size(lex["positions"]) if positions_before else 0,
            "offsets": deflate_size(lex["offsets"]) if offsets_before else 0,
        },
    }
    if offsets_before:
        # C5b: the offsets kept, one byte per token when it can: the
        # codepoints between the previous token's end and this token's start
        # (zigzag, so an overlap stays representable) and the length, as two
        # nibbles; a nibble of 15 escapes to a varint after the byte. The
        # token count per document as a varint.
        region = lex["offsets"]
        p = 0
        packed = 0
        for _ in range(len(lex["doc_lengths"])):
            (count,) = struct.unpack_from("<I", region, p)
            p += 4
            packed += vlen(count)
            start = end = 0
            for _ in range(count):
                gap, p = read_varint(region, p)
                length, p = read_varint(region, p)
                start += gap
                sep = start - end
                zz = (sep << 1) if sep >= 0 else ((-sep << 1) - 1)
                packed += 1 + (vlen(zz) if zz >= 15 else 0) + (vlen(length) if length >= 15 else 0)
                end = start + length
        out["C5b offsets kept, one byte per token (separator and length nibbles)"] = {
            "before": offsets_before, "after": packed, "saved": offsets_before - packed}
    c_saved = (dict_before - front) + (postings_before - folded) + (lengths_before - lengths_v)
    out["C1+C2b+C3 saved"] = c_saved
    out["C1+C2b+C3+C5 saved"] = c_saved + offsets_before
    return out


def cmd_candidates(index: Path, lz4: bool) -> dict:
    loaded = load_index(index)
    require_text_twice(loaded, "candidates")
    total = loaded["total"]
    out = {"index": index.name, "generation": loaded["generation"], "total_bytes": total, "candidates": {}}
    cand = out["candidates"]
    docs_budget, records = loaded["documents"]
    src = loaded.get("source")
    n = len(records)

    # A. Chunk records refer to source spans.
    if src:
        located = locate_chunks(loaded)
        # Round trip: rebuild every span-referenced chunk's text from the source.
        text = src["text"]
        for r, loc in zip(records, located):
            if loc is None:
                continue
            f = src["files"][loc[0]]
            start = f["toff"] + loc[1]
            if text[start:start + len(r["text"])] != r["text"]:
                raise SystemExit("span round trip failed")
        spanned = [(r, loc) for r, loc in zip(records, located) if loc is not None]
        text_saved = sum(len(r["text"]) for r, _ in spanned)
        a1 = docs_budget.size - text_saved + 4 * n
        path_saved = sum(len(r["path"]) for r, _ in spanned)
        a2 = a1 - path_saved
        a3 = a2 - 10 * n
        # A4: every fixed field as a varint (the ten u32 fields and two u16,
        # plus the new span offset), text length kept as the span length.
        fixed_varint = 0
        for r, loc in zip(records, located):
            fields = [len(r["id"]) // 2, 0 if loc else len(r["path"]), len(r["text"]), r["vec"],
                      r["start"], r["end"] - r["start"], r["lab_len"], r["chunker"], r["depth"],
                      r["heading"], r["src"] if r["src"] != 0xFFFFFFFF else 0, r["sp_len"],
                      loc[1] if loc else 0]
            fixed_varint += sum(vlen(v) for v in fields)
        a4 = a3 - (48 * n) + fixed_varint
        cand["A chunk text as source spans"] = {
            "documents_before": docs_budget.size,
            "chunks_spanned": len(spanned), "chunks_inline": n - len(spanned),
            "A1 text replaced by a u32 span offset": a1,
            "A2 + path dropped (from the source table)": a2,
            "A3 + chunk id as 10 raw bytes": a3,
            "A4 + fixed fields as varints": a4,
            "saved_A1": docs_budget.size - a1, "saved_A1_to_A4": docs_budget.size - a4,
            "round_trip": "every spanned chunk's text rebuilt from the source equals the stored text",
        }

    # A'. The inverse: the source section keeps only the bytes no chunk
    # holds, plus a u32 byte offset per chunk; read_span rebuilds a file from
    # its chunks' text (resident in the documents section) and those gaps.
    if src:
        located = locate_chunks(loaded)
        per_file = {}
        broken = set()
        for r, loc in zip(records, located):
            if r["src"] == 0xFFFFFFFF:
                continue
            if loc is None:
                broken.add(r["src"])
            else:
                per_file.setdefault(loc[0], []).append((loc[1], r["text"]))
        text = src["text"]
        gap_bytes = whole_bytes = files_whole = rebuilt_files = 0
        for i, f in enumerate(src["files"]):
            body = text[f["toff"]:f["toff"] + f["tlen"]]
            if i in broken or i not in per_file:
                whole_bytes += f["tlen"]
                files_whole += 1
                continue
            covered = bytearray(f["tlen"])
            rebuilt = bytearray(f["tlen"])
            for at, chunk in per_file[i]:
                rebuilt[at:at + len(chunk)] = chunk
                covered[at:at + len(chunk)] = b"\x01" * len(chunk)
            gaps = [k for k, c in enumerate(covered) if not c]
            for k in gaps:
                rebuilt[k] = body[k]
            gap_bytes += len(gaps)
            if hashlib.sha256(bytes(rebuilt)).digest() != f["sha"]:
                raise SystemExit(f"A' round trip failed for file {i}")
            rebuilt_files += 1
        spanned = sum(1 for loc in located if loc is not None)
        source_bytes = bound_file(loaded, "source-").size
        after = source_bytes - len(text) + gap_bytes + whole_bytes + 4 * spanned
        # The record coding that goes with it: per-chunk path dropped (the
        # source table's, by source_doc_index), chunk id as 10 raw bytes,
        # the fixed fields as varints (no span offset: it is in the source).
        path_saved = sum(len(r["path"]) for r in records if r["src"] != 0xFFFFFFFF and r["src"] < len(src["files"]))
        fixed_varint = 0
        for r in records:
            dropped = r["src"] != 0xFFFFFFFF and r["src"] < len(src["files"])
            fields = [len(r["id"]) // 2, 0 if dropped else len(r["path"]), len(r["text"]), r["vec"],
                      r["start"], r["end"] - r["start"], r["lab_len"], r["chunker"], r["depth"],
                      r["heading"], r["src"] if r["src"] != 0xFFFFFFFF else 0, r["sp_len"]]
            fixed_varint += sum(vlen(v) for v in fields)
        records_after = docs_budget.size - path_saved - 10 * n - 44 * n + fixed_varint
        cand["A' source keeps only bytes no chunk holds"] = {
            "documents_after_record_coding (path dropped, raw ids, varint fields)": records_after,
            "documents_saved_by_record_coding": docs_budget.size - records_after,
            "source_before": source_bytes, "source_after": after, "saved": source_bytes - after,
            "files_rebuilt_from_chunks": rebuilt_files, "files_kept_whole": files_whole,
            "gap_bytes": gap_bytes, "whole_file_bytes": whole_bytes, "chunk_offsets": 4 * spanned,
            "round_trip": "every rebuilt file's sha256 equals the source table's",
        }

    # B. Source text block-compressed.
    if src:
        text = src["text"]
        rows = [compress_blocks(text, block, 6) for block in (16384, 65536, 262144)]
        rows.append(compress_blocks(text, 65536, 1))
        rows.append(compress_blocks(text, 65536, 9))
        b = {"text_before": len(text), "deflate": rows, "per_file": per_file_compress(src, 6),
             "file_aligned_64k": file_aligned_compress(src, 65536, 6),
             "file_aligned_16k": file_aligned_compress(src, 16384, 6)}
        if lz4:
            started = time.perf_counter()
            lz = sum(lz4_block_size(text[at:at + 65536]) for at in range(0, len(text), 65536))
            blocks = (len(text) + 65535) // 65536
            b["lz4_style_64k"] = {"compressed": lz, "block_table": 8 * blocks,
                                  "section_text_after": lz + 8 * blocks,
                                  "python_seconds": round(time.perf_counter() - started, 1)}
        cand["B source text block-compressed"] = b

    # C. Lexical coding.
    lex = loaded["lexical"]
    lb = bound_file(loaded, "lexical-")
    cand["C lexical coding"] = lexical_coding(lex, lb)
    if "filename_lexical" in loaded:
        fb = bound_file(loaded, "filename-lexical-")
        cand["F2 filename lexical section, same coding"] = lexical_coding(loaded["filename_lexical"], fb)

    # D. State that refers to the source table.
    state = loaded.get("state")
    if state and src:
        recs = state["records"]
        # Paths, sha256 and size are the source table's for every file that
        # has source bytes (matched by path in the same sorted order).
        src_by_path = {f["path"]: f for f in src["files"]}
        shared = [(r, p) for r, p in zip(recs, state["paths"])
                  if p in src_by_path and src_by_path[p]["sha"] == r["sha"]]
        saved = sum(32 + len(p) + 8 for _, p in shared)
        sb = bound_file(loaded, "state-")
        cand["D state refers to the source table"] = {
            "state_before": sb.size, "files_shared": len(shared), "files": len(recs),
            "saved (sha256 + path + size per shared file)": saved,
            "deflate of the whole state section (reference)": deflate_size(
                (index / sb.name).read_bytes())}

    # E. Filename catalog without the stems and ids it can derive.
    if "catalog" in loaded:
        cb, cat = loaded["catalog"]
        derivable = sum(len(r["text"]) + len(r["id"]) for r in cat)
        cand["F filename catalog without derivable bytes"] = {
            "catalog_before": cb.size,
            "saved (stem text and copied chunk ids)": derivable,
            "note": "a catalog record could be (body anchor ordinal) only; paths, stems, "
                    "ids, lines and labels are the anchor chunk's"}
    return out


def cmd_codec_blocks(index: Path, out_dir: Path) -> dict:
    """Write the source text area (`plain.bin`) and its 64 KiB blocks
    (`blocks.bin`: per block u32 plain length, u32 deflate length, u32 LZ4
    length, the raw-deflate bytes (zlib level 6), the LZ4 bytes) for the Zig
    probe in `scripts/prototypes/s6t3/`."""
    loaded = load_index(index)
    if "source" not in loaded:
        raise SystemExit("codec-blocks: this index has no source section")
    require_text_twice(loaded, "codec-blocks")
    text = loaded["source"]["text"]
    out_dir.mkdir(parents=True, exist_ok=True)
    blob = bytearray()
    deflated = lz = 0
    for at in range(0, len(text), 65536):
        piece = text[at:at + 65536]
        c = zlib.compressobj(6, zlib.DEFLATED, -15)
        d = c.compress(piece) + c.flush()
        z = lz4_compress(piece)
        blob += struct.pack("<III", len(piece), len(d), len(z)) + d + z
        deflated += len(d)
        lz += len(z)
    (out_dir / "plain.bin").write_bytes(text)
    (out_dir / "blocks.bin").write_bytes(bytes(blob))
    # postings.bin: u32 term count, u32 posting count, u32 document count,
    # the df of every term (u32), today's 8-byte postings, then the same
    # postings as C2b (per term: gap varint with tf == 1 in its low bit, a tf
    # varint when tf > 1), for the Zig probe's open-time decode comparison.
    lex = loaded["lexical"]
    ids, tfs, dfs = lex["doc_ids"], lex["tfs"], lex["dfs"]
    folded = bytearray()
    at = 0
    for df in dfs:
        last = -1
        for k in range(at, at + df):
            gap = ids[k] - last - 1 if last >= 0 else ids[k]
            last = ids[k]
            put_varint(folded, (gap << 1) | (1 if tfs[k] == 1 else 0))
            if tfs[k] != 1:
                put_varint(folded, tfs[k])
        at += df
    fixed = bytearray()
    for d, t in zip(ids, tfs):
        fixed += struct.pack("<II", d, t)
    head = struct.pack("<III", len(dfs), len(ids), len(lex["doc_lengths"]))
    (out_dir / "postings.bin").write_bytes(head + struct.pack(f"<{len(dfs)}I", *dfs) + bytes(fixed) + bytes(folded))
    return {"index": index.name, "plain": len(text), "deflate": deflated, "lz4": lz,
            "blocks": (len(text) + 65535) // 65536, "postings_fixed": len(fixed),
            "postings_c2b": len(folded)}


CORPORA = ["timing-1k", "timing-10k", "prose-1k", "prose-10k", "tamil-1k", "tamil-10k", "fixtures", "family"]
SECTION_ORDER = ["documents", "lexical", "source", "state", "filenames", "filename-lexical", "MANIFEST", "INDEX-STATE.json"]


def _kind(name: str) -> str:
    for kind in ("filename-lexical", "filenames", "documents", "lexical", "source", "state"):
        if name.startswith(kind + "-"):
            return kind
    return name


def _sections(budget: dict) -> dict:
    out = {}
    for f in budget["files"]:
        if f["bytes"] or f["file"] != "WRITER.LOCK":
            out[_kind(f["file"])] = out.get(_kind(f["file"]), 0) + f["bytes"]
    out.pop("WRITER.LOCK", None)
    return out


def _n(value) -> str:
    return f"{value:,}"


def _r(value: float) -> str:
    return f"{value:.2f}"


def cmd_tables(raw: Path) -> str:
    """The Markdown tables of docs/evidence/s6-t3/tables.md from the raw JSON."""
    lines = []
    load = lambda kind, corpus: json.loads((raw / f"{kind}-{corpus}.json").read_text(encoding="utf-8"))
    rows = {}
    for corpus in CORPORA:
        b, bf = load("budget", corpus), load("budget", corpus + "-fn")
        d, c = load("duplication", corpus + "-fn"), load("candidates", corpus + "-fn")
        src = next(f for f in bf["files"] if _kind(f["file"]) == "source")
        lex = next(f for f in bf["files"] if _kind(f["file"]) == "lexical")
        rows[corpus] = {"b": b, "bf": bf, "d": d, "c": c["candidates"], "files": src["counts"]["files"],
                        "corpus": src["parts"]["text (original file bytes)"], "lex": lex["counts"]}
        plain, fn = _sections(b), _sections(bf)
        for kind in ("documents", "lexical", "source", "state"):
            if plain[kind] != fn[kind]:
                raise SystemExit(f"{corpus}: {kind} differs with the file-name channel")

    lines += ["## 1. Corpora", "",
              "| Corpus | Files | Corpus bytes | Chunks | Distinct terms | Postings | Tokens |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for corpus, r in rows.items():
        x = r["lex"]
        lines.append(f"| {corpus} | {_n(r['files'])} | {_n(r['corpus'])} | {_n(x['documents'])} | "
                     f"{_n(x['terms'])} | {_n(x['postings'])} | {_n(x['tokens'])} |")
    lines += ["", "## 2. Index size against corpus size, one generation", "",
              "| Corpus | Corpus bytes | Index bytes | Ratio | Index bytes with the file-name channel | Ratio |",
              "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for corpus, r in rows.items():
        t, tf = r["b"]["total_bytes"], r["bf"]["total_bytes"]
        lines.append(f"| {corpus} | {_n(r['corpus'])} | {_n(t)} | {_r(t / r['corpus'])} | {_n(tf)} | "
                     f"{_r(tf / r['corpus'])} |")
    lines += ["", "## 3. Bytes per section file (file-name channel on)", "",
              "| Corpus | " + " | ".join(SECTION_ORDER) + " | Total |",
              "| --- | " + " | ".join("---:" for _ in SECTION_ORDER) + " | ---: |"]
    for corpus, r in rows.items():
        s = _sections(r["bf"])
        lines.append(f"| {corpus} | " + " | ".join(_n(s.get(k, 0)) for k in SECTION_ORDER)
                     + f" | {_n(r['bf']['total_bytes'])} |")
    lines += ["", "Shares of the index:", "",
              "| Corpus | " + " | ".join(SECTION_ORDER[:6]) + " |",
              "| --- | " + " | ".join("---:" for _ in SECTION_ORDER[:6]) + " |"]
    for corpus, r in rows.items():
        s = _sections(r["bf"])
        t = r["bf"]["total_bytes"]
        lines.append(f"| {corpus} | " + " | ".join(f"{100 * s.get(k, 0) / t:.1f} %" for k in SECTION_ORDER[:6]) + " |")

    lines += ["", "## 4. Inside each section (file-name channel on)", "",
              "Every row's parts sum to the file's size (`index_size_budget.py budget` refuses otherwise).", ""]
    for corpus, r in rows.items():
        lines += [f"### {corpus}", "", "| File | Part | Bytes | Share of file | Share of index |",
                  "| --- | --- | ---: | ---: | ---: |"]
        t = r["bf"]["total_bytes"]
        for f in sorted(r["bf"]["files"], key=lambda f: SECTION_ORDER.index(_kind(f["file"]))
                        if _kind(f["file"]) in SECTION_ORDER else 99):
            if f["file"] == "WRITER.LOCK":
                continue
            for part, nbytes in f["parts"].items():
                share = f"{100 * nbytes / f['bytes']:.1f} %" if f["bytes"] else "-"
                lines.append(f"| {f['file']} | {part} | {_n(nbytes)} | {share} | {100 * nbytes / t:.2f} % |")
            lines.append(f"| {f['file']} | **total** | **{_n(f['bytes'])}** | 100 % | {100 * f['bytes'] / t:.2f} % |")
        lines.append("")

    lines += ["## 5. Text stored more than once (measured)", "",
              "| Corpus | Corpus bytes | Chunk text | Source text | Chunks found as exact source spans | Chunk bytes not found | Chunk overlap bytes | Source bytes in no chunk |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for corpus, r in rows.items():
        d = r["d"]
        lines.append(f"| {corpus} | {_n(r['corpus'])} | {_n(d['chunk_text_bytes'])} | {_n(d['source_text_bytes'])} | "
                     f"{_n(d['chunks_found_in_source'])} of {_n(d['chunks'])} | {_n(d['chunk_text_bytes_not_found'])} | "
                     f"{_n(d['chunk_overlap_bytes'])} | {_n(d['source_bytes_not_in_any_chunk'])} |")
    lines += ["", "Other fields held by more than one section (file-name channel on):", "",
              "| Corpus | Paths in documents (per chunk) | Paths in source table | Paths in state | Paths in file-name catalog | sha256 in state and source (each) | Chunk ids copied into the catalog | Stems in the catalog | Dictionary count + start (derivable) | Section paths |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for corpus, r in rows.items():
        d = r["d"]
        st = d.get("state_repeats", {})
        cat = d.get("filename_catalog_repeats", {})
        dr = d["dictionary_redundant"]
        lines.append(f"| {corpus} | {_n(d['paths']['documents (one per chunk)'])} | {_n(d['paths']['source file table'])} | "
                     f"{_n(d['paths'].get('state', 0))} | {_n(cat.get('paths', 0))} | "
                     f"{_n(st.get('sha256 also in source table (32 B per file)', 0))} | "
                     f"{_n(cat.get('chunk ids copied from body anchors', 0))} | "
                     f"{_n(cat.get('stems (record text, derivable from paths)', 0))} | "
                     f"{_n(sum(dr.values()))} | {_n(d['section_paths_bytes'])} |")

    lines += ["", "## 6. Candidates: bytes saved, measured on prototype re-encodings (file-name channel on)", "",
              "| Corpus | A1 text as spans | A1-A4 records | A' source residual | A' record coding | B source deflate 64 KiB | C1 dictionary | C2b postings | C3 lengths | C5 offsets out | C5b offsets one byte per token | C6 positions + offsets out | D state | F catalog | F2 file-name lexical |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for corpus, r in rows.items():
        c = r["c"]
        a = c["A chunk text as source spans"]
        bsec = c["B source text block-compressed"]
        d64 = next(x for x in bsec["deflate"] if x["block_bytes"] == 65536 and x["level"] == 6)
        l = c["C lexical coding"]
        f2 = c.get("F2 filename lexical section, same coding", {}).get("C1+C2b+C3 saved", 0)
        lines.append(" | ".join([
            f"| {corpus}", _n(a["saved_A1"]), _n(a["saved_A1_to_A4"]),
            _n(c["A' source keeps only bytes no chunk holds"]["saved"]),
            _n(c["A' source keeps only bytes no chunk holds"]["documents_saved_by_record_coding"]),
            _n(bsec["text_before"] - d64["section_text_after"]),
            _n(l["C1 dictionary: front-coded terms + df varint (start, count derived)"]["saved"]),
            _n(l["C2b postings: gap varint with tf==1 folded into its low bit, else + tf varint"]["saved"]),
            _n(l["C3 document lengths as varints"]["saved"]),
            _n(l["C5 offsets section left out (highlights re-tokenized from the hit text)"]["saved"]),
            _n(l["C5b offsets kept, one byte per token (separator and length nibbles)"]["saved"]),
            _n(l["C6 positions and offsets both left out (no phrase find)"]["saved"]),
            _n(c["D state refers to the source table"]["saved (sha256 + path + size per shared file)"]),
            _n(c["F filename catalog without derivable bytes"]["saved (stem text and copied chunk ids)"]),
            _n(f2)]) + " |")
    lines += ["", "Source text area under each codec (bytes after, block table included):", "",
              "| Corpus | Text | deflate 16 KiB L6 | deflate 64 KiB L1 | deflate 64 KiB L6 | deflate 64 KiB L9 | deflate 256 KiB L6 | deflate per file L6 | deflate file-aligned 16 KiB L6 | deflate file-aligned 64 KiB L6 | LZ4-style 64 KiB |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for corpus, r in rows.items():
        bsec = r["c"]["B source text block-compressed"]
        pick = lambda blk, lvl: next(x for x in bsec["deflate"] if x["block_bytes"] == blk and x["level"] == lvl)["section_text_after"]
        lines.append(f"| {corpus} | {_n(bsec['text_before'])} | {_n(pick(16384, 6))} | {_n(pick(65536, 1))} | "
                     f"{_n(pick(65536, 6))} | {_n(pick(65536, 9))} | {_n(pick(262144, 6))} | "
                     f"{_n(bsec['per_file']['section_text_after'])} | {_n(bsec['file_aligned_16k']['section_text_after'])} | "
                     f"{_n(bsec['file_aligned_64k']['section_text_after'])} | {_n(bsec['lz4_style_64k']['section_text_after'])} |")

    lines += ["", "## 7. Projection: text once in the source, chunks as spans (A), then compressed (B)", "",
              "Each step's saving is its measured re-encoding above; the steps touch different bytes, so they add.",
              "Ratio = index bytes / corpus bytes.", "",
              "| Corpus | Today | 1. lexical coding (C1, C2b, C3) | 2. + chunk spans (A1-A4) | 3. + offsets one byte per token (C5b) | 4. + state, catalog (D, F, F2) | 5. + source deflate 64 KiB (B) |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for channel in ("off", "on"):
        for corpus, r in rows.items():
            c = r["c"]
            l = c["C lexical coding"]
            bsec = c["B source text block-compressed"]
            d64 = next(x for x in bsec["deflate"] if x["block_bytes"] == 65536 and x["level"] == 6)
            total = (r["bf"] if channel == "on" else r["b"])["total_bytes"]
            steps = [total]
            steps.append(steps[-1] - l["C1+C2b+C3 saved"])
            steps.append(steps[-1] - c["A chunk text as source spans"]["saved_A1_to_A4"])
            steps.append(steps[-1] - l["C5b offsets kept, one byte per token (separator and length nibbles)"]["saved"])
            four = c["D state refers to the source table"]["saved (sha256 + path + size per shared file)"]
            if channel == "on":
                four += (c["F filename catalog without derivable bytes"]["saved (stem text and copied chunk ids)"]
                         + c["F2 filename lexical section, same coding"]["C1+C2b+C3 saved"])
            steps.append(steps[-1] - four)
            steps.append(steps[-1] - (bsec["text_before"] - d64["section_text_after"]))
            cells = [f"{_n(v)} ({_r(v / r['corpus'])})" for v in steps]
            lines.append(f"| {corpus} (channel {channel}) | " + " | ".join(cells) + " |")
    lines += ["", "## 8. Projection, the other order: text stays in the chunks, the source keeps the rest (A')", "",
              "| Corpus | Today | 1. lexical coding (C1, C2b, C3) | 2. + source residual and record coding (A') | 3. + offsets one byte per token (C5b) | 4. + state, catalog (D, F, F2) | 4 with the offsets left out instead (C5) |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for channel in ("off", "on"):
        for corpus, r in rows.items():
            c = r["c"]
            l = c["C lexical coding"]
            ap = c["A' source keeps only bytes no chunk holds"]
            total = (r["bf"] if channel == "on" else r["b"])["total_bytes"]
            steps = [total]
            steps.append(steps[-1] - l["C1+C2b+C3 saved"])
            steps.append(steps[-1] - ap["saved"] - ap["documents_saved_by_record_coding"])
            steps.append(steps[-1] - l["C5b offsets kept, one byte per token (separator and length nibbles)"]["saved"])
            four = c["D state refers to the source table"]["saved (sha256 + path + size per shared file)"]
            if channel == "on":
                four += (c["F filename catalog without derivable bytes"]["saved (stem text and copied chunk ids)"]
                         + c["F2 filename lexical section, same coding"]["C1+C2b+C3 saved"])
            steps.append(steps[-1] - four)
            steps.append(steps[-1] - (l["C5 offsets section left out (highlights re-tokenized from the hit text)"]["saved"] - l["C5b offsets kept, one byte per token (separator and length nibbles)"]["saved"]))
            cells = [f"{_n(v)} ({_r(v / r['corpus'])})" for v in steps]
            lines.append(f"| {corpus} (channel {channel}) | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def main(argv: list) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("command", choices=("budget", "duplication", "candidates", "codec-blocks", "tables"))
    parser.add_argument("index", type=Path, help="an index directory (tables: the raw JSON directory)")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--lz4", action="store_true")
    parser.add_argument("--blocks-dir", type=Path, help="codec-blocks: where to write")
    args = parser.parse_args(argv[1:])
    if args.command == "budget":
        result = cmd_budget(args.index)
    elif args.command == "duplication":
        result = cmd_duplication(args.index)
    elif args.command == "candidates":
        result = cmd_candidates(args.index, args.lz4)
    elif args.command == "codec-blocks":
        result = cmd_codec_blocks(args.index, args.blocks_dir)
    else:
        text = cmd_tables(args.index)
        if args.out:
            args.out.write_text(text, encoding="utf-8")
        print(text, end="")
        return 0
    text = json.dumps(result, indent=1, default=str)
    if args.out:
        args.out.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
