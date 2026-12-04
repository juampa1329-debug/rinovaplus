"""Offline provenance of contact lifecycle and Inbox agents; no CRM memory writes."""
import argparse
import json

import conversation_continuity_graph as graph

DOCUMENTS = (
    "docs/adaptation/P24_TRANSACTION_COLD_WARM_20261204.md",
    "artifacts/live/p24-transaction-cold-warm-20261204.json",
    "docs/adaptation/P24_REMAINING_SOAK_20261204.md",
    "artifacts/live/p24-remaining-soak-20261204.json",
    "docs/adaptation/P24_COUNTS_LOAD_20261204.md",
    "artifacts/live/p24-counts-load-20261204.json",
    "docs/adaptation/P24_INBOX_PERFORMANCE_20261204.md",
    "artifacts/live/p24-inbox-performance-20261204.json",
    "docs/adaptation/P24_PERFORMANCE_STATUS_20261204.md",
    "docs/adaptation/PRICES_AGENT_ATTENTION_20261204.md",
    "artifacts/live/prices-agent-attention-20261204.json",
    "docs/adaptation/INBOX_AD_NOTICES_PHONE_HANDOFF_20261203.md",
    "artifacts/live/inbox-ad-notices-phone-handoff-20261203.json",
    "docs/adaptation/PROGRAM_DAYS_PRICE_VERIFICATION_20261202.md",
    "artifacts/live/program-days-price-verification-20261202.json",
    "docs/adaptation/SERVICE_REENTRY_PRICES_20261202.md",
    "artifacts/live/service-reentry-prices-20261202.json",
    "docs/adaptation/CONTACT_LIFECYCLE_20261202.md",
    "artifacts/live/contact-lifecycle-20261202.json",
)
CODE = (
    "backend/app/institutional/inbox_membership.py",
    "backend/tests/test_p24_membership_postgres.py",
    "backend/app/institutional/performance.py",
    "backend/app/institutional/postgres_dialect.py",
    "backend/app/institutional/api.py",
    "backend/app/institutional/selection_reads.py",
    "backend/tests/test_performance_measurement.py",
    "backend/tests/test_selection_reads.py",
    "backend/tests/test_p24_edits_postgres.py",
    "backend/tests/test_p24_contacts_risk_postgres.py",
    "frontend/src/institution/p24Measurement.ts",
    "frontend/src/institution/p24Measurement.test.ts",
    "frontend/src/institution/api.tsx",
    "frontend/src/institution/workspace-main.tsx",
    "backend/app/institutional/channel_edits.py",
    "backend/tests/test_context_edit_reads.py",
    "backend/tests/test_p24_crm_empty_search_postgres.py",
    "backend/app/institutional/broadcast_conversation.py",
    "backend/tests/test_p24_remaining_postgres.py",
    "backend/tests/test_p24_frontier_query.py",
    "backend/tools/p24_soak_rehearsal.py",
    "backend/app/institutional/inbox_counts.py",
    "backend/app/institutional/campaign_inactivity.py",
    "backend/tests/test_inbox_counts.py",
    "backend/tests/test_p24_query_equivalence_postgres.py",
    "backend/tools/p24_load_rehearsal.py",
    "backend/app/institutional/inbox_risk.py",
    "backend/app/institutional/api_rate.py",
    "backend/app/institutional/auth.py",
    "backend/app/institutional/postgres_rehearsal.py",
    "backend/tests/test_p24_risk_postgres.py",
    "backend/tests/test_p24_api_authentication.py",
    "frontend/src/institution/DeferredPage.tsx",
    "frontend/src/institution/InstitutionApp.tsx",
    "frontend/src/test/deferredPage.test.tsx",
    "backend/app/institutional/inbox_agents.py",
    "backend/app/modules/agents/service.py",
    "backend/tests/test_agent_assignment_postgres.py",
    "backend/app/institutional/price_audit.py",
    "backend/tests/test_inbox_agents.py",
    "backend/tests/test_inbox_page_boundary.py",
    "backend/tests/test_price_audit.py",
    "frontend/src/institution/InboxAgent.tsx",
    "frontend/src/institution/InboxAgent.test.tsx",
    "frontend/src/institution/InboxPresentation.tsx",
    "frontend/src/institution/PriceAudit.tsx",
    "frontend/src/modules/agents/AgentConversationPanel.tsx",
    "backend/app/institutional/agents.py",
    "backend/app/institutional/phone_handoff.py",
    "backend/app/institutional/whatsapp_notices.py",
    "backend/app/institutional/advisor_recovery.py",
    "backend/app/institutional/sales_referrals.py",
    "backend/app/institutional/channel_workspace.py",
    "backend/tests/test_phone_handoff.py",
    "backend/tests/test_transport_service_continuity.py",
    "frontend/src/institution/ChatAdReferral.tsx",
    "frontend/src/institution/ChatAdReferral.test.tsx",
    "frontend/src/institution/MissingReplies.tsx",
    "backend/app/institutional/agent_catalog.py",
    "backend/app/institutional/cbn_profile.py",
    "backend/tests/test_ad_program_continuity.py",
    "backend/app/institutional/service_resumption.py",
    "backend/app/institutional/sales_context.py",
    "backend/app/institutional/grounded_replies.py",
    "backend/app/institutional/automatic_optout.py",
    "backend/app/institutional/contact_preference.py",
    "backend/app/institutional/whatsapp_gemini.py",
    "backend/tests/test_service_resumption.py",
    "backend/tests/test_current_interest_prices.py",
    "frontend/src/institution/ContactPreference.tsx",
    "frontend/src/institution/ContactPreference.test.tsx",
    "backend/app/institutional/contact_lifecycle.py",
    "backend/app/institutional/channel_events.py",
    "backend/app/institutional/channel_outbox.py",
    "backend/app/institutional/meta_history.py",
    "backend/app/institutional/whatsapp_aliases.py",
    "backend/app/institutional/workspace.py",
    "backend/app/institutional/siie_records.py",
    "backend/tests/test_contact_lifecycle.py",
    "frontend/src/institution/ContactDeletion.tsx",
    "frontend/src/institution/ContactDeletion.test.tsx",
)


def query():
    value = graph.load(graph.OUT / "graph.json")
    nodes = sorted(v["id"] for v in value["nodes"] if v.get("source_file") in DOCUMENTS)
    graph.write(graph.OUT / "query-followup.json", {
        "graph_sha256": graph.sha(graph.OUT / "graph.json"), "scope_sources": list(DOCUMENTS),
        "nodes": nodes, "complete": len(nodes) == len(DOCUMENTS),
        "note": "Provenance only; not CRM memory or proof of live deletion.",
    })
    return {"ok": len(nodes) == len(DOCUMENTS), "nodes_found": len(nodes)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "check"))
    args = parser.parse_args()
    graph.OUT = graph.ROOT / "graphify-out/contact-lifecycle-20261202"
    graph.FRAGMENT_GLOBS = ("continuity-20261202-contact-lifecycle.json",)
    graph.CODE_SOURCES = CODE
    graph.SNAPSHOT_NOTE = "CRM lifecycle, price recovery and Inbox agent attribution; evidence is separate from acceptance."
    graph.discover_document_scope = lambda: list(DOCUMENTS)
    graph.save_followup_query = query
    graph.spanish_report = lambda *_: (
        "# Continuidad del Inbox, contactos y agentes\n\nProveniencia completa de documentación y código. "
        "Separa pruebas aisladas, publicación y ensayo nativo. No modifica memoria CRM.\n"
    )
    if args.command == "build":
        fragment = {"nodes": [], "edges": [], "hyperedges": [], "coverage": {}, "source_sha256": {}}
        for index, source in enumerate(DOCUMENTS):
            path = graph.ROOT / source
            body = path.read_text(encoding="utf-8-sig")
            fragment["nodes"].append({
                "id": f"contact_lifecycle_{index}", "label": path.name, "source_file": source,
                "source_location": "Documento completo", "file_type": "document",
                "rationale": body, "_origin": "semantic",
            })
            fragment["coverage"][source] = len(body.splitlines())
            fragment["source_sha256"][source] = graph.sha(path)
        graph.write(graph.FRAGMENTS / "continuity-20261202-contact-lifecycle.json", fragment)
    result = graph.build() if args.command == "build" else graph.check()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
