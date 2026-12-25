"""Expensive Inbox projections must run after the filtered page boundary."""

from contextlib import nullcontext
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pglast import parse_sql

from app.institutional import inbox_membership, workspace
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


class PageCaptured(Exception):
    pass


def capture(monkeypatch, *, dialect="postgresql", area="inbox", postgres_profile=False, **filters):
    statements = []

    class Cursor:
        jit_disabled = False

        def native(self, sql):
            assert postgres_profile and sql == "SET LOCAL jit=off"
            self.jit_disabled = True

        def execute(self, sql, *args):
            assert self.jit_disabled is postgres_profile
            # Auxiliary membership sets run before count/page. Their real SQL
            # is checked here; positive/negative equivalence has PG fixtures.
            if sql == inbox_membership.BROADCASTS_PENDING or sql.startswith(
                ("SELECT DISTINCT om.ConversationId", "WITH base AS MATERIALIZED (SELECT DISTINCT om.ConversationId")
            ):
                assert sql.count("?") == len(args)
                parse_sql(postgres_sql(sql, layout()["tables"]).replace("%s", "NULL"))
                return self
            statements.append((sql, args))
            if len(statements) == 2:
                raise PageCaptured
            return self

        def fetchval(self):
            return 743

        def fetchall(self):
            return []

    Cursor.dialect = dialect
    cursor = Cursor()
    monkeypatch.setattr(workspace, "authorize", lambda *_: {"UserId": str(uuid4())})
    monkeypatch.setattr(workspace, "revision", lambda *_: "19")
    if filters.get("agent"):
        from app.institutional import inbox_agents
        monkeypatch.setattr(inbox_agents, "filter_membership", lambda *_: (
            "v.ConversationId IN(SELECT CONVERT(uniqueidentifier,value) FROM OPENJSON(?))", "[]"))
    service = workspace.Workspace.__new__(workspace.Workspace)
    service.profile = SimpleNamespace(postgres_profile=postgres_profile, ticket={"context": [[1, str(uuid4())]], "table_map": {
        key: {} for key in ("crm_agents.Profile", "crm_channels2.ProviderOperation", "crm_agents5.Program")
    }})
    service.operational_channels = True
    service.transaction = lambda: nullcontext(cursor)
    with pytest.raises(PageCaptured):
        service.listing(area, **filters)
    for sql, args in statements:
        assert sql.count("?") == len(args)
        parse_sql(postgres_sql(sql, layout()["tables"]).replace("%s", "NULL"))
    return statements


@pytest.mark.parametrize("area", ["inbox", "clients"])
def test_postgres_list_disables_jit_only_in_its_read_transaction_before_count_and_page(monkeypatch, area):
    statements = capture(monkeypatch, area=area, postgres_profile=True)
    assert len(statements) == 2


@pytest.mark.parametrize("filters", [
    {},
    {"q": "pricing", "stage": "Seguimiento", "channel": "instagram", "state": "open"},
    {"queue": "mine", "temperature": "hot"},
    {"queue": "comment_origin"},
    {"queue": "remarketing_pending"},
    {"queue": "remarketing_origin"},
    {"queue": "remarketing_origin", "agent": str(uuid4()), "control": "human"},
    {"queue": "comment_origin", "agent": str(uuid4()), "control": "ai"},
    {"queue": "sla"},
    {"riskLevel": "medium"},
    {"offset": 25, "anchor": "18", "live_pages": True},
])
def test_postgres_page_retains_all_membership_filters_before_enrichment(monkeypatch, filters):
    (count, count_args), (page, args) = capture(monkeypatch, **filters)
    prefix, projections = page.split(
        ") SELECT v.ConversationId AS conversationId", 1,
    )
    assert prefix.startswith("WITH base AS MATERIALIZED (SELECT v.ConversationId")
    # The same membership SQL as the total, with exactly its bound values;
    # even SLA and risk criteria apply to every candidate before pagination.
    membership = count.removeprefix("SELECT COUNT(*)")
    assert prefix == (
        "WITH base AS MATERIALIZED (SELECT v.ConversationId" + membership
        + " ORDER BY v.UpdatedAt DESC,v.ConversationId OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
    )
    assert args == (*count_args, filters.get("offset", 0), workspace.PAGE)
    assert "JOIN base selectedPage ON selectedPage.ConversationId=v.ConversationId" in projections
    if filters.get("queue") in {"remarketing_pending", "remarketing_origin"}:
        assert "bm.MessageId IN (" in membership
        assert "1 AS remarketingOrigin" in projections
        assert "crm_broadcast7.Attempt" not in projections
    assert "previewDuration" in projections and "accountPhone" in projections
    assert "previewDuration" not in prefix and "accountPhone" not in prefix
    assert "FETCH NEXT" not in projections
    assert projections.endswith(" ORDER BY v.UpdatedAt DESC,v.ConversationId")
    parsed = parse_sql(postgres_sql(page, layout()["tables"]).replace("%s", "NULL"))[0].stmt
    assert parsed.limitCount is None
    assert len(parsed.withClause.ctes) == 1
    cte = parsed.withClause.ctes[0]
    assert cte.ctematerialized.name == "CTEMaterializeAlways"
    assert cte.ctequery.limitCount is not None


@pytest.mark.parametrize("dialect,area", [(None, "inbox"), ("postgresql", "clients")])
def test_other_database_and_crm_reader_keep_their_existing_pagination(monkeypatch, dialect, area):
    _, (sql, args) = capture(monkeypatch, dialect=dialect, area=area)
    assert sql.startswith("SELECT v.ConversationId")
    assert "WITH base AS MATERIALIZED" not in sql
    assert sql.endswith(" OFFSET ? ROWS FETCH NEXT ? ROWS ONLY")
    assert args[-2:] == (0, workspace.PAGE)


def test_permission_rejection_occurs_before_reading_any_candidates(monkeypatch):
    class Cursor:
        dialect = "postgresql"

        def execute(self, *_):
            pytest.fail("Unauthorized list touched CRM data")

    def denied(*_):
        raise HTTPException(403, "permission_denied")

    monkeypatch.setattr(workspace, "authorize", denied)
    service = workspace.Workspace.__new__(workspace.Workspace)
    service.profile = object()
    service.transaction = lambda: nullcontext(Cursor())
    with pytest.raises(HTTPException, match="permission_denied"):
        service.listing("inbox")
