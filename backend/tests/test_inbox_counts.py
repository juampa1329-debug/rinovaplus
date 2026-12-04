"""Badges keep their global scope and one identity per conversation."""
from pglast import parse_sql
import pytest

from app.institutional.inbox_counts import unread_counts, unread_query
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


@pytest.mark.parametrize("operational", [True, False])
def test_unread_count_is_one_set_query_without_changing_scope(operational):
    sql = unread_query(operational=operational)
    parse_sql(postgres_sql(sql, layout()["tables"]))
    assert "FROM crm.Conversation WHERE Unread=1" in sql
    assert "PARTITION BY i.ConversationId ORDER BY i.IdentityId" in sql
    assert "legacy.position=1" in sql
    assert "TOP(1)" not in sql and "OFFSET" not in sql
    assert "crm.Contact" not in sql and "ControlMode" not in sql
    assert ("ca.InstitutionId=ci.InstitutionId AND ca.IntegrationId=ci.IntegrationId" in sql) is operational
    if operational:
        assert "COALESCE(connected.Channel,legacy.Channel,'local')" in sql
        assert "connected.position=1" in sql


def test_counts_return_same_public_shape_without_caching():
    class Cursor:
        calls = 0
        def execute(self, sql):
            assert sql == unread_query(operational=True)
            self.calls += 1
            return self
        def fetchall(self): return [("whatsapp", self.calls), ("local", 2)]
    c = Cursor()
    assert unread_counts(c, operational=True) == {"whatsapp": 1, "local": 2}
    assert unread_counts(c, operational=True) == {"whatsapp": 2, "local": 2}
