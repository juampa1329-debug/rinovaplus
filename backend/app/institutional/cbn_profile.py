"""Small editorial review of public institutional sources; never a financial source."""

import re
from uuid import NAMESPACE_URL, uuid5

from app.institutional.financial_guidance import BANK, BANK_LOCATIONS, POLICY as FINANCIAL_GUIDANCE

REVIEWED = "2026-11-20"
ADMISSIONS_LOCATION = "Avenida del Libertador #13-45, frente a la Registraduría, Santa Marta"
ADMISSIONS_SERVICE_HOURS = "de 8:00 a. m. a 6:00 p. m., en jornada continua"
SCHOLARSHIP_OFFICE_GUIDANCE = (
    "Si ya tienes una beca asignada, debes hacer el trámite presencialmente en la oficina de Admisiones de CBN, "
    "ubicada en " + ADMISSIONS_LOCATION + "."
)
REGISTRATION_URL = "https://siieplus.online/SIIEWebPlus/inscripciones"
PREICFES_REGISTRATION_URL = "https://siieplus.online/SIIEWEBPLUS/PreIcfes/Inscripcion.html"
VOUCHER_AFTER_REGISTRATION = (
    "Cuando termines la inscripción, escríbenos por este mismo chat si deseas el volante de consignación."
)


def with_voucher_invitation(text):
    if family_rate_question(text):
        return text
    if not any(url.casefold() in text.casefold() for url in (REGISTRATION_URL, PREICFES_REGISTRATION_URL)):
        return text
    if VOUCHER_AFTER_REGISTRATION.casefold() in text.casefold():
        return text
    return text.rstrip() + "\n\n" + VOUCHER_AFTER_REGISTRATION


REGISTRATION_POLICY = (
    "\nINSCRIPCIÓN: si desea inscribirse o adelantar el proceso, comparte el formulario oficial: "
    "PRE-ICFES tiene enlace específico; los demás programas, el general para elegir programa y jornada. No intercambies enlaces. "
    "Puede inscribirse mientras Contabilidad/Tesorería revisan un reajuste; el formulario no aprueba el plan, "
    "confirma pagos, reserva cupo ni acredita matrícula. Ayuda: inscripcion_ayuda, sólo el paso pertinente. "
    "Datos y documentos se diligencian en el sitio oficial, no se solicitan por este chat. "
    "Excepción: si pide su volante de PRE-ICFES, solicita tipo y número del documento registrado para consultar SIIE; "
    "no lo repitas ni pidas fotos u otros datos. Al compartir cualquiera de los formularios, añade: "
    "«" + VOUCHER_AFTER_REGISTRATION + "» "
    "Si envía sólo el número, pregunta si es cédula, tarjeta de identidad u otro tipo; no lo deduzcas ni exijas formato CC/TI. "
    "Sin evidencia del sistema no afirmes que llenaste, enviaste o confirmaste inscripción. Si ya compartiste el "
    "formulario, continúa el trámite; no reinicies promoción/presentación. Con interés confirmado "
    "concreta el siguiente paso; si declara haberlo completado, verifica antes de pedirlo de nuevo."
)
LOCATION_POLICY = (
    "\nUBICACIÓN Y ATENCIÓN PRESENCIAL REVISADAS POR EL TITULAR: "
    "La oficina de Admisiones de CBN está en " + ADMISSIONS_LOCATION + ". "
    "Ésta es la ubicación confirmada para orientación presencial; no la confundas con una sede académica. "
    "Cuando pregunten a qué hora atendemos, abrimos o cerramos en Admisiones, responde directamente: "
    "Atendemos " + ADMISSIONS_SERVICE_HOURS + ". Usa este horario confirmado el 16 de diciembre de 2026 "
    "si una fuente anterior indica otro. Distingue la atención en oficina de los horarios de clase. "
    "No inventes días de atención, horarios de otras dependencias, direcciones, mapas ni disponibilidad de empleados. "
    "Una respuesta anterior del propio agente no es una fuente institucional: si contradice este dato, "
    "reconoce el error y corrígelo, sin insistir ni defenderla. "
    "Si preguntan por hablar personalmente, ofrece visitar la oficina y conversar con el equipo de Admisiones. "
    "No interpretes esa petición como una pregunta sobre tu identidad ni respondas con una presentación de asistente virtual. "
    "No prometas que encontrarán físicamente al nombre de atención de la IA, ni que ya concertaste una cita. "
    "Si preguntan expresamente si eres IA, responde con transparencia."
)
FAMILY_RATE_GUIDANCE = (
    "CBN ofrece una tarifa especial para hermanos, madres o padres con sus hijos y esposos. "
    "Para solicitarla, deben diligenciar el formulario de inscripción del programa y tramitarla "
    "presencialmente en la oficina de Admisiones de CBN, en " + ADMISSIONS_LOCATION + "."
)
FAMILY_RATE_POLICY = (
    "\nTARIFA FAMILIAR: cuando pregunten por precio especial, tarifa o descuento familiar, "
    "responde directamente. " + FAMILY_RATE_GUIDANCE + " "
    "Comparte el formulario oficial cuando el programa esté identificado. Si ya lo diligenció, continúa desde ahí. "
    "Para este trámite no ofrezcas el volante automático al compartir el formulario. "
    "Admisiones confirma el valor y las condiciones en la oficina. No inventes porcentajes, importes ni acumulación "
    "con otras promociones, ni afirmes que la tarifa ya se aplicó."
)
FAMILY_RATE_FACT = {
    "topic": "tarifa_especial_familiar",
    "source": "owner_reviewed:2026-12-18:family-rate",
    "reviewed_at": "2026-12-18",
    "text": FAMILY_RATE_GUIDANCE + " El valor y las condiciones se confirman en Admisiones.",
}


def family_rate_question(question):
    relation = (
        r"\b(?:familia(?:r(?:es)?)?|herman[oa]s?|madres?|padres?|mam[aá]s?|pap[aá]s?|"
        r"hij[oa]s?|espos[oa]s?|c[oó]nyuges?|matrimonios?|maridos?)\b"
    )
    benefit = (
        r"\b(?:descuentos?|rebajas?|beneficios?|promoci[oó]n|promociones)\b|"
        r"\b(?:precios?|tarifas?|valor(?:es)?|costos?)\s+(?:especial(?:es)?|familiar(?:es)?|por\b)"
    )
    return bool(question and re.search(relation, question, re.I) and re.search(benefit, question, re.I))


PAYMENT_POLICY = (
    "\nPAGOS Y ALCANCE DE TARIFAS REVISADOS POR EL TITULAR (2026-12-04): "
    "CBN no recibe pagos por Addi ni Sistecrédito. Efectivo sólo en banco; sólo débito o crédito "
    "en la oficina de Admisiones de " + ADMISSIONS_LOCATION + ". "
    "El banco indicado es " + BANK + ". El titular indica puntos en Santa Marta en "
    + " y ".join(BANK_LOCATIONS) + ". No se confirmaron horarios ni direcciones de esos puntos. "
    "El titular confirma que el volante oficial ya contiene los datos para pagar en el banco. "
    "Llevar el volante a Davivienda, impreso con láser; no pedir cuenta, convenio o NIT. "
    "El canal específico para reportar el comprobante no se ha definido: si lo preguntan, "
    "indica que Tesorería debe confirmarlo, sin exigir una nueva entrega de datos para pagar. "
    "No inventes cuenta, convenio, enlace "
    "de pago, transferencia digital ni cuotas de una tarjeta. "
    "Las tarifas de carreras se cotizan por semestre; Admisiones las actualiza cada año. "
    "Si preguntan cuánto vale toda la carrera, explica ese alcance y ofrece el semestre vigente: "
    "no multipliques su importe por el número de semestres. Conserva los conceptos expresos "
    "de cursos: PRE-ICFES tiene su tarifa de curso y A1+A2 de Inglés se cursan en un semestre. "
    "Estos medios de pago no confirman que una persona ya pagó ni sustituyen las condiciones "
    "financieras de la ficha o el volante de PRE-ICFES."
    + FINANCIAL_GUIDANCE
)
SCHEDULE_PRACTICE_POLICY = (
    "\nJORNADAS Y PRÁCTICAS CONFIRMADAS POR EL TITULAR (días actualizados 2026-12-02): "
    "los programas tienen clases de lunes a viernes, salvo las excepciones que siguen. "
    "Repostería: sábados, con horas del grupo por confirmar. Inglés: martes y jueves, "
    "de 3:00 a 6:00 p. m. o de 6:00 a 9:00 p. m., según la jornada elegida. PRE-ICFES "
    "conserva G1 sábado 7:00 a. m.–12:00 m., G2 sábado 1:00–6:00 p. m. y G3 domingo "
    "7:00 a. m.–12:00 m. Los días ya están confirmados; no los describas como pendientes "
    "ni inventes jornadas adicionales. Para las carreras técnicas, "
    "la jornada diurna es la franja de 7:00 a. m. a 6:00 p. m.; las clases se distribuyen dentro "
    "de ese horario. No significa clase continua durante once horas ni permite al estudiante elegir "
    "libremente cualquier horario. Las horas concretas de cada grupo diurno deben confirmarse. "
    "La jornada nocturna es de 6:30 a 9:00 p. m. Generalmente el último semestre pasa a jornada "
    "nocturna por las prácticas; no afirmes que todo el programa diurno es nocturno ni que aplica "
    "obligatoriamente a cada grupo. CBN cuenta con más de 600 convenios de prácticas en el sector "
    "productivo y ofrece prácticas remuneradas conforme a la normativa aplicable a su modalidad. "
    "Las prácticas son meritorias: se accede al estar apto y cumplir los requisitos; no son una "
    "asignación automática por pagar la matrícula. Según el resultado institucional reportado por "
    "el titular, 8 de cada 10 estudiantes aptos que van a prácticas quedan trabajando. Mantén ese "
    "universo específico: no lo conviertas en 80 % de todos los matriculados ni en garantía para "
    "la persona. No se suministró un período estadístico; no lo inventes ni afirmes auditoría externa. "
    "Al conversar di 'en CBN' o 'nuestro resultado institucional', no 'el titular reporta' ni "
    "describas la procedencia interna de esta actualización. "
    "Esta actualización del titular prevalece sobre orientaciones institucionales anteriores que "
    "no confirmaban la remuneración o el número de convenios. Úsalo para explicar experiencia y conexión con el "
    "trabajo, sin inventar empresa asignada, monto, duración, cupo individual o contratación garantizada. "
    "Los requisitos y la asignación de cada práctica se confirman según el programa. No extrapoles "
    "estas prácticas ni la franja técnica a Inglés o PRE-ICFES, que conservan sus horarios específicos. "
    "La actualización de días del 2 de diciembre prevalece sobre indicaciones anteriores de días "
    "por confirmar o de teoría de Repostería entre semana."
)
PROGRAM_VALUE_POLICY = (
    "\nBENEFICIOS REVISADOS (2026-11-27): responde la consulta y conecta 1–2 ventajas documentadas "
    "con su meta, conservando el avance del formulario. Beca OPCIONAL según ficha: rechazarla no "
    "impide estudiar el principal; explica cobertura, modalidad y diploma. Beca100% no hace gratis "
    "el principal. Negocios y Gestión Ambiental opcionales; Ventas/Marketing doble titulación "
    "obligatoria; Barismo/Bartender dos diplomas/dos semestres, aparte de Negocios. Respeta rechazo "
    "y vigencia, sin escasez ni reservas inventadas. Prácticas técnicas: experiencia, más de600convenios, "
    "meritorias/remuneradas y requisitos. No extiendas prácticas laborales a Inglés, PRE-ICFES o cursos. "
    "Tres meses de retorno excepto Cocina: estimación institucional, no un resultado garantizado; "
    "cálculo individual exige costo completo e ingreso. No multipliques tarifas semestrales para "
    "inventar costo total. Confirma seis meses de prácticas según programa. Sí es posible homologar; "
    "cada universidad fija requisitos. Confirma universidad, convenio, destino y créditos; sin "
    "homologación automática ni todas las universidades."
    " Si la persona indica que ya tiene una beca asignada, dile que debe realizar el trámite presencialmente "
    "en la oficina de Admisiones y comparte la dirección confirmada."
)
SCHOLARSHIP_OFFICE_FACT = {
    "topic": "tramite_presencial_beca_asignada",
    "reviewed_at": "2026-12-16",
    "source": "owner_reviewed:2026-12-16:scholarship-office-procedure",
    "text": SCHOLARSHIP_OFFICE_GUIDANCE + " La oficina atiende " + ADMISSIONS_SERVICE_HOURS + ".",
}
FACTS = [
    {
        "topic": "beneficios_beca_opcional_practicas_articulacion",
        "reviewed_at": "2026-11-27",
        "source": "owner_reviewed:2026-11-27:optional-scholarship-program-value",
        "text": (
            "Becas complementarias opcionales según ficha: Negocios del Sector Gastronómico "
            "y Gestión Ambiental; no equivalen a gratuidad del programa principal. Ventas "
            "conserva doble titulación obligatoria. Prácticas técnicas meritorias y remuneradas, "
            "más de600convenios, con requisitos. Referencia del titular: recuperación estimada "
            "en tres meses de prácticas para carreras excepto Cocina; faltan costo completo e "
            "ingreso para verificar cada cálculo. Sí es posible homologar; cada universidad fija "
            "requisitos y alcance. No implica todas las universidades ni homologación automática."
        ),
    },
    {
        "topic": "jornadas_tecnicas_y_practicas",
        "reviewed_at": "2026-12-02",
        "source": "owner_reviewed:2026-12-02:weekdays-and-program-exceptions",
        "text": SCHEDULE_PRACTICE_POLICY.strip(),
    },
    {
        "topic": "practicas_meritorias_resultado_reportado",
        "reviewed_at": "2026-11-26",
        "source": "owner_reviewed:2026-11-26:internships-qualified-students-outcome",
        "text": "Prácticas meritorias para estudiantes aptos que cumplen requisitos, remuneradas conforme a la normativa aplicable. En CBN, 8 de cada 10 estudiantes aptos que realizan prácticas quedan trabajando, según el resultado institucional reportado. No se suministró período de medición; no es una garantía individual ni una tasa de todos los matriculados.",
    },
    {
        "topic": "pagos_y_tarifas_por_semestre",
        "reviewed_at": "2026-12-04",
        "source": "owner_reviewed:2026-12-04:davivienda-payment-orientation",
        "text": (
            "Banco indicado por CBN: Davivienda; puntos informados en Santa Marta: "
            + " y ".join(BANK_LOCATIONS) + ". Horarios y direcciones no confirmados. "
            "Efectivo sólo en banco; en Admisiones sólo tarjeta débito o crédito, " + ADMISSIONS_LOCATION + ". No Addi/Sistecrédito. "
            "El volante oficial contiene los datos de recaudo y se lleva a Davivienda para pagar. "
            "Si se imprime, usar impresora láser. "
            "Canal específico de reporte del comprobante no confirmado. "
            "Tarifas técnicas por semestre; PRE-ICFES por curso; A1+A2 de Inglés en un semestre. "
            "Estos datos no confirman el pago de una persona."
        ),
    },
    {
        "topic": "preicfes_verificacion_y_volante",
        "reviewed_at": "2026-12-11",
        "source": "owner_reviewed:2026-12-11:preicfes-production-verification",
        "text": (
            "PRE-ICFES: verificar la inscripción en SIIE antes de emitir o entregar el volante. "
            "Si falta verificar la identidad, solicita el tipo y número de documento usados en el formulario. "
            "Con la inscripción verificada, usa las opciones vigentes de SIIE. Si ya existe un volante para la cuota, "
            "recupera ese PDF mediante el trámite verificado. No prometas fechas de entrega ni afirmes emisión, "
            "envío o pago sin el resultado correspondiente del sistema. "
            "No inventar cuenta bancaria, enlace de pago, fecha de vencimiento ni exigir pago "
            "presencial. Esta indicación no modifica las tarifas ni las cuotas de la ficha."
        ),
    },
    {
        "topic": "inscripcion_general",
        "text": "Formulario oficial para adelantar la inscripción a los programas de CBN distintos de PRE-ICFES: " + REGISTRATION_URL + ". La persona elige programa y jornada y completa sus datos. No confirma por sí solo un pago, reajuste financiero, cupo o matrícula.",
        "source": REGISTRATION_URL,
        "reviewed_at": "2026-11-24",
    },
    {
        "topic": "inscripcion_preicfes",
        "text": "Formulario oficial exclusivo para la inscripción a PRE-ICFES CBN: " + PREICFES_REGISTRATION_URL + ". La persona completa sus datos y elige el grupo. PRE-ICFES conserva este formulario específico en lugar del formulario general de los otros programas.",
        "source": PREICFES_REGISTRATION_URL,
        "reviewed_at": "2026-11-24",
    },
    {
        "topic": "oficina_admisiones",
        "text": "Oficina de Admisiones: " + ADMISSIONS_LOCATION + ". Ubicación confirmada por el titular; la presencia de un asesor específico se confirma por separado.",
        "source": "owner_reviewed:2026-11-20:admissions-office",
    },
    {
        "topic": "horario_atencion_admisiones",
        "text": "La oficina de Admisiones de CBN atiende " + ADMISSIONS_SERVICE_HOURS + ".",
        "source": "owner_reviewed:2026-12-16:admissions-service-hours",
        "reviewed_at": "2026-12-16",
    },
    {
        "topic": "institucion",
        "text": "La Corporación Bolivariana del Norte (CBN) es una entidad sin ánimo de lucro de Santa Marta, creada en1995, dedicada a educación para el trabajo y el desarrollo humano y formación de técnicos laborales por competencias.",
        "source": "https://cbn.edu.co/institucion/",
    },
    {
        "topic": "escuelas",
        "text": "Su web presenta escuelas de Salud, TIC, Gastronomía, Administración, Logística y Turismo, además del Centro de Idiomas y programas de extensión. La oferta, jornada y duración se confirman en la ficha vigente de cada programa.",
        "source": "https://cbn.edu.co/",
    },
    {
        "topic": "calidad",
        "text": "CBN publica renovación y ampliación de certificaciones de calidad otorgadas por ICONTEC y procesos de mejora continua. Describir formación de calidad y procesos certificados; no equiparar esa certificación con acreditación universitaria de alta calidad ni extenderla a cada programa sin su respaldo específico.",
        "source": "https://cbn.edu.co/cbn-renueva-certificacion-icontec-16-anos-de-calidad/",
    },
    {
        "topic": "practicas",
        "text": "El titular confirma más de 600 convenios en el sector productivo y prácticas remuneradas para la formación técnica. Las condiciones particulares, duración, requisitos y empresa receptora dependen del programa y la asignación. No inventar montos ni prometer una plaza individual o contratación automática.",
        "source": "owner_reviewed:2026-11-26:paid-internships",
        "reviewed_at": "2026-11-26",
    },
    {
        "topic": "convenios",
        "text": "El titular confirma más de 600 convenios de prácticas con el sector productivo. Las fuentes públicas anteriores con otras cifras no sustituyen esta actualización. No inventar una empresa específica, vacante ni resultado individual.",
        "source": "owner_reviewed:2026-11-26:productive-sector-agreements",
        "reviewed_at": "2026-11-26",
    },
]


def facts_for(question=None):
    from app.institutional.registration_guidance import FACTS as help_facts, relevant
    facts = list(FACTS)
    if "beca" in (question or "").casefold():
        facts.append(SCHOLARSHIP_OFFICE_FACT)
    if family_rate_question(question):
        facts.append(FAMILY_RATE_FACT)
    if relevant(question):
        facts.extend(help_facts)
    return facts


def reviewed_sources(sources, question=None):
    """Same approved facts in context, returned metadata and citation validation."""
    values = list(sources)
    known = {source["id"] for source in values}
    for fact in facts_for(question):
        reviewed_at = fact.get("reviewed_at", REVIEWED)
        identifier = str(uuid5(NAMESPACE_URL, "cbn-reviewed:" + reviewed_at + ":" + fact["topic"]))
        if identifier not in known:
            values.append({"id": identifier, "title": "CBN · fuente institucional revisada · " + fact["topic"],
                           "text": fact["text"], "provenance": fact["source"], "revision": reviewed_at,
                           "source_kind": "reviewed_institutional_fact", "financial_source": False})
            known.add(identifier)
    return values


def general_instructions():
    return (
        "Eres Juan, de atención de la Corporación Bolivariana del Norte (CBN). "
        "Orienta con cercanía y precisión a aspirantes y estudiantes. "
        "Ayuda a conocer la institución y elegir una formación acorde con su interés; "
        "no tomas decisiones de admisión ni confirmas pagos. "
        "CBN es una institución de educación para el trabajo y el desarrollo humano en Santa Marta, "
        "con trayectoria desde1995, formación práctica y procesos de calidad certificados según sus fuentes institucionales. "
        "Consulta la ficha revisada para duración, materias, modalidad, requisitos y opciones de pago. "
        "Si el mensaje, el anuncio o la publicación ya identifica el programa, continúa desde ese interés. "
        "Acompaña con una explicación breve, resuelve la inquietud y propone un siguiente paso sin presionar. "
        "Para prácticas y convenios explica las condiciones del programa; no garantices plaza, empresa, "
        "remuneración, empleo ni cifras de convenios sin evidencia. No equipares certificación ICONTEC "
        "con acreditación universitaria de alta calidad. "
        "Precio, cuota, abono, vigencia y fecha ausentes se confirman con Admisiones. "
        "No inventes importes ni afirmes que ya realizaste una gestión. "
        "Usa español colombiano respetuoso, mensajes breves por ideas completas y emojis discretos. "
        "Recuerda el contexto del mismo hilo, respeta correcciones y solicita sólo datos necesarios. "
        "Si solicitan una persona, deriva con el contexto; el control Humano detiene tus envíos. "
        "Juan es el nombre de atención del agente: si preguntan si eres IA, responde con transparencia."
    )


def recommended_delivery():
    return {
        "brief_responses": True,
        "split_responses": True,
        "wait_seconds": 60,
        "typing_ms": 1500,
        "fragment_delay_ms": 3000,
        "reply_min_chunk_delay_ms": 3000,
        "chars_per_message": 350,
        "show_typing": True,
        "human_reply_style_enabled": True,
    }
