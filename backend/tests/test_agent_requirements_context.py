"""Regression: school-level questions must reach the reviewed requirements."""

import pytest

from app.modules.agents.skill_policy import for_turn, project_facts


@pytest.mark.parametrize("question", [
    "¿Hay que ser bachiller para estudiar Inglés?",
    "Para Repostería, ¿aceptan certificado de noveno?",
    "Quiero Cocina, no tengo diploma de bachiller.",
    "Estoy en noveno y quiero aprender inglés.",
    "¿Cuánto cuesta Inglés y debo ser bachiller?",
    "Me parece caro y no soy bachiller. ¿Puedo estudiar Cocina?",
    "¿Me sirve un certificado de estudios para Repostería?",
    "¿Cuál es la edad mínima para estudiar Inglés?",
])
def test_school_level_question_keeps_reviewed_requirements(question):
    trace = for_turn(question)
    rule = "No es obligatorio ser bachiller; certificado de noveno o superior."
    facts = {"program_id": 5, "commercial": {"requirements": rule,
             "price_cop": 1250000, "syllabus": "Contenido revisado"}}
    result = project_facts(facts, trace)
    assert result["commercial"]["requirements"] == rule
    assert "requirements" in trace["turn_plan"]["requested_academic_details"]


def test_plain_opening_stays_brief_without_changing_other_program_requirements():
    facts = [{"program_id": 5, "commercial": {"requirements": "Certificado de noveno"}},
             {"program_id": 1, "commercial": {"requirements": "Requisito propio sin cambios"}}]
    brief = project_facts(facts, for_turn("Me interesa Inglés"))
    assert all("requirements" not in x["commercial"] for x in brief)
    direct = project_facts(facts, for_turn("¿Qué documentos se requieren?"))
    assert direct == facts


def test_explicit_requirement_survives_an_orientation_projection():
    trace = for_turn("Me interesa Inglés")
    trace["turn_plan"]["requested_academic_details"] = ["requirements"]
    result = project_facts({"requirements": "Fuente revisada", "price_cop": 500}, trace)
    assert result["requirements"] == "Fuente revisada"
    assert "price_cop" not in result
