"""Bounded Excel inspection and mapping into the existing reviewed importer.

No files, contacts, permissions, consents or messages are written by this module.
Formula cells are never evaluated and external workbook links are not followed.
"""

import base64
import binascii
import hashlib
import io
import json
import re
import zipfile
from collections import defaultdict
from datetime import date, datetime
from pathlib import PurePath
from uuid import NAMESPACE_URL, uuid5

from fastapi import HTTPException, Request
from pydantic import Field

from app.institutional.auth import authorize
from app.institutional.models import Strict
from app.institutional.policy import request_authority
from app.institutional.prospect_import import STAGES, Entry, normalize, phone
from app.institutional.store import transaction

MAX_BYTES = 5_000_000
MAX_ROWS = 10_000
MAX_COLUMNS = 64
TARGETS = {
    "name": "Nombre",
    "phone": "Teléfono",
    "email": "Correo",
    "program": "Programa de interés",
    "stage": "Estado de origen",
    "first_date": "Primera preinscripción",
    "last_date": "Última preinscripción",
    "management_date": "Última gestión de origen",
    "advisor": "Asesor de origen",
    "channel": "Canal de origen",
    "notes": "Observaciones",
}


class ExcelFile(Strict):
    filename: str = Field(min_length=1, max_length=200)
    content_base64: str = Field(min_length=1, max_length=6_666_668)


class ExcelMapping(ExcelFile):
    sheet: str = Field(min_length=1, max_length=100)
    first_row: int = Field(ge=1, le=MAX_ROWS)
    last_row: int = Field(ge=1, le=MAX_ROWS)
    columns: dict[str, int] = Field(max_length=len(TARGETS))
    default_program: str = Field(default="", max_length=300)
    default_stage: str = Field(default="Pendiente de calificación", max_length=100)


def text(value):
    if value is None:
        return ""
    if isinstance(value, (date, datetime)):
        return value.isoformat()[:10]
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def workbook(body):
    try:
        raw = base64.b64decode(body.content_base64, validate=True)
    except (ValueError, binascii.Error):
        raise HTTPException(422, "prospect_excel_invalid_file") from None
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, "prospect_excel_too_large")
    suffix = PurePath(body.filename).suffix.lower()
    sheets = []
    try:
        if suffix == ".xlsx":
            import openpyxl

            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                parts = archive.infolist()
                if len(parts) > 1000 or sum(p.file_size for p in parts) > 50_000_000:
                    raise HTTPException(413, "prospect_excel_too_large")
            book = openpyxl.load_workbook(
                io.BytesIO(raw), read_only=True, data_only=True, keep_links=False
            )
            try:
                if len(book.worksheets) > 30:
                    raise HTTPException(413, "prospect_excel_too_large")
                for sheet in book:
                    if (sheet.max_row or 0) > MAX_ROWS or (
                        sheet.max_column or 0
                    ) > MAX_COLUMNS:
                        raise HTTPException(413, "prospect_excel_too_large")
                    rows, red = [], []
                    for number, cells in enumerate(sheet, 1):
                        if number > MAX_ROWS or len(cells) > MAX_COLUMNS:
                            raise HTTPException(413, "prospect_excel_too_large")
                        values = [text(c.value) for c in cells]
                        if any(len(v) > 4000 for v in values):
                            raise HTTPException(413, "prospect_excel_cell_too_long")
                        if not any(values):
                            continue
                        rows.append({"number": number, "values": values})
                        fills = [
                            c.fill.fgColor
                            for c in cells
                            if c.fill and c.fill.patternType == "solid"
                        ]
                        reds = [c for c in fills if c.type == "rgb" and is_red(c.rgb)]
                        if len(reds) >= min(2, len(cells)):
                            red.append(number)
                    sheets.append({"name": sheet.title, "rows": rows, "red_rows": red})
            finally:
                book.close()
        elif suffix == ".xls":
            import xlrd

            book = xlrd.open_workbook(file_contents=raw, formatting_info=True)
            try:
                if book.nsheets > 30:
                    raise HTTPException(413, "prospect_excel_too_large")
                for sheet in book.sheets():
                    if sheet.nrows > MAX_ROWS or sheet.ncols > MAX_COLUMNS:
                        raise HTTPException(413, "prospect_excel_too_large")
                    rows, red = [], []
                    for i in range(sheet.nrows):
                        values, reds = [], 0
                        for j in range(sheet.ncols):
                            cell = sheet.cell(i, j)
                            value = (
                                xlrd.xldate_as_datetime(cell.value, book.datemode)
                                if cell.ctype == xlrd.XL_CELL_DATE
                                else cell.value
                            )
                            values.append(text(value))
                            colour = book.colour_map.get(
                                book.xf_list[
                                    cell.xf_index
                                ].background.pattern_colour_index
                            )
                            reds += bool(
                                colour and is_red("".join(f"{x:02x}" for x in colour))
                            )
                        if any(len(v) > 4000 for v in values):
                            raise HTTPException(413, "prospect_excel_cell_too_long")
                        if any(values):
                            rows.append({"number": i + 1, "values": values})
                            if reds >= min(2, sheet.ncols):
                                red.append(i + 1)
                    sheets.append({"name": sheet.name, "rows": rows, "red_rows": red})
            finally:
                book.release_resources()
        else:
            raise HTTPException(422, "prospect_excel_format_required")
    except HTTPException:
        raise
    except Exception:
        # Do not reflect workbook contents, filenames or parser exceptions.
        raise HTTPException(422, "prospect_excel_invalid_file") from None
    if sum(len(s["rows"]) for s in sheets) > MAX_ROWS:
        raise HTTPException(413, "prospect_excel_too_large")
    return hashlib.sha256(raw).hexdigest(), sheets


def is_red(rgb):
    value = str(rgb)[-6:]
    if not re.fullmatch("[a-fA-F0-9]{6}", value):
        return False
    r, g, b = (int(value[i : i + 2], 16) for i in (0, 2, 4))
    return r >= 180 and r > g + 35 and r > b + 35


def inspect(body):
    digest, sheets = workbook(body)
    return {
        "sha256": digest,
        "targets": TARGETS,
        "stages": list(STAGES),
        "sheets": [
            {
                "name": s["name"],
                "nonempty_rows": len(s["rows"]),
                "last_row": max((r["number"] for r in s["rows"]), default=0),
                "red_rows": s["red_rows"],
                "preview_rows": s["rows"][:20],
                "red_row_previews": [
                    r for r in s["rows"] if r["number"] in s["red_rows"]
                ],
            }
            for s in sheets
        ],
    }


def mapped(body):
    if (
        body.last_row < body.first_row
        or set(body.columns) - set(TARGETS)
        or any(v < 0 or v >= MAX_COLUMNS for v in body.columns.values())
        or len(set(body.columns.values())) != len(body.columns)
        or not {"name", "phone"} <= set(body.columns)
        or ("program" not in body.columns and not body.default_program.strip())
        or body.default_stage not in STAGES
    ):
        raise HTTPException(422, "prospect_excel_mapping_required")
    digest, sheets = workbook(body)
    sheet = next((s for s in sheets if s["name"] == body.sheet), None)
    if not sheet:
        raise HTTPException(422, "prospect_excel_sheet_required")
    groups = defaultdict(list)
    for row in sheet["rows"]:
        if not body.first_row <= row["number"] <= body.last_row:
            continue

        def get(k):
            return (
                row["values"][body.columns[k]]
                if k in body.columns and body.columns[k] < len(row["values"])
                else ""
            )

        values = {k: get(k) for k in body.columns}
        # Repeated header rows never become people.
        if normalize(values.get("name", "")) in {
            "nombre",
            "nombres",
            "nombre completo",
        } and normalize(values.get("phone", "")) in {
            "telefono",
            "celular",
            "movil",
            "whatsapp",
        }:
            continue
        if not any(values.values()):
            continue
        key = phone(values.get("phone", "")) or f"row:{row['number']}"
        groups[key].append((row["number"], values))
    if not groups or len(groups) > 5000:
        raise HTTPException(422, "prospect_excel_empty_selection")
    entries = []
    for rows in groups.values():
        review = []
        names = list(dict.fromkeys(v.get("name", "").strip() for _, v in rows))
        names = [
            n
            for n in names
            if normalize(n) not in {"", "no tiene nombre", "sin nombre", "no registra"}
        ]
        mobile = phone(rows[0][1].get("phone", ""))
        if not mobile:
            review.append(
                "Número ausente o inválido; un @usuario no permite envío "
                "sin una ruta auténtica"
            )
        name = (
            max(names, key=len)
            if names
            else ("WhatsApp " + mobile if mobile else "Contacto pendiente de revisión")
        )
        if len(name) > 100:
            review.append("Nombre extenso: revisar sin truncar la identidad")
        if len({normalize(n) for n in names}) > 1:
            review.append("Nombres distintos comparten teléfono: revisar sin fusionar")
        emails = {v.get("email", "").casefold() for _, v in rows} - {""}
        if len(emails) > 1:
            review.append("Correos distintos para el mismo teléfono")
        email = next(iter(emails)) if len(emails) == 1 else ""
        if email and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            review.append("Correo inválido, conservado en observaciones")
            email = ""
        programs = list(
            dict.fromkeys(
                v.get("program", "").strip() or body.default_program.strip()
                for _, v in rows
            )
        )
        if "" in programs:
            review.append("Programa de interés ausente")
        stages = list(
            dict.fromkeys(
                v.get("stage", "").strip() or body.default_stage for _, v in rows
            )
        )
        if len(stages) > 1 or any(s not in STAGES for s in stages):
            review.append("Estado de origen sin equivalencia segura")
        dates = {}
        for k in ["first_date", "last_date", "management_date"]:
            raw = [v.get(k, "") for _, v in rows if v.get(k)]
            valid = []
            for value in raw:
                try:
                    valid.append(date.fromisoformat(value[:10]).isoformat())
                except ValueError:
                    review.append("Fecha de origen inválida: " + TARGETS[k])
            dates[k] = (
                (min(valid) if k == "first_date" else max(valid)) if valid else ""
            )
        ref = (
            "PRE-"
            + hashlib.sha256(
                (
                    digest
                    + ":"
                    + body.sheet
                    + ":"
                    + ",".join(str(n) for n, _ in rows)
                    + ":"
                    + json.dumps(body.columns, sort_keys=True)
                ).encode()
            ).hexdigest()[:16]
        )
        evidence = {
            "archivo": PurePath(body.filename).name,
            "sha256": digest,
            "hoja": body.sheet,
            "filas": [n for n, _ in rows],
            "campos_mapeados": [v for _, v in rows],
        }
        note = (
            "Origen Excel revisado; fechas de registro no acreditan conversación "
            "ni matrícula. Importar no habilita campañas. "
        )
        if not names:
            note += (
                "Sin nombre humano en origen: etiqueta interna "
                "y saludo general obligatorio. "
            )
        source_notes = [
            json.dumps(
                {**evidence, "campos_mapeados": [v], "filas": [n]}, ensure_ascii=False
            )
            for n, v in rows
        ]
        if len(source_notes) > 39 or any(
            len(n.encode("utf-16-le")) > 4000 for n in source_notes
        ):
            review.append(
                "Observaciones o agrupación extensas: revisar el archivo de origen"
            )
            source_notes = [
                json.dumps(
                    {
                        "archivo": evidence["archivo"],
                        "sha256": digest,
                        "hoja": body.sheet,
                        "primera_fila": rows[0][0],
                        "ultima_fila": rows[-1][0],
                    },
                    ensure_ascii=False,
                )
            ]
        notes = [note] + source_notes
        entry = Entry(
            ref=ref,
            name=name[:100],
            phone=mobile or rows[0][1].get("phone", "")[:40],
            email=email,
            programs=[p or "Programa por confirmar" for p in programs],
            stages=stages,
            **dates,
            advisor=" | ".join(dict.fromkeys(v.get("advisor", "") for _, v in rows))[
                :200
            ],
            channels=" | ".join(
                dict.fromkeys(v.get("channel", "") or "Excel" for _, v in rows)
            )[:500],
            source_files=PurePath(body.filename).name,
            review=list(dict.fromkeys(review)),
            notes=notes,
        )
        entries.append(entry.model_dump())
    return {
        "version": "rinovaplus-prospects-v1",
        "batch_id": str(uuid5(NAMESPACE_URL, "excel:" + digest)),
        "entries": entries,
        "selection": {
            "sheet": body.sheet,
            "first_row": body.first_row,
            "last_row": body.last_row,
            "source_rows": sum(len(g) for g in groups.values()),
        },
    }


def install(app, profile):
    prefix = "/api/institution/workspace/prospect-import/excel"

    def allowed():
        with transaction(profile, anonymous=True) as c:
            authorize(c, profile, request_authority.get(), "crm.write")

    @app.post(prefix + "/inspect")
    def inspect_excel(request: Request, body: ExcelFile):
        allowed()
        return inspect(body)

    @app.post(prefix + "/map")
    def map_excel(request: Request, body: ExcelMapping):
        allowed()
        return mapped(body)
