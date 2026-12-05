"""Offline provenance of PRE-ICFES preparation, not CRM memory or acceptance."""

import argparse
import json

import conversation_continuity_graph as graph

DOCUMENTS = (
    "docs/adaptation/PREICFES_PAYMENT_MESSAGES_20261204.md",
    "artifacts/live/preicfes-payment-messages-20261204.json",
    "docs/adaptation/PREICFES_WEBHOOK_CHAT_START_20261204.md",
    "artifacts/live/preicfes-webhook-chat-start-20261204.json",
    "docs/adaptation/SIIE_TEMPORAL_POLICY_20261204.md",
    "artifacts/live/siie-temporal-policy-20261204.json",
    "docs/adaptation/SIIE_API_RECHECK_20261204.md",
    "artifacts/live/siie-api-recheck-20261204.json",
    "docs/adaptation/PRICES_AGENT_ATTENTION_20261204.md",
    "artifacts/live/prices-agent-attention-20261204.json",
    "docs/adaptation/INBOX_AD_NOTICES_PHONE_HANDOFF_20261203.md",
    "artifacts/live/inbox-ad-notices-phone-handoff-20261203.json",
    "docs/adaptation/PREICFES_FLEXIBLE_IDENTITY_20261202.md",
    "artifacts/live/preicfes-flexible-identity-20261202.json",
    "docs/adaptation/PREICFES_AUTOMATIC_PREPARATION_20261202.md",
    "docs/adaptation/PREICFES_NEW_SUPPORT_RECOVERY_20261202.md",
    "docs/adaptation/PREICFES_FINANCED_RESTART_20261202.md",
    "artifacts/live/preicfes-financed-restart-20261202.json",
    "docs/adaptation/P26_PREICFES_PRODUCTION.md",
    "artifacts/live/preicfes-automatic-preparation-20261202.json",
    "docs/adaptation/VOICE_LINKS_TEXT_20261202.md",
    "artifacts/live/voice-links-text-20261202.json",
    "docs/adaptation/PREICFES_NEXT_INSTALLMENT_20261202.md",
    "artifacts/live/preicfes-next-installment-20261202.json",
    "docs/adaptation/contracts/siie/20261202/Rinova-P25.md",
    "docs/adaptation/P25_SIIE_TEAM_HANDOFF.md",
    "artifacts/live/siie-api-validation-plan-20261201.json",
)
CODE = (
    "frontend/src/institution/SiieAutomation.test.tsx",
    "backend/app/institutional/siie_api.py",
    "backend/app/institutional/siie_environment.py",
    "backend/tests/test_siie_registration.py",
    "backend/app/institutional/siie_temporal.py",
    "backend/tests/test_siie_temporal.py",
    "backend/tests/test_siie_temporal_postgres.py",
    "backend/tests/test_advisor_recovery.py",
    "frontend/src/institution/MissingReplies.tsx",
    "backend/app/institutional/advisor_recovery.py",
    "backend/tests/test_transport_service_continuity.py",
    "backend/app/institutional/siie_identity.py",
    "backend/app/institutional/financial_guidance.py",
    "frontend/src/institution/Workspace.tsx",
    "frontend/src/institution/api.tsx",
    "frontend/src/test/institutionWorkspace.test.tsx",
    "frontend/src/institution/SiieIdentification.test.tsx",
    "backend/app/institutional/siie_onboarding.py",
    "backend/app/institutional/whatsapp_coexistence.py",
    "backend/app/institutional/siie_agent.py",
    "backend/app/institutional/siie_preicfes.py",
    "backend/app/institutional/siie_webhook.py",
    "backend/app/institutional/siie_classification.py",
    "backend/app/institutional/whatsapp_gemini.py",
    "backend/app/institutional/channel_workers.py",
    "backend/app/institutional/diagnostics.py",
    "backend/tests/test_siie_onboarding.py",
    "backend/tests/test_whatsapp_coexistence.py",
    "backend/tests/test_siie_agent.py",
    "frontend/src/institution/SiieAutomation.tsx",
    "frontend/src/institution/SiieIdentification.tsx",
    "backend/app/institutional/voice_links.py",
    "backend/app/institutional/voice_audio.py",
    "backend/app/institutional/voice_delivery.py",
    "backend/app/institutional/reply_delivery.py",
    "backend/tests/test_voice_links.py",
    "backend/tests/test_grounded_social_replies.py",
    "backend/tests/test_institutional_voice.py",
    "backend/app/institutional/siie_preicfes_client.py",
    "backend/app/institutional/siie_preicfes_log.py",
    "backend/tests/test_siie_next_installment.py",
    "backend/tests/test_siie_environment_finance.py",
    "frontend/src/institution/SiiePreicfes.tsx",
    "frontend/src/institution/SiiePreicfes.test.tsx",
)


def query():
    value = graph.load(graph.OUT / "graph.json")
    nodes = sorted(v["id"] for v in value["nodes"] if v.get("source_file") in DOCUMENTS)
    graph.write(graph.OUT / "query-followup.json", {
        "graph_sha256": graph.sha(graph.OUT / "graph.json"), "scope_sources": list(DOCUMENTS),
        "nodes": nodes, "complete": len(nodes) == len(DOCUMENTS),
        "note": "Provenance only; no production acceptance or training of CRM memory.",
    })
    return {"ok": len(nodes) == len(DOCUMENTS), "nodes_found": len(nodes)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "check"))
    args = parser.parse_args()
    graph.OUT = graph.ROOT / "graphify-out/siie-preparation-20261202"
    graph.FRAGMENT_GLOBS = ("continuity-20261202-siie-preparation.json",)
    graph.CODE_SOURCES = CODE
    graph.SNAPSHOT_NOTE = "PRE-ICFES preparation provenance; production policy remains off."
    graph.discover_document_scope = lambda: list(DOCUMENTS)
    graph.save_followup_query = query
    graph.spanish_report = lambda *_: (
        "# Preparación automática de PRE-ICFES\n\nFuentes completas con SHA-256 y estructura AST. "
        "Separa implementación, piloto nativo, identidad alternativa pendiente y aceptación de Producción. "
        "No entrena memoria CRM ni activa políticas o escrituras.\n"
    )
    if args.command == "build":
        fragment = {"nodes": [], "edges": [], "hyperedges": [], "coverage": {}, "source_sha256": {}}
        for index, source in enumerate(DOCUMENTS):
            path = graph.ROOT / source
            body = path.read_text(encoding="utf-8-sig")
            fragment["nodes"].append({
                "id": f"siie_preparation_{index}", "label": path.name, "source_file": source,
                "source_location": "Documento completo", "file_type": "document",
                "rationale": body, "_origin": "semantic",
            })
            fragment["coverage"][source] = len(body.splitlines())
            fragment["source_sha256"][source] = graph.sha(path)
        graph.write(graph.FRAGMENTS / "continuity-20261202-siie-preparation.json", fragment)
    result = graph.build() if args.command == "build" else graph.check()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
