"""Deterministic document declarations, never extracted from media or model text."""

import re
import unicodedata


TYPES = {
    "CC": "CC", "CEDULA": "CC", "CEDULA DE CIUDADANIA": "CC", "CEDULA DE CIUADADANIA": "CC",
    "TI": "TI", "TARJETA": "TI", "TARJETA DE IDENTIDAD": "TI", "TARJETA IDENTIDAD": "TI",
    "TARJETA DE INDENTIDAD": "TI", "TARJETA INDENTIDAD": "TI",
    "CE": "CE", "CEDULA DE EXTRANJERIA": "CE",
    "PA": "PASAPORTE", "PASAPORTE": "PASAPORTE", "PPT": "PPT",
    "RC": "RC", "REGISTRO CIVIL": "RC",
}
LABEL = "(?:" + "|".join(sorted(TYPES, key=len, reverse=True)) + ")"
NUMBER = r"(?:[0-9]{1,3}(?:[. ][0-9]{3}){1,5}|[A-Z0-9]{4,16})"


def text(body):
    if not isinstance(body, str) or len(body) > 180:
        return ""
    value = "".join(c for c in unicodedata.normalize("NFKD", body.upper())
                    if not unicodedata.combining(c)).strip()
    if any(c in value for c in '?¿"<>\n\r'):
        return ""
    value = re.sub(r"\bC(?:\s*\.\s*|\s+)C\b\.?", "CC", value)
    value = re.sub(r"\bT(?:\s*\.\s*|\s+)I\b\.?", "TI", value)
    value = re.sub(r"\b(CC|TI)\.(?=\s|[:#]|$)", r"\1", value)
    value = re.sub(r"\s+", " ", value).strip(" .!")
    value = re.sub(r"^TIPO (?:DE )?DOCUMENTO(?: ES)?(?:\s*[:#-]\s*|\s+)", "", value)
    return re.sub(r"[,;]?\s+(?:MUCHAS )?GRACIAS$", "", value).strip()


def number(value):
    if not isinstance(value, str):
        return None
    value = value.upper().strip()
    if re.fullmatch(r"[0-9]{1,3}(?:[. ][0-9]{3}){1,5}", value):
        value = re.sub(r"[. ]", "", value)
    return value if re.fullmatch(r"[A-Z0-9]{4,16}", value) and any(c.isdigit() for c in value) else None


def document_input(body):
    value = text(body)
    full = identity_input(body)
    if full:
        return full["number"]
    found = re.fullmatch(r"(?:(?:MI )?(?:NUMERO DE )?(?:DOCUMENTO|IDENTIFICACION)(?: ES)?\s*[:#]?\s*)?(" + NUMBER + r")", value)
    return number(found[1]) if found else None


def registration_declaration(body, event):
    """Remove a trailing name only when it matches the signed registration."""
    person = event.get("persona") or {}
    given = text(person.get("nombres"))
    surname = text(person.get("primerApellido"))
    if not given or not surname:
        return body
    second = text(person.get("segundoApellido"))
    names = {f"{given} {surname}", f"{given.split()[0]} {surname}"}
    if second:
        names.add(f"{given} {surname} {second}")
    value = text(body)
    for name in sorted(names, key=len, reverse=True):
        if value.endswith(" " + name):
            return value[: -len(name)].rstrip(" ,;.-")
    return body


def registration_document(body, event):
    return document_input(body) or document_input(registration_declaration(body, event))


def registration_identity(body, event):
    return identity_input(body) or identity_input(registration_declaration(body, event))


def exact_declaration(body):
    parsed = identity_input(body)
    if not parsed:
        return None
    # The parser normalizes labels for Spanish conversation. SIIE's lookup
    # is case-sensitive, so recover the exact token from the original body.
    exact = exact_number(body, parsed["number"])
    return {**parsed, "number": exact} if exact else None


def exact_number(body, normalized):
    if not normalized:
        return None
    tokens = {re.sub(r"[. ]", "", token) for token in re.findall(
        r"(?<![A-Za-z0-9])" + NUMBER + r"(?![A-Za-z0-9])", body, flags=re.I | re.ASCII
    ) if number(token) == normalized}
    return tokens.pop() if len(tokens) == 1 else None


def document_declarations(messages, event=None):
    """Read same-route incoming messages, newest first, without joining unrelated inputs."""
    for index, row in enumerate(messages):
        body, message = row["Body"], str(row["MessageId"]).lower()
        full = exact_declaration(body)
        if not full and event:
            full = exact_declaration(registration_declaration(body, event))
        if full:
            yield full, message, None
            continue
        bare = exact_number(body, document_input(body))
        if not bare:
            continue
        typed = []
        for offset in (-1, 1):
            adjacent = index + offset
            if not 0 <= adjacent < len(messages) or not (kind := type_input(messages[adjacent]["Body"])):
                continue
            opposing = index + 2 * offset
            if 0 <= opposing < len(messages) and (other := document_input(messages[opposing]["Body"])) and other != bare.upper():
                continue  # A type between two different numbers is ambiguous.
            typed.append((kind, str(messages[adjacent]["MessageId"]).lower()))
        if len({kind for kind, _ in typed}) == 1:
            yield {"type": typed[0][0], "number": bare}, message, typed[0][1]


def type_input(body):
    value = text(body)
    found = re.fullmatch(r"(?:(?:ES |TENGO |MI DOCUMENTO ES |MI IDENTIFICACION ES ))?(?:LA |MI |UNA )?(" + LABEL + ")", value)
    return TYPES[found[1]] if found else None


def identity_input(body):
    if isinstance(body, str) and len(body) <= 180:
        # A complete, anchored declaration may put its label and number on separate lines.
        body = body.replace("\r", " ").replace("\n", " ")
    value = text(body)
    value = re.sub(
        r"^(?:HOLA|BUEN DIA|BUENOS DIAS|BUENAS TARDES|BUENAS NOCHES)[,!. ]+", "", value
    )
    prefix = (
        r"(?:(?:ES |TENGO )|(?:(?:QUE PENA|PERDON|DISCULPA)[, ]+)?"
        r"(?:FUE CON|USE|LO LLENE CON) )?"
        r"(?:(?:MI )?(?:NUMERO DE |DOCUMENTO ES |IDENTIFICACION ES ))?(?:LA |MI |UNA )?"
    )
    found = re.fullmatch(prefix + "(" + LABEL + r")(?:\s+(?:NUMERO|NRO|NO|ES))?\s*[:#]?\s*(" + NUMBER + ")", value)
    if found:
        parsed = number(found[2])
        return {"type": TYPES[found[1]], "number": parsed} if parsed else None
    found = re.fullmatch("(" + NUMBER + r")\s+(?:ES )?(?:MI |LA )?(" + LABEL + ")", value)
    if found:
        parsed = number(found[1])
        return {"type": TYPES[found[2]], "number": parsed} if parsed else None
    return None
