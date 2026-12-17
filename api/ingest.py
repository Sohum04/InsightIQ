"""Bounded ingestion. Never use the client filename as a filesystem path."""
import csv
from io import BytesIO, TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

import pandas as pd
from fastapi import HTTPException
from openpyxl import load_workbook

MAX_BYTES = 5 * 1024**2
MAX_EXPANDED = 20 * 1024**2
MAX_ROWS = 50_000
MAX_COLUMNS = 200
MAX_CELLS = 500_000
MAX_TEXT = 8_000_000


def validate_archive(source):
    with ZipFile(source) as archive:
        entries = archive.infolist()
        names = set(archive.namelist())
        if len(entries) > 256 or sum(e.file_size for e in entries) > MAX_EXPANDED:
            raise HTTPException(413, "Workbook exceeds the expanded size or entry limit.")
        if (len(names) != len(entries) or "xl/workbook.xml" not in names
                or any(e.flag_bits & 1 or e.compress_type not in (0, 8) for e in entries)
                or any(n.lower().endswith(".bin") for n in names)):
            raise HTTPException(422, "Use a standard, unencrypted XLSX workbook.")
        # Check actual decompressed output and CRC before handing off to Excel parsing.
        remaining = MAX_EXPANDED
        for entry in entries:
            with archive.open(entry) as part:
                while chunk := part.read(65536):
                    remaining -= len(chunk)
                    if remaining < 0:
                        raise HTTPException(413, "Expanded workbook is too large.")


def frame_from_rows(rows, *, excel=False):
    headers = None
    records = []
    text_size = 0
    for position, values in enumerate(rows):
        if excel and position > MAX_ROWS:
            raise HTTPException(413, "Worksheet extends beyond the row limit.")
        row = list(values)
        if not row or all(v is None for v in row):
            continue
        if len(row) > MAX_COLUMNS:
            raise HTTPException(413, "Maximum 200 columns.")
        for value in row:
            if isinstance(value, str):
                if "\x00" in value:
                    raise HTTPException(422, "Unexpected binary data.")
                text_size += len(value)
                if len(value) > 32767 or text_size > MAX_TEXT:
                    raise HTTPException(413, "Cell text exceeds the import limit.")
        if headers is None:
            headers = [str(v).strip() if v is not None else "" for v in row]
            if not all(headers) or any(len(h) > 128 for h in headers):
                raise HTTPException(422, "Provide column names of 1–128 characters.")
            if len(set(h.casefold() for h in headers)) != len(headers):
                raise HTTPException(422, "Duplicate column names. Give each column a unique name.")
            continue
        if excel and len(row) < len(headers):
            row.extend([None] * (len(headers) - len(row)))
        if len(row) != len(headers):
            raise HTTPException(422, "A row has a different number of fields than the header.")
        if len(records) >= MAX_ROWS or (len(records) + 1) * len(headers) > MAX_CELLS:
            raise HTTPException(413, "Maximum 50,000 rows and 500,000 data cells.")
        records.append(row)
    if not records:
        raise HTTPException(422, "Include a header and at least one data row.")
    return pd.DataFrame.from_records(records, columns=headers)


def parse_file(name: str, content: bytes) -> pd.DataFrame:
    if len(content) > MAX_BYTES:
        raise HTTPException(413, "File exceeds 5 MiB.")
    if not name or len(name) > 200 or any(c in name for c in "/\\\r\n\0"):
        raise HTTPException(422, "Invalid filename.")
    extension = Path(name).suffix.lower()
    if extension not in {".csv", ".xlsx"}:
        raise HTTPException(415, "Only CSV and XLSX files are supported.")
    source = BytesIO(content)
    try:
        if extension == ".csv":
            with TextIOWrapper(source, encoding="utf-8-sig", newline="") as stream:
                return frame_from_rows(csv.reader(stream, strict=True))
        validate_archive(source)
        book = load_workbook(source, read_only=True, data_only=True, keep_links=False)
        try:
            sheet = book.worksheets[0]
            # Ignore inaccurate workbook dimensions and validate actual rows.
            sheet.reset_dimensions()
            return frame_from_rows(sheet.iter_rows(values_only=True), excel=True)
        finally:
            book.close()
    except HTTPException:
        raise
    except Exception as error:
        # Parser diagnostics can contain private cell values.
        raise HTTPException(422, "Cannot read file. Use UTF-8 CSV or a valid XLSX workbook.") from error
