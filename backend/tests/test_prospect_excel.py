import base64
import io
import zipfile

import openpyxl
import pytest
from fastapi import HTTPException
from openpyxl.styles import PatternFill

from app.institutional import prospect_excel as excel
from app.institutional.prospect_import import Entry, decision


def source(rows=None):
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "Seguimiento"
    for row in rows or [
        ["Nombre", "Teléfono", "Programa", "Observaciones"],
        ["Anterior", "3001112233", "Cocina", "No seleccionar"],
        ["Nombre", "Teléfono", "Programa", "Observaciones"],
        ["Ana Prueba", "3001112244", "Cocina", "Solicitó información"],
        ["Ana Prueba", "+573001112244", "Repostería", "Otro interés"],
        [None, "3001112255", "Cocina", None],
        ["Usuario Prueba", "@ejemplo", "Cocina", None],
    ]:
        sheet.append(row)
    for cell in sheet[3]:
        cell.fill = PatternFill("solid", fgColor="FFEA9999")
    buf = io.BytesIO()
    book.save(buf)
    return {
        "filename": "sintetico.xlsx",
        "content_base64": base64.b64encode(buf.getvalue()).decode(),
    }


def mapping(**changes):
    return excel.ExcelMapping(
        **{
            **source(),
            "sheet": "Seguimiento",
            "first_row": 3,
            "last_row": 7,
            "columns": {"name": 0, "phone": 1, "program": 2, "notes": 3},
            **changes,
        }
    )


def test_red_header_range_and_repeated_header_never_import_as_people():
    inspected = excel.inspect(excel.ExcelFile(**source()))
    assert inspected["sheets"][0]["red_rows"] == [3]
    bundle = excel.mapped(mapping())
    assert bundle["selection"]["source_rows"] == 4
    assert len(bundle["entries"]) == 3
    assert all(e["name"] not in {"Anterior", "Nombre"} for e in bundle["entries"])
    ana, unnamed, handle = [Entry.model_validate(e) for e in bundle["entries"]]
    assert ana.programs == ["Cocina", "Repostería"]
    assert decision(ana, [])[0] == "ready"
    assert unnamed.name == "WhatsApp +573001112255"
    assert "saludo general obligatorio" in unnamed.notes[0]
    assert decision(handle, [])[0] == "review"
    assert not any(k in bundle for k in ["consent", "send", "campaign"])


def test_missing_dimensions_and_empty_first_cell_are_supported():
    raw = base64.b64decode(source()["content_base64"])
    before = zipfile.ZipFile(io.BytesIO(raw))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as after:
        for info in before.infolist():
            data = before.read(info.filename)
            if info.filename == "xl/worksheets/sheet1.xml":
                import re

                data = re.sub(rb"<dimension[^>]*/>", b"", data)
            after.writestr(info.filename, data)
    data = {**source(), "content_base64": base64.b64encode(buf.getvalue()).decode()}
    assert len(excel.mapped(mapping(**data))["entries"]) == 3


def test_shared_phone_conflicting_identity_is_held_and_no_name_merge():
    data = source(
        [["Ana Uno", "3001112244", "Cocina"], ["Pedro Otro", "3001112244", "Cocina"]]
    )
    entry = excel.mapped(mapping(**data, first_row=1, last_row=2))["entries"][0]
    assert "Nombres distintos" in " ".join(entry["review"])
    assert decision(Entry.model_validate(entry), [])[0] == "review"


@pytest.mark.parametrize(
    "changes",
    [
        {"first_row": 7, "last_row": 3},
        {"columns": {"name": 0, "phone": 0, "program": 2}},
        {"columns": {"name": 0, "phone": -1, "program": 2}},
        {"columns": {"name": 0, "phone": 1, "identification": 2}},
        {"columns": {"name": 0, "phone": 1}},
    ],
)
def test_invalid_mapping_rejected_before_any_crm_work(changes):
    with pytest.raises(HTTPException) as e:
        excel.mapped(mapping(**changes))
    assert e.value.status_code == 422


def test_mapping_is_deterministic_and_existing_crm_guard_is_reused():
    a, b = excel.mapped(mapping()), excel.mapped(mapping())
    assert a == b
    entry = Entry.model_validate(a["entries"][0])
    existing = [{"Name": "Otra identidad", "Phone": entry.phone, "custom": {}}]
    assert decision(entry, existing)[0] == "review"
    assert entry.first_date == entry.last_date == entry.management_date == ""


def test_formula_is_not_evaluated_and_long_notes_do_not_cause_server_error():
    data = source(
        [["Prueba", '=HYPERLINK("https://example.org")', "Cocina", "a" * 3000]]
    )
    entry = excel.mapped(mapping(**data, first_row=1, last_row=1))["entries"][0]
    assert entry["review"]
    assert len(entry["notes"]) <= 40


def test_oversized_uncompressed_zip_and_wrong_format_are_rejected():
    with pytest.raises(HTTPException):
        excel.inspect(excel.ExcelFile(filename="ejecutable.exe", content_base64="YQ=="))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("huge.xml", b"0" * 50_000_001)
    with pytest.raises(HTTPException) as e:
        excel.inspect(
            excel.ExcelFile(
                filename="huge.xlsx",
                content_base64=base64.b64encode(buf.getvalue()).decode(),
            )
        )
    assert e.value.status_code == 413
