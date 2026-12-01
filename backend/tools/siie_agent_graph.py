"""Scoped offline SIIE-agent graph; preserves all earlier snapshots."""

import argparse
import json

import conversation_continuity_graph as graph

DOCUMENT = "docs/adaptation/SIIE_AGENT_AUTOMATION_20261201.md"
EVIDENCE = "artifacts/live/siie-agent-automation-20261201.json"
SOURCES = (
    "backend/app/institutional/siie_agent.py",
    "backend/app/institutional/siie_preicfes.py",
    "backend/app/institutional/siie_preicfes_client.py",
    "backend/app/institutional/siie_records.py",
    "backend/app/institutional/grounded_replies.py",
    "backend/app/institutional/whatsapp_gemini.py",
    "backend/app/institutional/channel_outbox.py",
    "backend/app/institutional/channel_media.py",
    "backend/tests/test_siie_agent.py",
    "backend/tests/test_siie_environment_finance.py",
    "backend/tests/test_grounded_social_replies.py",
    "frontend/src/institution/SiiePreicfes.tsx",
    "frontend/src/institution/SiiePreicfes.test.tsx",
    "backend/tools/siie_agent_graph.py",
)


def query():
    current = graph.load(graph.OUT / "graph.json")
    ids = sorted(
        n["id"]
        for n in current["nodes"]
        if n.get("source_file") in {DOCUMENT, EVIDENCE}
    )
    graph.write(
        graph.OUT / "query-followup.json",
        {
            "graph_sha256": graph.sha(graph.OUT / "graph.json"),
            "scope_sources": [DOCUMENT, EVIDENCE],
            "nodes": ids,
            "note": "Offline provenance, not live delivery acceptance.",
        },
    )
    (graph.OUT / "query-followup.txt").write_text(
        "PRE-ICFES: herramientas, controles, informe y evidencia agregada.\n",
        encoding="utf-8",
    )
    return {"ok": True, "complete": True, "nodes_found": len(ids)}


def report(manifest, _analysis):
    counts = manifest["counts"]
    return (
        "# Grafo del agente PRE-ICFES\n\n"
        f"{counts['semantic_sources']} fuentes completas con SHA-256; {counts['code_sources']} archivos por AST.\n\n"
        "Snapshot independiente. Conserva grafos históricos y no sustituye memoria CRM ni acredita entrega externa. "
        "Tokens del host no medidos; ceros de intercambio son placeholders.\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "check"))
    args = parser.parse_args()
    graph.OUT = graph.ROOT / "graphify-out/siie-agent-20261201"
    graph.OUT.mkdir(parents=True, exist_ok=True)
    graph.FRAGMENT_GLOBS = ("continuity-20261201-02.json",)
    graph.CODE_SOURCES = SOURCES
    graph.SNAPSHOT_NOTE = (
        "SIIE agent scoped provenance; not CRM memory or live delivery acceptance."
    )
    graph.discover_document_scope = lambda: [DOCUMENT]
    graph.save_followup_query = query
    graph.spanish_report = report
    if args.command == "build":
        # Literal complete documents, not refreshed hashes on an old summary.
        fragment = {
            "nodes": [],
            "edges": [],
            "hyperedges": [],
            "coverage": {},
            "source_sha256": {},
        }
        for index, source in enumerate((DOCUMENT, EVIDENCE)):
            path = graph.ROOT / source
            text = path.read_text(encoding="utf-8-sig")
            fragment["nodes"].append(
                {
                    "id": f"siie_agent_20261201_{index}_document",
                    "label": path.name,
                    "source_file": source,
                    "source_location": "Documento completo",
                    "file_type": "document",
                    "rationale": text,
                    "_origin": "semantic",
                }
            )
            fragment["coverage"][source] = len(text.splitlines())
            fragment["source_sha256"][source] = graph.sha(path)
        graph.write(graph.FRAGMENTS / "continuity-20261201-02.json", fragment)
    result = graph.build() if args.command == "build" else graph.check()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
