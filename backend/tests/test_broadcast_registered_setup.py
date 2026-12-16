import json
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.institutional import broadcast_registered_setup as setup
from app.institutional.broadcast_prospects import ProspectSetup


def command(**change):
    return dict(operation_id=uuid4(), reason="Aviso autorizado", program="registered_preicfes_voucher", campaign_id=str(uuid4()), contact_ids=[str(uuid4())], state="granted", confirmed=True, evidence="Orden titular", origin="Inscritos", expires_at=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(), **change)


def test_registered_onboarding_requires_campaign_and_cannot_add_unreviewed_phone():
    assert ProspectSetup(**command()).campaign_id
    for change in [{"campaign_id": None}, {"program": "all"}, {"additional_phones": {str(uuid4()): "+573001234567"}}]:
        with pytest.raises(ValidationError):
            ProspectSetup(**(command() | change))


def test_only_exact_registered_source_is_a_destination_not_a_legal_identity():
    source = {"archivo":"Inscritos Pre icfes.xlsx", "sha256":setup.SOURCE_SHA, "campos_mapeados":{"telefono":"3001234567", "estado_literal":"Inscrito"}}
    assert setup.source_phone([{"Body":json.dumps(source)}, {"Body":"Observación libre"}]) == "573001234567"
    for value in [{**source,"sha256":"other"}, {**source,"campos_mapeados":{"telefono":"3001234567","estado_literal":"Pendiente"}}]:
        with pytest.raises(HTTPException): setup.source_phone([{"Body":json.dumps(value)}])
    with pytest.raises(HTTPException):
        setup.source_phone([{"Body":json.dumps(source)}, {"Body":json.dumps({**source,"campos_mapeados":{"telefono":"3001234568","estado_literal":"Inscrito"}})}])


@pytest.mark.parametrize("guard", ["revoked_other_account", "human", "foreign_route", "no_contact", "prior_effect", "none"])
def test_route_planning_never_writes_and_preserves_restrictions_across_accounts(monkeypatch, guard):
    from app.institutional import broadcasts, broadcast_prospects, workspace
    contact, conversation, identity = str(uuid4()), str(uuid4()), str(uuid4())
    person=dict(ContactId=contact,Name="Camila",Phone="+573001234567",Stage="Inscripción",CustomValues="{}")
    existing=dict(ContactId=str(uuid4()) if guard == "foreign_route" else contact,IdentityId=identity,ConversationId=conversation)
    monkeypatch.setattr(setup.notice,"exclusion",lambda *a:None)
    monkeypatch.setattr(setup,"source_phone",lambda *a:"573001234567")
    monkeypatch.setattr(workspace,"primary",lambda c,v:v)
    monkeypatch.setattr(setup.db,"institution",lambda s:"institution")
    monkeypatch.setattr(setup.db,"one",lambda c,sql,*a: person if "FROM crm.Contact" in sql else existing)
    def rows(c,sql,*args):
        if "crm_workspace.Note" in sql:
            from app.institutional.postgres_dialect import postgres_sql
            from pglast import parse_sql
            translated=postgres_sql(sql,{"crm_workspace.Note":"dbo.note"})
            assert "CHARINDEX" not in translated
            assert args==(contact,"%"+setup.SOURCE_SHA+"%")
            parse_sql(translated.replace("%s","NULL"))
            return []
        if "ExternalIdentity" in sql:return [existing]
        return [dict(ConversationId=conversation,ContactId=contact,State="open",ControlMode="human" if guard=="human" else "ai",ControlEpoch=1,HasHistory=1)]
    monkeypatch.setattr(setup.db,"rows",rows)
    monkeypatch.setattr(broadcast_prospects,"prior_opt_out",lambda *a:False)
    monkeypatch.setattr(broadcasts,"consent",lambda *a:{"State":"revoked" if guard=="revoked_other_account" else "granted"})
    cursor=SimpleNamespace(execute=lambda *a:pytest.fail("plan must not write"))
    if guard == "none":
        result=setup.plan(cursor,None,{"integration_id":"target"},{},contact,{},set(),set())
        assert result["destination"]=="573001234567" and result["existing"]==existing
    else:
        with pytest.raises(HTTPException):
            setup.plan(cursor,None,{"integration_id":"target"},{},contact,{}, {contact} if guard=="no_contact" else set(), {contact} if guard=="prior_effect" else set())


def test_reviewed_routes_validate_canonical_identity_without_allowing_another_person(monkeypatch):
    from app.institutional import broadcast_routes as routes
    from app.institutional.postgres_dialect import postgres_sql
    from pglast import parse_sql
    contact, identity=str(uuid4()),str(uuid4())
    seen=[]
    monkeypatch.setattr(routes.db,"institution",lambda _:"institution")
    monkeypatch.setattr(routes.db,"rows",lambda c,sql,*a:seen.append((sql,a)) or [{"ContactId":contact,"IdentityId":identity}])
    routes.validate_selection(None,None,{"integration_id":"target","filters":{"identity_ids":[identity],"contact_ids":[contact]}})
    sql,args=seen[0]
    assert "COALESCE(g.TargetContactId,i.ContactId)" in sql and args[:2]==("institution","target")
    translated=postgres_sql(sql,{"crm_channels2.ExternalIdentity":"dbo.identities","crm_workspace.Merge":"dbo.merges"})
    parse_sql(translated.replace("%s","NULL"))


def test_replaying_partial_setup_does_not_create_routes_again(monkeypatch):
    body=ProspectSetup(**command())
    identity=str(uuid4())
    previous={"items":[{"identity_id":identity,"contact_id":body.contact_ids[0],"consent_revision":4,"preserve_consent":False}],"held":[],"program":"registered_preicfes_voucher"}
    calls=[]
    @contextmanager
    def tx(auth,write=False,recent=False):
        assert write and recent
        yield None,{"UserId":"operator"}
    service=SimpleNamespace(tx=tx,settings=object(),save_consent=lambda auth,integration,identity,body:calls.append(body))
    monkeypatch.setattr(setup,"authorize",lambda *a:None)
    monkeypatch.setattr(setup.db,"replay",lambda *a:("hash",previous))
    monkeypatch.setattr(setup,"plan",lambda *a:pytest.fail("Do not re-plan an already recorded route"))
    monkeypatch.setattr(setup,"link",lambda *a:pytest.fail("Do not duplicate routes"))
    first=setup.setup(service,None,"target",body)
    second=setup.setup(service,None,"target",body)
    assert first["messages_sent"]==second["messages_sent"]==0
    assert calls[0].operation_id==calls[1].operation_id
    assert calls[0].revision==4


def test_setup_history_is_readonly_scoped_and_uses_latest_outcome(monkeypatch):
    from app.institutional import broadcasts
    selected, other = str(uuid4()), str(uuid4())
    @contextmanager
    def tx(auth, write=False, recent=False):
        assert not write and not recent
        yield SimpleNamespace(execute=lambda *a: pytest.fail("read-only history")), {}
    service = SimpleNamespace(tx=tx, settings=None)
    monkeypatch.setattr(broadcasts, "current", lambda *a: {"Document": json.dumps({"purpose":setup.notice.PURPOSE,"sent_stage":"","filters":{"audience_mode":"contacts","contact_ids":[selected]}})})
    monkeypatch.setattr(setup.db, "institution", lambda _: "institution")
    def rows(c, sql, *args):
        assert args == ("institution", setup.PURPOSE, "campaign")
        return [{"Result":json.dumps({"items":[],"held":[{"contact_id":selected,"reason":"human_control"},{"contact_id":other,"reason":"no_contact"}]})}, {"Result":json.dumps({"items":[{"contact_id":selected,"identity_id":"private"}],"held":[]})}]
    monkeypatch.setattr(setup.db, "rows", rows)
    monkeypatch.setattr(setup.db, "one", lambda *a: {"Name":"Camila"})
    result = setup.history(service, None, "campaign")
    assert result == {"messages_sent":0,"items":[{"contact_id":selected,"name":"Camila","reason":"human_control"}]}
    monkeypatch.setattr(broadcasts, "current", lambda *a: {"Document":"{}"})
    with pytest.raises(HTTPException) as error:
        setup.history(service, None, "campaign")
    assert error.value.detail == "registered_notice_scope_required"
