"""Per-exact-environment clock policy; never alters timestamps or expiry rules."""
import json
import os
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from fastapi import HTTPException

from app.institutional import siie_environment


@dataclass(frozen=True)
class Policy:
    mode: str = "strict"

    @property
    def ignore_remote_clock(self):
        return self.mode == "ignore_remote_clock"


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("duplicate_policy")
        result[key] = value
    return result


def current(environment=None):
    raw = os.getenv("SIIE_TEMPORAL_POLICIES", "{}")
    try:
        if len(raw) > 16384:
            raise ValueError("policy_size")
        policies = json.loads(raw, object_pairs_hook=_pairs)
        if type(policies) is not dict or len(policies) > 32:
            raise ValueError("policy_object")
        for base, mode in policies.items():
            parsed = urlsplit(base)
            if (mode not in {"strict", "ignore_remote_clock"}
                    or parsed.scheme not in {"https", "http"} or not parsed.hostname
                    or parsed.username or parsed.password or parsed.query or parsed.fragment
                    or not base.endswith("/") or not parsed.path
                    or any(v in {".", ".."} for v in parsed.path.split("/"))
                    or re.search(r"[\s\x00-\x1f\x7f\\%]", base)):
                raise ValueError("policy_entry")
        if environment is None and siie_environment.configured():
            environment = siie_environment.current()
        # Exact string matching, including path case and the final slash. A
        # policy never changes network allowlists or a durable work's origin.
        return Policy(policies.get(environment.base_url, "strict") if environment else "strict")
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(503, "siie_temporal_policy_invalid") from None
