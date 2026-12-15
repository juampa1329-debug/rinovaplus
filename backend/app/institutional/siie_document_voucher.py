"""Server-side lookup for the SIIE PRE-ICFES application credential."""

import json

from fastapi import HTTPException

from app.institutional import db, siie_api, siie_preicfes_client as source


def catalogue_pages(route, query, environment):
    for _ in range(4):
        page = siie_api.read(route, query)
        if page["environment"] != environment:
            raise HTTPException(409, "siie_environment_changed")
        yield page["data"]
        if not page["data"].get("next_cursor"):
            return
        query = {**query, "cursor": page["data"]["next_cursor"]}
    raise HTTPException(409, "siie_finance_configuration_required")


def lookup(service, environment, declaration, *, offers=None):
    from app.institutional.siie_onboarding import preicfes

    if offers is None:
        offers = set()
        for page in catalogue_pages("programs", {}, environment):
            for program in page["items"]:
                if not preicfes(program.get("name", "")):
                    continue
                query = {"program_id": str(program["program_id"])}
                for options in catalogue_pages("offers", query, environment):
                    for value in options["items"]:
                        if value.get("active") is True:
                            offers.add((int(siie_api.positive(value["source_offer_id"])),
                                        int(siie_api.positive(value["period_id"]))))
    if not 1 <= len(offers) <= 8:
        raise HTTPException(409, "siie_finance_configuration_required")
    evidence = {"tipoId": source.document_type_id(environment, declaration["type"]), "documento": declaration["number"]}
    result = []
    for offer, period in sorted({tuple(pair) for pair in offers}):
        try:
            row = service.request("document_lookup", {**evidence, "idOferta": offer, "idPeriodo": period}, environment)["data"]
        except HTTPException as error:
            if error.detail != "siie_document_lookup_not_found":
                raise
        else:
            if not preicfes(row.get("programa", "")):
                raise HTTPException(409, "siie_finance_registration_mismatch")
            result.append(row)
    if not result:
        raise HTTPException(404, "siie_document_lookup_not_found")
    if len(result) != 1:
        raise HTTPException(409, "siie_document_lookup_review")
    ids = {key: result[0][key] for key in source.IDS}
    registered = service.request("registration", {"idInscripcion": ids["idInscripcion"]}, environment)["data"]
    if (any(registered.get(key) != ids[key] for key in source.IDS)
            or registered["documento"] != evidence["documento"] or not preicfes(registered.get("programName", ""))):
        raise HTTPException(409, "siie_finance_registration_mismatch")
    return ids, registered


def save_alternate_phone(c, contact, wa_id, registered_phone):
    from app.institutional.prospect_import import phone

    alternate = phone(wa_id)
    if not alternate or phone(registered_phone) == alternate:
        return False
    row = db.one(c, "SELECT Phone,CustomValues FROM crm.Contact WITH(UPDLOCK,HOLDLOCK) WHERE ContactId=?", contact)
    if not row:
        return False
    custom = json.loads(row["CustomValues"] or "{}")
    if custom.get("telefono_2") or len(custom) >= 100:
        return False
    custom["telefono_2"] = alternate
    c.execute("UPDATE crm.Contact SET CustomValues=?,UpdatedAt=SYSUTCDATETIME() WHERE ContactId=?",
              json.dumps(custom, ensure_ascii=False), contact)
    return True
