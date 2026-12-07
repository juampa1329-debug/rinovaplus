import pytest

from app.institutional import conversation_followup as f
from app.institutional import commercial_followup as commercial


@pytest.mark.parametrize("text", ["Quiero información del curso", "¿Cuánto cuesta la carrera?", "¿Qué horario tiene?"])
def test_unanswered_inquiry_requires_service_not_a_marketing_reminder(text):
    assert f.classify(text, None, False) == "information_requested"
    assert commercial.exclusion({"state": "information_requested"}, "Nuevo", {})


def test_greetings_and_unsent_information_do_not_become_followup_proof():
    assert f.classify("Hola", "Hola, ¿cómo estás?", True) is None
    assert f.classify("Hola", "El programa tiene tres semestres y financiación. " * 4, False) is None
    assert f.classify("Por favor, cuéntame brevemente qué consulta tienes o qué programa te gustaría estudiar, y con gusto te oriento.", None, False) is None


def test_actual_program_information_can_enter_general_followup_without_excel_origin():
    assert f.classify("Quiero información", "El programa tiene tres semestres y financiación con abono inicial. " * 3, True) == "information_sent"
    assert commercial.exclusion({"state": "information_sent"}, "Seguimiento", {}) is None


@pytest.mark.parametrize("text", [
    "Retomando lo que conversamos. Elegir una formación merece información clara. ¿Qué te ayudaría más: conocer lo que aprenderías, revisar los horarios o mirar cómo empezar con el abono inicial?",
    "Hola, antes de cerrar tu seguimiento quería recordarte la opción de estudiar cocina. El plazo termina el 17 de diciembre de 2026. Podemos revisar la financiación directa y el abono inicial vigente.",
])
def test_generic_reminders_are_not_evidence_of_program_information(text):
    assert f.classify("Quiero información", text, True) is None


@pytest.mark.parametrize("text,expected", [
    ("Para avisarles de que ya pagué la primera cuota", "payment_reported"),
    ("He pagado el abono", "payment_reported"), ("No he pagado", None),
    ("¿Ya pagué?", None), ("¿Cómo pagar?", "payment_requested"),
])
def test_payment_statement_is_verification_work_never_an_academic_payment(text, expected):
    assert commercial.classification(text, "incoming") == expected
    assert commercial.exclusion({"state": "payment_reported"}, "Seguimiento", {})


def test_conversation_query_is_bounded_native_and_requires_acknowledged_outgoing(monkeypatch):
    from app.institutional.postgres_dialect import postgres_sql
    from app.institutional.campaign_policy import layout
    seen = []
    monkeypatch.setattr(f.db, "institution", lambda s: "institution")
    monkeypatch.setattr(f.db, "rows", lambda c, sql, *args: seen.append((sql, args)) or [])
    assert f.signals(None, None, "contact") == []
    sql, args = seen[0]
    assert args == ("institution", "contact")
    assert "TOP(24)" in sql and "ActorKind='external'" in sql
    assert "account.Channel='whatsapp'" in sql and "i.Channel" not in sql
    assert "q.ExternalId IS NOT NULL" in sql and "'accepted','sent','delivered','read'" in sql
    converted = postgres_sql(sql, layout()["tables"])
    assert "LATERAL" in converted.upper() and "LIMIT 24" in converted.upper()
    from pglast import parse_sql
    parse_sql(converted.replace("%s", "NULL"))


def test_inbound_followup_resolves_only_unique_declared_program_without_academic_write(monkeypatch):
    from app.institutional import campaign_inactivity as inactivity
    monkeypatch.setattr(inactivity, "catalog_programs", lambda *a: [
        {"ProgramId": 8, "Name": "Cocina", "Profile": '{}'},
        {"ProgramId": 9, "Name": "Cocina", "Profile": '{}'},
    ])
    person = {"ProgramId": None, "Interests": "Cocina"}
    inactivity.project_program(None, None, {"followup_only": True, "followup_origin": "conversation"}, person)
    assert person["ProgramId"] == 8 and person["DeclaredFollowupProgram"]
    ambiguous = {"ProgramId": None, "Interests": "Cocina | Logística"}
    inactivity.project_program(None, None, {"followup_only": True}, ambiguous)
    assert ambiguous["ProgramId"] is None


def test_history_review_pages_identities_before_opening_any_message_history(monkeypatch):
    from uuid import uuid4
    from pglast import parse_sql
    from app.institutional.campaign_policy import layout
    from app.institutional.postgres_dialect import postgres_sql
    seen = []
    monkeypatch.setattr(f.db, "institution", lambda s: "institution")
    monkeypatch.setattr(f.db, "rows", lambda c, sql, *a: seen.append((sql, a)) or [])
    cursor = str(uuid4())
    f.candidates(None, None, cursor)
    sql, args = seen[0]
    assert args == ("institution", cursor)
    assert "TOP(48)" in sql and "i.IdentityId>?" in sql and "crm.Message" not in sql
    parse_sql(postgres_sql(sql, layout()["tables"]).replace("%s", "NULL"))
    with pytest.raises(ValueError, match="contact_required"):
        f.signals(None, None)
