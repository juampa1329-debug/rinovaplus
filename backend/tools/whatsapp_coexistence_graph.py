"""Build/check an isolated offline coexistence graph without rewriting older snapshots."""

import argparse
import json

import conversation_continuity_graph as graph

DOCUMENT = "docs/adaptation/WHATSAPP_COEXISTENCE_20261201.md"
EVIDENCE = "artifacts/live/whatsapp-coexistence-20261201.json"
SOURCES = (
    "backend/app/institutional/whatsapp_coexistence.py",
    "backend/app/institutional/channel_oauth.py",
    "backend/app/institutional/channel_provider.py",
    "backend/app/institutional/channel_events.py",
    "backend/app/institutional/channel_recovery.py",
    "backend/app/institutional/meta_history.py",
    "backend/app/institutional/workspace.py",
    "backend/app/institutional/postgres_workspace.py",
    "backend/app/institutional/whatsapp_gemini.py",
    "backend/app/institutional/grounded_replies.py",
    "backend/tests/test_whatsapp_coexistence.py",
    "backend/tests/test_p4_channel_operations.py",
    "backend/tests/test_meta_history.py",
    "frontend/src/institution/WhatsAppCoexistence.tsx",
    "frontend/src/institution/whatsappEmbeddedSignup.ts",
    "frontend/src/institution/ChannelOperations.tsx",
    "frontend/src/institution/channelErrors.ts",
    "frontend/src/test/whatsappEmbeddedSignup.test.ts",
    "frontend/src/test/institutionChannelsP4.test.tsx",
    "backend/tools/whatsapp_coexistence_graph.py",
)


def query():
    current = graph.load(graph.OUT / "graph.json")
    sources = {DOCUMENT, EVIDENCE}
    ids = {n["id"] for n in current["nodes"] if n.get("source_file") in sources}
    anchors = set(ids)
    for edge in current.get("edges", current.get("links", [])):
        if edge["source"] in anchors:
            ids.add(edge["target"])
    result = {"graph_sha256": graph.sha(graph.OUT / "graph.json"),
              "scope_sources": sorted(sources), "nodes": sorted(ids),
              "note": "Offline documentary references only; no live Meta/deployment acceptance."}
    graph.write(graph.OUT / "query-followup.json", result)
    (graph.OUT / "query-followup.txt").write_text(
        "Coexistencia de WhatsApp: informe, evidencia agregada y referencias literales a código.\n",
        encoding="utf-8")
    return {"ok": True, "nodes_found": len(ids), "complete": True}


def report(manifest, _analysis):
    counts = manifest["counts"]
    return ("# Grafo de coexistencia de WhatsApp\n\n"
            "Snapshot independiente del 1 de diciembre de 2026. Conserva los grafos anteriores.\n\n"
            f"{counts['semantic_sources']} fuentes completas hasta EOF con SHA-256; "
            f"{counts['code_sources']} archivos de código por AST. "
            f"{counts['nodes']} nodos y {counts['edges']} aristas.\n\n"
            "Acredita procedencia local, no autorización, coexistencia, historial ni despliegue real. "
            "Tokens del host no medidos; los ceros de intercambio son placeholders.\n\n"
            "Reproducir: `python -X utf8 -B backend/tools/whatsapp_coexistence_graph.py build` "
            "y `python -X utf8 -B backend/tools/whatsapp_coexistence_graph.py check`.\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "check"))
    args = parser.parse_args()
    graph.OUT = graph.ROOT / "graphify-out/whatsapp-coexistence-20261201"
    graph.OUT.mkdir(parents=True, exist_ok=True)
    graph.FRAGMENT_GLOBS = ("continuity-20261201-01.json",)
    graph.CODE_SOURCES = SOURCES
    graph.SNAPSHOT_NOTE = "Grafo aislado de coexistencia e historial; no modifica snapshots anteriores."
    graph.discover_document_scope = lambda: [DOCUMENT]
    graph.save_followup_query = query
    graph.spanish_report = report
    result = graph.build() if args.command == "build" else graph.check()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
