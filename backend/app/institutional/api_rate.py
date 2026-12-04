"""Atomic PostgreSQL API counter, independent of CRM business writers."""

from app.institutional.db import bound_hash, institution


def consume(c, settings, reference, limit, window):
    # Only the API request counter uses this path. Login, MFA, reauthentication
    # and business mutations keep their existing transaction/locking protocol.
    # The unique bucket row serializes concurrent callers, including other
    # backend replicas. Denied requests do not increment or renew the window.
    table = settings.ticket["table_map"]["crm_access.RateBucket"].split(".", 1)[1].lower()
    c.native(
        "INSERT INTO rinovaplus_crm." + table + " AS bucket "
        "(InstitutionId,BucketHash,WindowAt,Attempts) VALUES(%s,%s,timezone('UTC',statement_timestamp()),1) "
        "ON CONFLICT(InstitutionId,BucketHash) DO UPDATE SET "
        "Attempts=CASE WHEN bucket.WindowAt<=timezone('UTC',statement_timestamp())-(%s * INTERVAL '1 second') "
        "THEN 1 ELSE bucket.Attempts+1 END,"
        "WindowAt=CASE WHEN bucket.WindowAt<=timezone('UTC',statement_timestamp())-(%s * INTERVAL '1 second') "
        "THEN timezone('UTC',statement_timestamp()) ELSE bucket.WindowAt END,"
        "LockedUntil=CASE WHEN bucket.WindowAt<=timezone('UTC',statement_timestamp())-(%s * INTERVAL '1 second') "
        "THEN NULL ELSE bucket.LockedUntil END "
        "WHERE bucket.WindowAt<=timezone('UTC',statement_timestamp())-(%s * INTERVAL '1 second') OR bucket.Attempts<%s "
        "RETURNING Attempts",
        institution(settings), bound_hash(settings, reference, "rate"), window, window, window, window, limit,
    )
    return c.fetchone() is not None
