"""Reuse agent selection only inside an explicit scope and before any write."""
from contextlib import contextmanager
from copy import deepcopy


@contextmanager
def selection_reads(cursor):
    if not hasattr(cursor, "__dict__") or type(getattr(cursor, "write_serial", None)) is not int:
        yield
        return
    name = "_p24_agent_selections"
    absent = object()
    previous = vars(cursor).get(name, absent)
    setattr(cursor, name, {})
    try:
        yield
    finally:
        if previous is absent:
            delattr(cursor, name)
        else:
            setattr(cursor, name, previous)


def selected(cursor, settings, conversation, channel, resolve):
    cache = vars(cursor).get("_p24_agent_selections") if hasattr(cursor, "__dict__") else None
    if not isinstance(cache, dict) or type(getattr(cursor, "write_serial", None)) is not int:
        return resolve(cursor, conversation, channel)
    key = (id(settings), id(resolve), str(conversation).lower(), channel, cursor.write_serial)
    if key not in cache:
        # Old generations, including scopes spanning our own projections, are
        # unusable as soon as any mutation/savepoint/rollback was attempted.
        if len(cache) >= 8:
            cache.clear()
        cache[key] = deepcopy(resolve(cursor, conversation, channel))
    return deepcopy(cache[key])
