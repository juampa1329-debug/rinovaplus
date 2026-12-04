"""Limit the measured plan change to PostgreSQL cursor pages."""
from datetime import datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pglast import parse_sql

from app.institutional import campaign_inactivity as inactivity
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


@pytest.mark.parametrize("postgres",[False,True])
@pytest.mark.parametrize("cursor",[False,True])
def test_only_cursor_pages_materialize_before_join_without_early_limit(monkeypatch,postgres,cursor):
    captured=[]
    monkeypatch.setattr(inactivity,"institution",lambda _:"inst")
    monkeypatch.setattr(inactivity,"catalog_programs",lambda *_:[dict(ProgramId=13,Name="Turismo")])
    monkeypatch.setattr(inactivity,"rows",lambda c,sql,*args:captured.append((sql,args)) or [])
    after=(datetime(2026,12,4),str(uuid4())) if cursor else None
    doc=dict(integration_id="account",followup_origin="delivered_campaign",entry_conditions=dict(program_ids=[13]))
    inactivity.frontier(None,SimpleNamespace(postgres_profile=postgres),doc,after)
    sql,args=captured[0]
    assert sql.count("?")==len(args)
    parse_sql(postgres_sql(sql,layout()["tables"]).replace("%s","NULL"))
    if postgres and cursor:
        assert sql.startswith("WITH base AS MATERIALIZED")
        base=sql.split(") SELECT ",1)[0]
        assert "q.CreatedAt>?" in base and "TOP" not in base and "FETCH" not in base
        assert "q.*" not in base and "Payload" not in base
        assert args[:5]==("inst","account",after[0],after[0],after[1])
        assert sql.endswith("ORDER BY q.CreatedAt,q.QueueId OFFSET 0 ROWS FETCH NEXT 24 ROWS ONLY")
    else:
        assert sql.startswith("SELECT TOP(24)") and "MATERIALIZED" not in sql
    assert "cg.ExpiresAt>SYSUTCDATETIME()" in sql
    assert "newer_grant.VersionNo>cg.VersionNo" in sql
    assert "cv.ControlMode='ai'" in sql and "cv.State<>'closed'" in sql
    assert "r.IdentityId=q.IdentityId" in sql
