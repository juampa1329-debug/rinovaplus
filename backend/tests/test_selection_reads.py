from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.institutional.postgres_dialect import Cursor
from app.institutional.selection_reads import selected, selection_reads


def test_selection_is_fresh_outside_scope_and_defensive_inside_scope():
    c=Cursor(MagicMock(),{},{}); settings=object(); calls=[]
    def resolve(*_):
        calls.append(1)
        return {"configuration":{"model":"current"},"binding":"binding"}
    selected(c,settings,"chat","whatsapp",resolve)
    with selection_reads(c):
        first=selected(c,settings,"chat","whatsapp",resolve)
        first["configuration"]["model"]="changed locally"
        assert selected(c,settings,"chat","whatsapp",resolve)["configuration"]["model"]=="current"
    selected(c,settings,"chat","whatsapp",resolve)
    assert len(calls)==3
    assert not hasattr(c,"_p24_agent_selections")


@pytest.mark.parametrize("write",["UPDATE synthetic SET value=1", "SAVEPOINT phase", "ROLLBACK TO SAVEPOINT phase", "WITH base AS (SELECT 1) DELETE FROM synthetic"])
def test_any_mutation_or_rollback_invalidates_selection(write):
    c=Cursor(MagicMock(),{},{}); settings=object(); version=[1]
    def resolve(*_):return {"binding":version[0]}
    with selection_reads(c):
        assert selected(c,settings,"chat","whatsapp",resolve)["binding"]==1
        c.native(write)
        version[0]=2
        assert selected(c,settings,"chat","whatsapp",resolve)["binding"]==2


def test_nested_failure_restores_scope_but_cannot_restore_old_write_generation():
    c=Cursor(MagicMock(),{},{}); settings=object(); calls=[]
    def resolve(*_):calls.append(1);return {"value":len(calls)}
    with selection_reads(c):
        assert selected(c,settings,"chat","whatsapp",resolve)["value"]==1
        with pytest.raises(ValueError):
            with selection_reads(c):
                assert selected(c,settings,"chat","whatsapp",resolve)["value"]==2
                c.native("UPDATE synthetic SET value=1")
                raise ValueError("aborted")
        assert selected(c,settings,"chat","whatsapp",resolve)["value"]==3
    assert not hasattr(c,"_p24_agent_selections")


def test_settings_conversation_channel_and_next_scope_are_not_shared():
    c=Cursor(MagicMock(),{},{}); s1=object();s2=object();calls=[]
    def resolve(*_):calls.append(1);return {"value":len(calls)}
    with selection_reads(c):
        for s,conv,channel in [(s1,"a","whatsapp"),(s2,"a","whatsapp"),(s1,"b","whatsapp"),(s1,"a","instagram")]:
            selected(c,s,conv,channel,resolve)
    with selection_reads(c):selected(c,s1,"a","whatsapp",resolve)
    assert len(calls)==5


@pytest.mark.parametrize("c",[None,SimpleNamespace(),MagicMock()])
def test_legacy_or_mock_cursor_keeps_live_selection(c):
    calls=[]
    def resolve(*_):calls.append(1);return {}
    with selection_reads(c):
        selected(c,None,"chat","whatsapp",resolve)
        selected(c,None,"chat","whatsapp",resolve)
    assert len(calls)==2


def test_failed_resolution_never_becomes_cached_authority():
    c=Cursor(MagicMock(),{},{});calls=[]
    def resolve(*_):
        calls.append(1)
        if len(calls)==1:raise ValueError("not authorized")
        return {"ready":True}
    with selection_reads(c):
        with pytest.raises(ValueError):selected(c,None,"chat","whatsapp",resolve)
        assert selected(c,None,"chat","whatsapp",resolve)=={"ready":True}
