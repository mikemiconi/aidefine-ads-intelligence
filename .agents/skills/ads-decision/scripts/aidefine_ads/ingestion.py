"""Strict readers for bounded aggregate exports. Never extract archives to disk."""

import csv
import io
import json
import re
import stat
import zipfile
from decimal import Decimal
from pathlib import Path, PurePosixPath

from .schemas import key

LIMIT = 16 * 1024 * 1024
MAX_ROWS = 50000
SUPPORTED = {".csv", ".tsv", ".json", ".xlsx"}


def unique(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise ValueError("Duplicate JSON key")
        d[k] = v
    return d


def reject(s):
    raise ValueError("Invalid literal")


def parse_json(raw):
    return json.loads(raw, parse_float=Decimal, object_pairs_hook=unique, parse_constant=reject)


def archive(raw, xlsx=False):
    if len(raw) > LIMIT:
        raise ValueError("File too large")
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            infos = z.infolist()
            if len(infos) > (256 if xlsx else 24) or sum(i.file_size for i in infos) > LIMIT:
                raise ValueError("Archive exceeds limits")
            entries = {}
            names = set()
            for i in infos:
                p = PurePosixPath(i.filename)
                norm = "/".join(p.parts).casefold()
                if (
                    p.is_absolute()
                    or ".." in p.parts
                    or "\\" in i.filename
                    or ":" in i.filename
                    or stat.S_ISLNK(i.external_attr >> 16)
                    or i.flag_bits & 1
                    or i.file_size > max(65536, i.compress_size * 180)
                    or norm in names
                    or "\x00" in i.orig_filename
                    or i.compress_type not in (0, 8)
                ):
                    raise ValueError("Unsafe ZIP member")
                names.add(norm)
                if i.is_dir():
                    continue
                if xlsx:
                    if norm.endswith((".bin", ".exe", ".vml")) or any(
                        x in norm
                        for x in (
                            "externallinks/",
                            "embeddings/",
                            "macrosheets/",
                            "connections.xml",
                            "querytables/",
                        )
                    ):
                        raise ValueError("Active workbook content")
                    if norm.endswith((".xml", ".rels")):
                        buf = z.read(i)
                        if b"\0" in buf or re.search(
                            rb'<!\s*(DOCTYPE|ENTITY)|TargetMode\s*=\s*["\x27]External|macroEnabled|<(\w+:)?f(?:\s|/?>)',
                            buf,
                            re.IGNORECASE,
                        ):
                            raise ValueError("Unsafe XML, external link or formula")
                        buf.decode("utf-8-sig")
                elif p.suffix.lower() not in SUPPORTED:
                    raise ValueError("Only supported exports in ZIP")
                entries[i.filename] = z.read(i)
            if not entries:
                raise ValueError("Empty archive")
            return entries
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, EOFError) as e:
        raise ValueError("Invalid archive") from e


def objects(rows):
    it = iter(rows)
    h = next(it, None)
    if not h or len(h) > 160:
        raise ValueError("Empty input or too many columns")
    names = [str(x).strip() if x is not None else "" for x in h]
    if not all(names) or len({key(x) for x in names}) != len(names):
        raise ValueError("Missing or duplicate headers")
    out = []
    for i, r in enumerate(it, 2):
        if all(x is None or x == "" for x in r):
            continue
        if len(r) != len(h):
            raise ValueError(f"Column count at record {i}")
        if i > MAX_ROWS + 1:
            raise ValueError("Too many rows")
        out.append(dict(zip(names, r, strict=True)))
    return out


def workbook(raw):
    archive(raw, True)
    try:
        import defusedxml
        import openpyxl

        if not openpyxl.DEFUSEDXML or not defusedxml:
            raise ValueError("Hardened XML reader required")
    except ImportError as e:
        raise ValueError(
            "XLSX requires openpyxl and defusedxml. Alternatively export CSV."
        ) from e
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        try:
            book = openpyxl.load_workbook(
                io.BytesIO(raw), read_only=True, data_only=False, keep_links=False
            )
            try:
                result = []
                for ws in book.worksheets:
                    if ws.sheet_state != "visible":
                        raise ValueError("Hidden sheets unsupported")
                    if not ws.max_row or not ws.max_column:
                        ws.calculate_dimension(force=True)
                    if (
                        ws.max_row > MAX_ROWS + 1
                        or ws.max_column > 160
                        or ws.max_row * ws.max_column > 1000000
                    ):
                        raise ValueError("Sheet too large")

                    def rows(ws=ws):
                        for row in ws:
                            if any(c.data_type in ("f", "e") for c in row):
                                raise ValueError("Formula or error cell")
                            yield [
                                c.value.date()
                                if getattr(c, "is_date", False)
                                and hasattr(c.value, "date")
                                and c.value.time().isoformat() == "00:00:00"
                                else c.value
                                for c in row
                            ]

                    result.extend(objects(rows()))
                    if len(result) > MAX_ROWS:
                        raise ValueError("Too many rows")
                return result
            finally:
                book.close()
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError("Malformed workbook") from exc


def decode(raw):
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    return raw.decode("utf-8-sig")


def unpack(raw, ext):
    if not raw or len(raw) > LIMIT:
        raise ValueError("Empty or oversize file")
    if ext == ".zip":
        result = []
        for name, buf in archive(raw).items():
            result.extend(unpack(buf, Path(name).suffix.lower()))
            if len(result) > MAX_ROWS:
                raise ValueError("Too many rows")
        return result
    if ext == ".xlsx":
        return workbook(raw)
    if ext == ".json":
        data = parse_json(decode(raw))
        if isinstance(data, dict):
            if all(x in data for x in ["ads", "ga4", "backend"]):
                raise ValueError("Field Lab format. Use lab explicitly.")
            data = data.get("rows", [data])
        if (
            not isinstance(data, list)
            or len(data) > MAX_ROWS
            or any(not isinstance(x, dict) or len(x) > 160 for x in data)
        ):
            raise ValueError("Expected JSON rows")
        return data
    if ext not in (".csv", ".tsv"):
        raise ValueError("Unknown format")
    s = decode(raw)
    if "\0" in s:
        raise ValueError("Binary input")
    header = s.splitlines()[0] if s else ""
    sep = "\t" if ext == ".tsv" else max(",;\t", key=header.count)
    return objects(csv.reader(io.StringIO(s, newline=""), delimiter=sep, strict=True))


def read(path):
    p = Path(path)
    if p.is_symlink() or not p.is_file() or p.stat().st_size > LIMIT:
        raise ValueError("Expected regular bounded export")
    return unpack(p.read_bytes(), p.suffix.lower())
