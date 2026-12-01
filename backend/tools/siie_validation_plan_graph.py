"""Offline provenance for P25 test records and P26 plans; no API calls."""

import argparse
import json

import conversation_continuity_graph as graph

DOCUMENTS = (
    "docs/adaptation/P25_SIIE_API_VALIDATION.md",
    "docs/adaptation/P25_SIIE_TEAM_HANDOFF.md",
    "docs/adaptation/P26_PREICFES_PRODUCTION.md",
    "artifacts/live/siie-api-validation-plan-20261201.json",
)


def query():
    current = graph.load(graph.OUT / "graph.json")
    nodes = sorted(node["id"] for node in current["nodes"] if node.get("source_file") in DOCUMENTS)
    graph.write(graph.OUT / "query-followup.json", {
        "graph_sha256": graph.sha(graph.OUT / "graph.json"),
        "scope_sources": list(DOCUMENTS),
        "nodes": nodes,
        "complete": len(nodes) == len(DOCUMENTS),
        "note": "Document anchors for recorded observations; not an independent test run or live acceptance.",
    })
    (graph.OUT / "query-followup.txt").write_text(
        "P25: pruebas Test y handoff SIIE. P26: automatización institucional y Producción.\n",
        encoding="utf-8",
    )
    return {"ok": len(nodes) == len(DOCUMENTS), "nodes_found": len(nodes)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "check"))
    args = parser.parse_args()
    graph.OUT = graph.ROOT / "graphify-out/siie-validation-plan-20261201"
    graph.FRAGMENT_GLOBS = ("continuity-20261201-03.json",)
    graph.CODE_SOURCES = ()
    graph.SNAPSHOT_NOTE = "Test-report and plan provenance; not an independent execution, CRM memory or production activation."
    graph.discover_document_scope = lambda: list(DOCUMENTS)
    graph.save_followup_query = query
    graph.spanish_report = lambda _manifest, _analysis: (
        "# Grafo P25 / P26\n\n"
        "Cuatro fuentes completas con SHA-256. P25 conserva observaciones nativas, pruebas aisladas "
        "y bloqueos; P26 conserva el plan de Producción separado. "
        "Este grafo no ejecuta pruebas ni acredita por sí solo aceptación o entrenamiento de la IA del CRM.\n"
    )
    if args.command == "build":
        fragment = {"nodes": [], "edges": [], "hyperedges": [], "coverage": {}, "source_sha256": {}}
        for index, source in enumerate(DOCUMENTS):
            path = graph.ROOT / source
            body = path.read_text(encoding="utf-8-sig")
            fragment["nodes"].append({
                "id": f"siie_validation_plan_{index}",
                "label": path.name,
                "source_file": source,
                "source_location": "Documento completo",
                "file_type": "document",
                "rationale": body,
                "_origin": "semantic",
            })
            fragment["coverage"][source] = len(body.splitlines())
            fragment["source_sha256"][source] = graph.sha(path)
        for left, right, relation in ((0, 1, "reported_by"), (0, 3, "tracked_by"), (0, 2, "prerequisite_for")):
            fragment["edges"].append({
                "source": f"siie_validation_plan_{left}",
                "target": f"siie_validation_plan_{right}",
                "relation": relation,
                "confidence": "EXTRACTED",
                "confidence_score": 1,
                "source_file": DOCUMENTS[0],
                "source_location": "Dependencias y registro de resultados",
                "weight": 1,
                "rationale": "Dependencia explícita entre fases, informe y matriz; no aceptación funcional.",
            })
        graph.write(graph.FRAGMENTS / "continuity-20261201-03.json", fragment)
    result = graph.build() if args.command == "build" else graph.check()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
