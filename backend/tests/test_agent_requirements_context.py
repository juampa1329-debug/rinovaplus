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


@pytest.mark.parametrize("program", ["Cocina diurna", "Cocina nocturna"])
def test_requirement_only_question_omits_unrequested_long_brochure_and_finance(program):
    rule = "No es obligatorio ser bachiller. Certificado de noveno o superior."
    facts = {"commercial": {"requirements": rule, "presentation": "Beca adicional opcional. " * 400,
             "syllabus": "Materia. " * 600, "career_outcomes": "Salida. " * 400,
             "financial_plans": [{"conditions": "Condición. " * 400}],
             "price_cop": 1250000, "duration": "Tres semestres"}}
    result = project_facts(facts, for_turn(f"¿Hay que ser bachiller para estudiar {program}?"))
    assert result["commercial"]["requirements"] == rule
    assert result["commercial"]["duration"] == "Tres semestres"
    assert not {"presentation", "syllabus", "career_outcomes", "financial_plans", "price_cop"}.intersection(result["commercial"])


def test_explicit_requirement_and_syllabus_request_retains_both_reviewed_fields():
    facts = {"commercial": {"requirements": "Fuente completa", "syllabus": "Temario completo",
             "financial_plans": [{"conditions": "No solicitado"}]}}
    result = project_facts(facts, for_turn("¿Debo ser bachiller y qué materias estudiaré en Cocina?"))
    assert result["commercial"]["requirements"] == "Fuente completa"
    assert result["commercial"]["syllabus"] == "Temario completo"


@pytest.mark.parametrize("question", ["¿Qué voy a estudiar en Cocina?", "¿Qué se aprende en Cocina?"])
def test_actual_syllabus_questions_still_request_the_syllabus(question):
    trace = for_turn(question)
    assert "syllabus" in trace["turn_plan"]["requested_academic_details"]
    assert project_facts({"syllabus": "Temario revisado"}, trace)["syllabus"] == "Temario revisado"
