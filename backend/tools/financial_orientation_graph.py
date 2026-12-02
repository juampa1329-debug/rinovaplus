"""Offline provenance for reviewed payment guidance; never accesses CRM or SIIE."""

import argparse
import json

import conversation_continuity_graph as graph

DOCUMENTS = (
    "docs/adaptation/FINANCIAL_ORIENTATION_20261202.md",
    "artifacts/live/financial-orientation-20261202.json",
    "backend/app/modules/agents/skills/pricing/SKILL.md",
)
CODE = (
    "backend/app/institutional/financial_guidance.py",
    "backend/app/institutional/cbn_profile.py",
    "backend/app/institutional/grounded_replies.py",
    "backend/app/institutional/siie_agent.py",
    "backend/app/institutional/whatsapp_gemini.py",
    "backend/app/modules/agents/service.py",
    "backend/app/modules/agents/skill_policy.py",
    "backend/tests/test_financial_guidance.py",
)


def query():
    value = graph.load(graph.OUT / "graph.json")
    nodes = sorted(v["id"] for v in value["nodes"] if v.get("source_file") in DOCUMENTS)
    graph.write(graph.OUT / "query-followup.json", {
        "graph_sha256": graph.sha(graph.OUT / "graph.json"), "scope_sources": list(DOCUMENTS),
        "nodes": nodes, "complete": len(nodes) == len(DOCUMENTS),
        "note": "Provenance only; not an inference, CRM memory or a production acceptance.",
    })
    return {"ok": len(nodes) == len(DOCUMENTS), "nodes_found": len(nodes)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "check"))
    args = parser.parse_args()
    graph.OUT = graph.ROOT / "graphify-out/financial-orientation-20261202"
    graph.FRAGMENT_GLOBS = ("continuity-20261202-financial-orientation.json",)
    graph.CODE_SOURCES = CODE
    graph.SNAPSHOT_NOTE = "Financial orientation source provenance; no live CRM or SIIE operations."
    graph.discover_document_scope = lambda: list(DOCUMENTS)
    graph.save_followup_query = query
    graph.spanish_report = lambda *_: (
        "# Orientación financiera compartida\n\nFuentes completas con SHA-256 y estructura AST. "
        "Mantiene separadas orientación, herramientas financieras y autoridad de pagos. "
        "No ejecuta pruebas, entrena memoria CRM ni activa SIIE Producción.\n"
    )
    if args.command == "build":
        fragment = {"nodes": [], "edges": [], "hyperedges": [], "coverage": {}, "source_sha256": {}}
        for index, source in enumerate(DOCUMENTS):
            path = graph.ROOT / source
            body = path.read_text(encoding="utf-8-sig")
            fragment["nodes"].append({
                "id": f"payment_orientation_{index}", "label": path.name, "source_file": source,
                "source_location": "Documento completo", "file_type": "document",
                "rationale": body, "_origin": "semantic",
            })
            fragment["coverage"][source] = len(body.splitlines())
            fragment["source_sha256"][source] = graph.sha(path)
        graph.write(graph.FRAGMENTS / "continuity-20261202-financial-orientation.json", fragment)
    result = graph.build() if args.command == "build" else graph.check()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
