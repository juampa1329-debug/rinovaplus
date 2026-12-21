from unittest.mock import Mock

import pytest
from fastapi import HTTPException

from app.institutional.channel_workers import run_flow_once


def test_preparation_lock_timeout_does_not_skip_independently_guarded_queues():
    worker = Mock()
    worker.refresh.side_effect = HTTPException(503, "general_storage_unavailable")
    worker.once.return_value = True
    assert run_flow_once(worker) is True
    assert worker.method_calls == [("refresh", (), {}), ("once", (), {})]


@pytest.mark.parametrize("error", [HTTPException(403, "not_allowed"), RuntimeError("unexpected")])
def test_preparation_non_transient_failures_are_preserved(error):
    worker = Mock()
    worker.refresh.side_effect = error
    with pytest.raises(type(error)):
        run_flow_once(worker)
    worker.once.assert_not_called()


def test_preparation_still_precedes_dispatch_when_it_succeeds():
    worker = Mock()
    worker.once.return_value = False
    assert run_flow_once(worker) is False
    assert worker.method_calls == [("refresh", (), {}), ("once", (), {})]
