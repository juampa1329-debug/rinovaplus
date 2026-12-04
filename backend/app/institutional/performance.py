"""Opt-in, request-local durations. Never collect SQL, parameters or identities."""
from contextlib import contextmanager
from contextvars import ContextVar
from time import monotonic

_trace = ContextVar("crm_performance_durations", default=None)
FIELDS = ("connect", "setup", "lock", "authority", "body", "finish", "sql", "compile", "queries")


@contextmanager
def capture():
    samples = []
    token = _trace.set(samples)
    try:
        yield samples
    finally:
        _trace.reset(token)


def record(sample):
    target = _trace.get()
    if target is not None and len(target) < 8:
        target.append({k: min(60000, max(0, float(sample.get(k, 0)))) for k in FIELDS
                       if isinstance(sample.get(k, 0), (int, float))})


def header(samples, elapsed_ms):
    parts = ["app;dur=" + str(round(elapsed_ms, 1))]
    for field in FIELDS:
        value = round(sum(v.get(field, 0) for v in samples), 1)
        parts.append("db_" + field + (";desc=\"" + str(int(value)) + "\"" if field == "queries" else ";dur=" + str(value)))
    return ", ".join(parts)


def install(app):
    @app.middleware("http")
    async def timing(request, call_next):
        if not (request.method == "GET" and request.url.path.startswith("/api/institution/workspace/")
                and request.headers.get("x-crm-performance") == "1"):
            return await call_next(request)
        started = monotonic()
        with capture() as samples:
            response = await call_next(request)
            # Existing middleware must authorize the read first. Denials expose
            # no timings, and this instrumentation grants no new permissions.
            if response.status_code == 200:
                response.headers["Server-Timing"] = header(samples, (monotonic() - started) * 1000)
            return response
