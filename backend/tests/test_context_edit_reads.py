"""Absent edits may be reused within preparation, never across revalidation."""
from types import SimpleNamespace

import pytest

from app.institutional import channel_edits as edits, whatsapp_gemini as worker


def message(identity="a", direction="incoming"):
    return dict(MessageId=identity, Body="original", Direction=direction)


def test_negative_reads_only_reused_in_one_preparation(monkeypatch):
    calls = []
    def project(c, s, conv, messages):
        calls.append((conv, [m["id"] for m in messages]))
        return {}
    monkeypatch.setattr(edits, "project", project)
    c = SimpleNamespace()
    original = [message()]
    assert edits.history(c, None, "chat", original) == original
    with edits.context_reads(c):
        assert edits.history(c, None, "chat", original) == original
        assert edits.history(c, None, "chat", original + [message("b"), message("out", "outgoing")])[-1]["Body"] == "original"
        assert edits.history(c, None, "other-chat", original) == original
    assert not hasattr(c, "_reply_missing_edits")
    assert edits.history(c, None, "chat", original) == original
    assert calls == [("chat", ["a"]), ("chat", ["a"]), ("chat", ["b"]),
                     ("other-chat", ["a"]), ("chat", ["a"])]


@pytest.mark.parametrize("verified", [False, True])
def test_positive_and_unverifiable_edits_are_read_again(monkeypatch, verified):
    calls = []
    def project(c, s, conv, messages):
        calls.append([m["id"] for m in messages])
        return {"a": dict(body="changed " + str(len(calls)), messageEdit=dict(verified=verified),
            replyTo=dict(id="target", body="previous"), editTargetExternal="external")}
    monkeypatch.setattr(edits, "project", project)
    c = SimpleNamespace()
    with edits.context_reads(c):
        first = edits.history(c, None, "chat", [message()])[0]
        second = edits.history(c, None, "chat", [message()])[0]
    assert "changed 1" in first["Body"] and "changed 2" in second["Body"]
    assert calls == [["a"], ["a"]]
    if verified:
        assert second["edit_target_id"] == "target"
        assert second["body_origin"] == "authenticated_message_edit"
        assert "Mensaje anterior: previous" in second["Body"]


def test_lookup_failure_is_not_cached_and_nested_scope_is_restored(monkeypatch):
    calls = []
    def project(c, s, conv, messages):
        calls.append([m["id"] for m in messages])
        if len(calls) == 1:
            raise ValueError("lookup failed")
        return {}
    monkeypatch.setattr(edits, "project", project)
    c = SimpleNamespace()
    with edits.context_reads(c):
        outer = c._reply_missing_edits
        with pytest.raises(ValueError):
            edits.history(c, None, "chat", [message()])
        edits.history(c, None, "chat", [message()])
        with edits.context_reads(c):
            edits.history(c, None, "chat", [message()])
        assert c._reply_missing_edits is outer
        edits.history(c, None, "chat", [message()])
    assert calls == [["a"], ["a"], ["a"], []]
    assert not hasattr(c, "_reply_missing_edits")


def test_worker_revalidation_sees_edit_appearing_after_prior_preparation(monkeypatch):
    c = SimpleNamespace()
    present = False
    calls = []
    def project(cursor, s, conv, messages):
        calls.append([m["id"] for m in messages])
        return {"a": dict(body="new text", messageEdit=dict(verified=True),
            replyTo=dict(id="target", body="old text"), editTargetExternal="external")} if present else {}
    monkeypatch.setattr(edits, "project", project)
    def prepare(cursor, s, data, source):
        edits.history(cursor, s, "chat", [message()])
        return edits.history(cursor, s, "chat", [message()])
    monkeypatch.setattr(worker, "_reply_context", prepare)
    assert worker.reply_context(c, None, None, None)[0]["Body"] == "original"
    present = True
    assert "new text" in worker.reply_context(c, None, None, None)[0]["Body"]
    assert calls == [["a"], [], ["a"], ["a"]]
    def failure(*_):
        raise ValueError("preparation failed")
    monkeypatch.setattr(worker, "_reply_context", failure)
    with pytest.raises(ValueError):
        worker.reply_context(c, None, None, None)
    assert not hasattr(c, "_reply_missing_edits")


@pytest.mark.parametrize("cursor", [None, object()])
def test_non_extensible_cursor_keeps_existing_path(monkeypatch, cursor):
    monkeypatch.setattr(edits, "project", lambda *_: {})
    with edits.context_reads(cursor):
        assert edits.history(cursor, None, "chat", [message()]) == [message()]
