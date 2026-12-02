# Rinova · Reensayo PRE-ICFES en Test

Desplegar el backend de Rinova con los cambios del webhook y de `PagoEstado`. Repetir las lecturas cuando SIIE Test exponga la versión comercial `20261202-r5`.

## Configurar

- `SIIE_BASE_URL=https://siieplus.online/SIIEWebPlusTest/`.
- `SIIE_API_TOKEN` con la clave original vigente de Rinova. Enviar esa clave en `X-API-Key` al consultar el CRM.
- Para el webhook, configurar `SIIE_WEBHOOK_AUTH_MODE=shared_token` y `SIIE_WEBHOOK_TOKEN` con el token acordado. El receptor valida `Authorization: Bearer`.
- En finanzas, usar los cuatro IDs de la inscripción y su `bindingId`, `conversationId` y `channelAccountId` vigentes en Test. Para `PagoEstado`, agregar el `orderId` de esa misma orden.

## Quitar

- En modo `shared_token`, retirar la comparación de `occurred_at` con el reloj de Rinova y el requisito de `X-SIIE-Timestamp` y `X-SIIE-Signature`. Validar que `occurred_at` tenga zona horaria. Conservar la deduplicación por `event_id` y el orden por `sequence`.
- Retirar el aviso de configuración incompleta cuando `canAssign=false`, `requiresConfiguration=false` y `reason=existing_assignment_requires_review`. Mostrar que el plan ya está asignado y requiere revisión.

## Agregar

En `PagoEstado`, aceptar exactamente estos valores de `data.verificationBasis`.

- `verified_non_void_receipt_details_with_unique_installment_and_voucher_link`
- `verified_non_void_receipt_with_exact_payment_option_and_date`
- `verified_non_void_receipts_with_exact_voucher_and_deposit_reference` (compatibilidad histórica)

Validar el `orderId` consultado, `currency=COP` y `state` entre `pending`, `partial`, `paid` y `requires_review`. `paymentConfirmed` debe ser un booleano y vale `true` únicamente para `paid`.

## Verificar por HTTPS

| GET relativo a `SIIE_BASE_URL` | Resultado esperado |
|---|---|
| `Api/CRM/v1/Commercial/Offer.aspx?offer_id=1211-n1` | G1 cotizable, con requisitos oficiales y condiciones del plan `783`. Mantener bloqueadas las ofertas que sigan parciales. |
| `Api/CRM/v1/CatalogosInscripcion.aspx` | Valores oficiales `10°`, `11°` y `UNIÓN LIBRE`. |
| `PreIcfes/Api/Inscripcion.ashx` | G2, oferta `1212`, sábado de 1:00 a 6:00 p. m. |
| `Api/CRM/v1/PreIcfes/Plan.aspx` | El aviso distingue un plan ya asignado de una configuración incompleta. |
| `Api/CRM/v1/PreIcfes/PagoEstado.aspx` | HTTP 200 aceptado por Rinova al consultar la orden original del piloto. |

Usar la misma inscripción y la misma orden del piloto. Este reensayo se hace con consultas GET, con la pasarela desactivada.
