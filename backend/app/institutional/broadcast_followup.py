"""Move CRM stage only after a real Meta sent/delivered/read receipt."""

import json
import time
from uuid import UUID, uuid5

from fastapi import HTTPException

from app.institutional import db
from app.modules.crm_configuration.application.service import read_configuration


def observe(c, settings, queue, status, *, default_stage="", configuration=None):
    if status not in {"sent", "delivered", "read"}:
        return False
    from app.institutional.broadcast_dispatch import record
    from app.institutional.broadcasts import authority, current

    recipient = record(c, settings, str(queue))
    if not recipient:
        return False
    snapshot = json.loads(recipient["Snapshot"])
    target = snapshot.get("sent_stage") or default_stage
    expected = snapshot.get("audience_profile", {}).get("stage", "")
    contact = snapshot.get("canonical_contact")
    if not target or not expected or not contact:
        return False
    operation = str(uuid5(UUID(str(recipient["RecipientId"])), "sent-crm-stage-v1"))
    if c.execute(
        "SELECT 1 FROM crm_access.Operation WHERE InstitutionId=? "
        "AND OperationId=? AND Action='broadcast.followup_stage'",
        db.institution(settings),
        operation,
    ).fetchone():
        return False
    campaign = current(c, settings, str(recipient["CampaignId"]))
    try:
        actor = authority(c, settings, campaign)
    except HTTPException:
        return False
    if "crm.write" not in json.loads(actor["Actions"]):
        return False
    if configuration is None:
        configuration, _ = read_configuration(c, foundation=True)
    if not any(v.active and v.label == target for v in configuration.stages):
        return False
    changed = False
    if (
        not c.execute(
            "SELECT 1 FROM crm_workspace.Merge WHERE SourceContactId=? AND Active=1",
            contact,
        ).fetchone()
        and expected != target
    ):
        changed = (
            c.execute(
                "UPDATE crm.Contact SET Stage=?,UpdatedAt=SYSUTCDATETIME() "
                "WHERE ContactId=? AND Stage=?",
                target,
                contact,
                expected,
            ).rowcount
            == 1
        )
    if changed:
        c.execute("UPDATE crm_workspace.State SET Revision=Revision+1 WHERE StateId=1")
    result = {
        "changed": changed,
        "reason": "sent_receipt" if changed else "stage_preserved",
    }
    db.record_operation(
        c,
        settings,
        actor["UserId"],
        operation,
        "broadcast.followup_stage",
        contact,
        db.bound_hash(settings, snapshot, "broadcast.followup_stage"),
        result,
    )
    db.audit(
        c,
        settings,
        actor["UserId"],
        "broadcast.followup_stage",
        contact,
        fields=["stage"] if changed else [],
        reason=result["reason"],
    )
    return changed


BATCH = 24
CHECK_INTERVAL = 30 * 60


def received_preinscritos(
    c, settings, initial_stage, followup_stage, *, after=None, queue_ids=()
):
    from app.institutional.campaign_inactivity import delivery_sql
    from app.institutional.contact_preference import suppression_query

    suppressed, suppression_params = suppression_query(settings)
    frontier = (
        " AND (q.CreatedAt>? OR (q.CreatedAt=? AND q.QueueId>?))" if after else ""
    )
    exact = (
        " AND q.QueueId IN(" + ",".join("?" for _ in queue_ids) + ")"
        if queue_ids
        else ""
    )
    return db.rows(
        c,
        f"SELECT TOP({BATCH}) q.QueueId,q.State,q.CreatedAt FROM crm_access.Setting st "
        "JOIN crm.Contact p ON st.Section=CONCAT('sg:',REPLACE(LOWER(CONVERT(varchar(36),p.ContactId)),'-','')) "
        "JOIN crm_broadcast7.Recipient r ON r.InstitutionId=st.InstitutionId AND r.ContactId=p.ContactId "
        "JOIN crm_channels2.SendJob q ON q.InstitutionId=r.InstitutionId AND q.QueueId=r.CurrentQueueId AND q.IdentityId=r.IdentityId "
        "JOIN crm_channels2.ExternalIdentity i ON i.InstitutionId=q.InstitutionId AND i.IntegrationId=q.IntegrationId "
        "AND i.IdentityId=q.IdentityId AND i.ContactId=p.ContactId "
        "WHERE st.InstitutionId=? AND st.Section LIKE 'sg:%' AND JSON_VALUE(st.Document,'$.metadata.source')='siie' "
        "AND JSON_VALUE(st.Document,'$.metadata.classification')='pre_registered' "
        "AND p.Type='Preinscrito' AND p.Stage=? AND JSON_VALUE(r.Snapshot,'$.audience_profile.stage')=p.Stage "
        "AND JSON_VALUE(r.Snapshot,'$.canonical_contact')=LOWER(CONVERT(varchar(36),p.ContactId)) "
        "AND COALESCE(NULLIF(JSON_VALUE(r.Snapshot,'$.sent_stage'),''),?)=? "
        "AND q.CreatedAt>=st.UpdatedAt AND q.State IN('delivered','read') AND q.ExternalId IS NOT NULL "
        "AND EXISTS(SELECT 1 FROM crm_channels2.WebhookEvent e WHERE e.InstitutionId=q.InstitutionId "
        "AND e.IntegrationId=q.IntegrationId AND e.ProviderEventId COLLATE Latin1_General_100_BIN2=q.ExternalId "
        "AND e.Kind='status' AND e.Status='processed' AND JSON_VALUE(e.Payload,'$.text') IN('delivered','read')) "
        "AND NOT EXISTS(SELECT 1 FROM crm_workspace.Merge g WHERE g.SourceContactId=p.ContactId AND g.Active=1) "
        "AND NOT EXISTS(SELECT 1 FROM ("
        + suppressed
        + ") optout WHERE optout.ContactId=p.ContactId) "
        + delivery_sql()
        + frontier
        + exact
        + " ORDER BY q.CreatedAt,q.QueueId",
        db.institution(settings),
        initial_stage,
        followup_stage,
        followup_stage,
        *suppression_params,
        *((after[0], after[0], after[1]) if after else ()),
        *queue_ids,
    )


def configured_stages(c, settings):
    from app.institutional.siie_webhook import config

    intake = config(c, settings)
    configuration, _ = read_configuration(c, foundation=True)
    initial = next(
        (
            s.label
            for s in configuration.stages
            if s.active and s.key == intake["stage_key"]
        ),
        "",
    )
    target = "Seguimiento"
    if (
        not initial
        or initial == target
        or not any(s.active and s.label == target for s in configuration.stages)
    ):
        return None
    return initial, target, configuration


class PreinscritosReconciler:
    """Reconcile approved broadcast deliveries without producing another send."""

    def __init__(self, settings):
        self.settings = settings
        self.next_check = 0
        self.after = None

    def once(self):
        now = time.monotonic()
        if now < self.next_check:
            return
        self.next_check = now + CHECK_INTERVAL
        from app.institutional.store import transaction

        with transaction(self.settings, anonymous=True) as c:
            if getattr(self.settings, "postgres_profile", False):
                c.execute("SET LOCAL jit = off")
            stages = configured_stages(c, self.settings)
            if not stages:
                self.after = None
                return
            candidates = received_preinscritos(
                c, self.settings, *stages[:2], after=self.after
            )
        if candidates:
            with transaction(self.settings, True, anonymous=True) as c:
                current = configured_stages(c, self.settings)
                if not current or current[:2] != stages[:2]:
                    self.after = None
                    return
                confirmed = received_preinscritos(
                    c,
                    self.settings,
                    *current[:2],
                    queue_ids=tuple(row["QueueId"] for row in candidates),
                )
                for candidate in confirmed:
                    observe(
                        c,
                        self.settings,
                        candidate["QueueId"],
                        candidate["State"],
                        default_stage=current[1],
                        configuration=current[2],
                    )
        if len(candidates) == BATCH:
            last = candidates[-1]
            self.after = (last["CreatedAt"], last["QueueId"])
            self.next_check = 0
        else:
            self.after = None
