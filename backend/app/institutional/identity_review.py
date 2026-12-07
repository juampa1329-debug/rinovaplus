"""CRM view of quarantined identity conflicts, never a source of new messages."""

from fastapi import Query

from app.institutional import db
from app.institutional.auth import authorize
from app.institutional.channel_recovery import identity_review
from app.institutional.policy import request_authority
from app.institutional.store import transaction


def listing(c, s, query="", offset=0):
    pattern = "%" + query.strip().lower().replace("[", "[[]").replace("%", "[%]").replace("_", "[_]") + "%"
    values = db.rows(c, "WITH base AS (SELECT e.EventId,e.IntegrationId,e.ApplicationId,e.Kind,e.Status,e.LastErrorCode,"
                     "e.Payload,e.CreatedAt,e.RowVersion,i.DisplayName,JSON_VALUE(e.Payload,'$.contact_name') AS ProviderName "
                     "FROM crm_channels2.WebhookEvent e "
                     "JOIN crm_channels2.Integration i ON i.InstitutionId=e.InstitutionId AND i.IntegrationId=e.IntegrationId "
                     "WHERE e.InstitutionId=? AND i.Channel='whatsapp' AND e.Status IN('quarantined','failed') "
                     "AND e.LastErrorCode='provider_whatsapp_identity_conflict') "
                     "SELECT * FROM base WHERE (?='' OR ProviderName LIKE ? "
                     "OR DisplayName LIKE ?) ORDER BY CreatedAt DESC,EventId "
                     "OFFSET ? ROWS FETCH NEXT 26 ROWS ONLY", db.institution(s), query.strip(), pattern, pattern, offset)
    result = []
    for row in values[:25]:
        from json import loads
        effect = loads(row["Payload"])
        result.append({"id":db.uid(str(row["EventId"])), "account_id":db.uid(str(row["IntegrationId"])),
                       "account":row["DisplayName"], "created_at":db.utc(row["CreatedAt"]),
                       "message":str(effect.get("text") or "")[:500],
                       "row_version":bytes(row["RowVersion"]).hex(),
                       "review":identity_review(c, s, row, row, True)})
    return {"items":result,"has_more":len(values)>25,"read_only":True}


def install(app, s):
    @app.get("/api/institution/workspace/identity-review")
    def read(q: str = Query("", max_length=100), offset: int = Query(0, ge=0, le=100000)):
        with transaction(s, False, permission="crm.read") as c:
            authorize(c, s, request_authority.get(), "crm.read")
            authorize(c, s, request_authority.get(), "inbox.read")
            return listing(c, s, q, offset)
