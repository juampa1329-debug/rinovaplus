"""Reviewed, atomic handover from a general silence journey to a program journey."""

import json
from copy import deepcopy
from datetime import timedelta
from uuid import UUID, uuid5

from fastapi import HTTPException

from app.institutional.campaign_models import document, now, scheduled
from app.institutional.campaigns import authority, event, get, issues, key, packed, public, reasons
from app.institutional.db import institution, one, rows


def silence(doc):
    return bool(doc.get("followup_only") and doc.get("exit_on_response")
                and not doc.get("entry_conditions", {}).get("followup_states"))


def reviewed(record, actor):
    """Preview only the approval this recent, explicit operation will persist."""
    return dict(record, ActorId=actor["UserId"], ActorAuthVersion=actor["AuthVersion"],
                ActorSessionId=actor["SessionId"])


def enable_delivered_campaign(c, s, target, actor, body, *, controlled=False):
    """Reviewed change of an unused program flow; never retire or replay old work."""
    dst = json.loads(target["Document"])
    programs = set(dst.get("entry_conditions", {}).get("program_ids", []))
    expiry = scheduled(dst.get("expires_local"), dst.get("timezone", "America/Bogota"))
    if (target["Kind"] != "flow" or target["State"] != "active" or not shape(dst) or not programs
            or dst.get("followup_origin", "conversation") != "conversation"
            or dst.get("contact_basis") != "marketing" or dst.get("channel") != "whatsapp"
            or not expiry or expiry <= now()
            or any(not dst["steps"][i].get("meta_template_id") or dst["steps"][i].get("crm_template_id") for i in (0, 2, 4))):
        raise HTTPException(409, "campaign_delivered_scope_review_required")
    pre = one(c, "SELECT * FROM crm_campaign8.Event WHERE InstitutionId=? AND EventId=? "
              "AND RecordId=? AND Kind='preflight'", institution(s), str(body.preflight_id), target["RecordId"])
    expected = dict(actor=actor["UserId"], session=actor["SessionId"], auth_version=actor["AuthVersion"],
                    record_revision=target["Revision"], record_hash=key(target["Document"]), issues=[])
    if not pre or pre["CreatedAt"] < now() - timedelta(minutes=10) or json.loads(pre["Document"]) != expected:
        raise HTTPException(409, "campaign_preflight_required")
    if one(c, "SELECT TOP(1) EnrollmentId FROM crm_campaign8.Enrollment WHERE InstitutionId=? AND FlowId=?",
           institution(s), target["RecordId"]):
        raise HTTPException(409, "campaign_delivered_existing_work_review_required")
    bound = rows(c, "SELECT TOP(2) * FROM crm_campaign8.Record WHERE InstitutionId=? AND Kind='trigger' "
                 "AND State='active' AND JSON_VALUE(Document,'$.flow_id')=?",
                 institution(s), str(target["RecordId"]).lower())
    if len(bound) != 1:
        raise HTTPException(409, "campaign_delivered_scope_review_required")
    trigger, = bound
    td = json.loads(trigger["Document"])
    if (td["flow_version"] != target["CurrentVersion"] or td["event_type"] != "inactivity"
            or td["idle_minutes"] != 480 or td["channel"] != "whatsapp"
            or set(td["conditions"].get("program_ids", [])) != programs
            or td["conditions"].get("followup_states")):
        raise HTTPException(409, "campaign_delivered_scope_review_required")
    for flow in rows(c, "SELECT TOP(501) * FROM crm_campaign8.Record WHERE InstitutionId=? AND Kind='flow' AND State='active'",
                     institution(s)):
        other = json.loads(flow["Document"])
        if (flow["RecordId"] != target["RecordId"] and silence(other) and other["integration_id"] == dst["integration_id"]
                and not other.get("entry_conditions", {}).get("program_ids")
                and programs - set(other.get("entry_conditions", {}).get("excluded_program_ids", []))):
            raise HTTPException(409, "campaign_exclusive_followup_required")
    for record in (target, trigger):
        authority(c, s, reviewed(record, actor))
    dst["followup_origin"] = "delivered_campaign"
    td["flow_version"] = target["CurrentVersion"] + 1
    version(c, s, target, document("flow", dst), actor, body)
    version(c, s, trigger, document("trigger", td), actor, body)
    for record in (target, trigger):
        if issues(c, s, get(c, s, str(record["RecordId"])), controlled=controlled):
            raise HTTPException(409, "campaign_preflight_invalid")
    result = public(get(c, s, str(target["RecordId"])))
    event(c, s, "delivered_campaign_followup_enabled", dict(program_options=len(programs),
          flow_version=target["CurrentVersion"] + 1, trigger_version=trigger["CurrentVersion"] + 1,
          real_delivery_required=True, prior_inbound_required=False), record=str(target["RecordId"]),
          actor=actor["UserId"], source=key("delivery-mode", body.operation_id))
    return result


def shape(doc):
    steps = doc.get("steps", [])
    return (silence(doc) and not doc.get("ab_test", {}).get("enabled")
            and [x["kind"] for x in steps] == ["send", "wait", "send", "wait", "send"]
            and [steps[i]["wait_minutes"] for i in (1, 3)] == [1680, 1440])


def version(c, s, record, doc, actor, body, *, activate=False):
    name = record["Name"].removesuffix(" · No activar") if activate else record["Name"]
    c.execute("UPDATE crm_campaign8.Record SET Name=?,Document=?,State=?,Revision=Revision+1,"
              "CurrentVersion=CurrentVersion+1,Epoch=Epoch+1,ActorId=?,ActorAuthVersion=?,"
              "ActorSessionId=?,ApprovedAt=SYSUTCDATETIME(),UpdatedAt=SYSUTCDATETIME() "
              "WHERE InstitutionId=? AND RecordId=? AND Revision=? AND State=?",
              name, packed(doc), "active" if activate else record["State"], actor["UserId"],
              actor["AuthVersion"], actor["SessionId"], institution(s), record["RecordId"],
              record["Revision"], record["State"])
    if c.rowcount != 1:
        raise HTTPException(409, "revision_conflict")
    c.execute("INSERT crm_campaign8.Version(InstitutionId,RecordId,VersionNo,Kind,Name,"
              "Document,Reason,ActorId,OperationId) VALUES(?,?,?,?,?,?,?,?,?)",
              institution(s), record["RecordId"], record["CurrentVersion"] + 1,
              record["Kind"], name, packed(doc), body.reason, actor["UserId"],
              str(uuid5(UUID(str(body.operation_id)), "replacement-version:" + str(record["RecordId"]))))


def replace(c, s, target, actor, body, *, controlled=False):
    from app.institutional.campaign_chat import links
    from app.institutional.campaign_runtime import guard, stop

    source = get(c, s, str(body.source_flow_id), "flow")
    if source["Revision"] != body.source_revision or source["RecordId"] == target["RecordId"]:
        raise HTTPException(409, "revision_conflict")
    src, dst = json.loads(source["Document"]), json.loads(target["Document"])
    programs = set(dst.get("entry_conditions", {}).get("program_ids", []))
    expiry = scheduled(dst.get("expires_local"), dst.get("timezone", "America/Bogota"))
    if (target["Kind"] != "flow" or target["State"] != "draft" or source["State"] != "active"
            or not shape(src) or not shape(dst) or not programs or not expiry or expiry <= now()
            or src["integration_id"] != dst["integration_id"] or src["channel"] != dst["channel"]
            or src.get("entry_conditions", {}).get("program_ids")
            or dst.get("contact_basis") != "marketing"
            or any(not dst["steps"][i].get("meta_template_id") for i in (0, 2, 4))):
        raise HTTPException(409, "campaign_replacement_scope_changed")
    pre = one(c, "SELECT * FROM crm_campaign8.Event WHERE InstitutionId=? AND EventId=? "
              "AND RecordId=? AND Kind='preflight'", institution(s), str(body.preflight_id), target["RecordId"])
    expected = dict(actor=actor["UserId"], session=actor["SessionId"], auth_version=actor["AuthVersion"],
                    record_revision=target["Revision"], record_hash=key(target["Document"]), issues=[])
    if (not pre or pre["CreatedAt"] < now() - timedelta(minutes=10)
            or json.loads(pre["Document"]) != expected or issues(c, s, target, controlled=controlled)):
        raise HTTPException(409, "campaign_preflight_required")
    triggers = rows(c, "SELECT TOP(501) * FROM crm_campaign8.Record WHERE InstitutionId=? "
                    "AND Kind='trigger'", institution(s))
    if len(triggers) > 500:
        raise HTTPException(413, "campaign_trigger_scope_limit")
    bound = []
    for flow, doc, state in ((source, src, "active"), (target, dst, "draft")):
        values = [v for v in triggers if str(json.loads(v["Document"]).get("flow_id")) == str(flow["RecordId"])]
        if len(values) != 1:
            raise HTTPException(409, "campaign_replacement_scope_changed")
        trigger = values[0]
        td = json.loads(trigger["Document"])
        if (trigger["State"] != state or td.get("event_type") != "inactivity"
                or td.get("idle_minutes") != 480 or td.get("channel") != doc["channel"]
                or td.get("conditions", {}).get("followup_states")
                or (state == "active" and td["flow_version"] != flow["CurrentVersion"])
                or (state == "draft" and set(td.get("conditions", {}).get("program_ids", [])) != programs)):
            raise HTTPException(409, "campaign_replacement_scope_changed")
        # The old approver may have been revoked. The present authorized user
        # is explicitly reviewing and versioning all four records together;
        # verify that user's real, current role/session rather than borrowing
        # the old approval. Ordinary worker guards never use this preview.
        authority(c, s, reviewed(flow, actor))
        authority(c, s, reviewed(trigger, actor))
        bound.append((trigger, td))
    (general_trigger, general_td), (target_trigger, target_td) = bound
    if one(c, "SELECT TOP(1) EnrollmentId FROM crm_campaign8.Enrollment WHERE InstitutionId=? "
           "AND FlowId=?", institution(s), target["RecordId"]):
        raise HTTPException(409, "campaign_replacement_target_used")
    runs = rows(c, "SELECT TOP(501) * FROM crm_campaign8.Enrollment WHERE InstitutionId=? "
                "AND FlowId=? AND VersionNo=? AND FlowEpoch=? AND State IN('waiting','queued','paused','uncertain')",
                institution(s), source["RecordId"], source["CurrentVersion"], source["Epoch"])
    if len(runs) > 500:
        raise HTTPException(413, "campaign_active_scope_limit")
    prepared = []
    for run in runs:
        if str(run["TriggerId"]) != str(general_trigger["RecordId"]) or run["TriggerVersion"] != general_trigger["CurrentVersion"]:
            raise HTTPException(409, "campaign_replacement_scope_changed")
        if json.loads(run["Context"])["program_id"] not in programs:
            prepared.append((run, "preserved", None))
            continue
        denied = None
        try:
            _, _, person = guard(c, s, run, ignore_state=True, reviewed_actor=actor)
            denied = next(iter(reasons(c, s, dst, person)), None)
        except HTTPException as exc:
            if exc.status_code != 409:
                raise
            denied = str(exc.detail)
        if denied:
            prepared.append((run, "excluded", denied))
            continue
        steps = rows(c, "SELECT * FROM crm_campaign8.Step WHERE InstitutionId=? AND EnrollmentId=?",
                     institution(s), run["EnrollmentId"])
        current = next((x for x in steps if x["StepIndex"] == run["StepIndex"]), None)
        compatible = (run["State"] == "waiting" and run["StepIndex"] in range(5)
                      and not any(x["StepIndex"] > run["StepIndex"] or
                                  (x["StepIndex"] < run["StepIndex"] and x["State"] != "completed") for x in steps)
                      and (not current or (current["State"] == "waiting"
                           and current["Kind"] == src["steps"][run["StepIndex"]]["kind"])))
        if compatible and current and current["Kind"] == "send":
            compatible = not current.get("NativeCampaignId") and not links(c, s, current)
        prepared.append((run, "migrated" if compatible else "held", None))
    next_src = deepcopy(src)
    excluded = sorted(set(src.get("entry_conditions", {}).get("excluded_program_ids", [])) | programs)
    next_src.setdefault("entry_conditions", {})["excluded_program_ids"] = excluded
    next_general_td = deepcopy(general_td)
    next_general_td.setdefault("conditions", {})["excluded_program_ids"] = sorted(
        set(general_td.get("conditions", {}).get("excluded_program_ids", [])) | programs)
    next_general_td["flow_version"] = source["CurrentVersion"] + 1
    next_target_td = deepcopy(target_td)
    next_target_td["flow_version"] = target["CurrentVersion"] + 1
    for record, doc, activate in ((source, document("flow", next_src), False),
                                  (general_trigger, document("trigger", next_general_td), False),
                                  (target, document("flow", dst), True),
                                  (target_trigger, document("trigger", next_target_td), True)):
        version(c, s, record, doc, actor, body, activate=activate)
    # Validate the final, linked active configuration in this same transaction.
    for record in (source, general_trigger, target, target_trigger):
        if issues(c, s, get(c, s, str(record["RecordId"])), controlled=controlled):
            raise HTTPException(409, "campaign_preflight_invalid")
    counts = dict(preserved=0, migrated=0, excluded=0, held=0)
    for run, result, denied in prepared:
        if result in {"excluded", "held"}:
            stop(c, s, run, denied or "campaign_replacement_review", paused=result == "held")
        else:
            flow, trigger = (target, target_trigger) if result == "migrated" else (source, general_trigger)
            c.execute("UPDATE crm_campaign8.Enrollment SET FlowId=?,VersionNo=?,FlowEpoch=?,TriggerId=?,"
                      "TriggerVersion=?,UpdatedAt=SYSUTCDATETIME() WHERE InstitutionId=? AND EnrollmentId=? "
                      "AND FlowId=? AND VersionNo=? AND FlowEpoch=? AND TriggerVersion=? AND State=? AND StepIndex=?",
                      flow["RecordId"], flow["CurrentVersion"] + 1, flow["Epoch"] + 1, trigger["RecordId"],
                      trigger["CurrentVersion"] + 1, institution(s), run["EnrollmentId"], source["RecordId"],
                      run["VersionNo"], run["FlowEpoch"], run["TriggerVersion"], run["State"], run["StepIndex"])
            if c.rowcount != 1:
                raise HTTPException(409, "revision_conflict")
            event(c, s, "followup_replaced", dict(old_version=run["VersionNo"],
                  new_version=flow["CurrentVersion"] + 1, step_index=run["StepIndex"],
                  previous_due=run["DueAt"].isoformat(), due=run["DueAt"].isoformat(),
                  result=result), record=str(flow["RecordId"]), enrollment=str(run["EnrollmentId"]),
                  actor=actor["UserId"], source=key("replacement", body.operation_id, run["EnrollmentId"]))
        counts[result] += 1
    result = public(get(c, s, str(target["RecordId"])))
    result["replacement"] = dict(**counts, excluded_program_ids=excluded)
    event(c, s, "followup_replaced_summary", result["replacement"], record=str(target["RecordId"]),
          actor=actor["UserId"], source=key("replacement-summary", body.operation_id))
    return result
