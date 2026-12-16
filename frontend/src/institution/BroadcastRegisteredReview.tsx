import { useState } from "react";
import { Button, Notice } from "../shared/ui";
import { useInstitution } from "./api";

type Item = { contact_id: string; name: string; reason: string };
const reasons: Record<string, string> = {
  route_registered: "Ruta registrada para este aviso",
  human_control: "Conversación en atención humana; se conserva su control",
  conversation_closed: "Conversación cerrada",
  prospect_revoked_consent_review_required:
    "Solicitud de baja o autorización revocada en una de sus cuentas",
  prospect_phone_identity_conflict: "El teléfono corresponde a otra ficha",
  registered_notice_phone_source_review:
    "No se pudo verificar un único teléfono del Excel en la ficha",
  registered_notice_source_required:
    "La ficha no cumple el grupo inscrito verificado",
  registered_notice_payment_review_or_enrolled:
    "Pago informado o matrícula registrada; revisar antes de contactar",
  registered_notice_internal_test: "Ficha identificada como prueba interna",
  registered_notice_prior_effect:
    "Este aviso ya tiene un envío aceptado o pendiente de aclaración",
  no_contact: "Solicitud de no contactar",
  registered_notice_canonical_review: "Ficha principal pendiente de revisión",
};

export function BroadcastRegisteredReview({ campaign }: { campaign: string }) {
  const { call } = useInstitution();
  const [items, setItems] = useState<Item[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  return (
    <details>
      <summary>Revisión de habilitación del aviso de volante</summary>
      <p>
        Consulta el resultado registrado de la habilitación. No renueva
        autorizaciones ni envía mensajes.
      </p>
      <Button
        variant="secondary"
        disabled={busy}
        onClick={() => {
          setBusy(true);
          setError("");
          void call<{ items: Item[] }>(
            `broadcasts/${campaign}/registered-setup-history`,
          )
            .then((result) => setItems(result.items))
            .catch(() =>
              setError("No se pudo consultar la habilitación registrada."),
            )
            .finally(() => setBusy(false));
        }}
      >
        Consultar habilitación registrada
      </Button>
      {error && <Notice>{error}</Notice>}
      {items && (
        <div style={{ maxHeight: "24rem", overflowY: "auto" }}>
          <p>{items.length} fichas con resultado registrado.</p>
          <table>
            <thead>
              <tr>
                <th>Contacto</th>
                <th>Resultado</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.contact_id}>
                  <td>{item.name}</td>
                  <td>
                    {reasons[item.reason] || "Requiere revisión individual"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </details>
  );
}
