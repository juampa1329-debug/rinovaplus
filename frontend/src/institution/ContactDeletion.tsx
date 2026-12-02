import { useState } from "react";
import { Button, Notice } from "../shared/ui";
import { useInstitution, useIntent, useTask } from "./api";
import { useResource } from "./Settings";

type Review = {
  review: string;
  name: string;
  conversations: number;
  channels: number;
  number_reusable: boolean;
  no_contact: boolean;
};

export function ContactDeletion({
  id,
  disabled,
  deleted,
}: {
  id: string;
  disabled: boolean;
  deleted: () => void;
}) {
  const { session, call } = useInstitution();
  const intent = useIntent(),
    task = useTask();
  const [review, setReview] = useState<Review | null>(null);
  const [confirmed, setConfirmed] = useState(false);
  if (!["owner", "admin"].includes(session.user.role)) return null;
  return (
    <details>
      <summary>Eliminar contacto</summary>
      <p>
        Lo retira del CRM y del Inbox y cancela los envíos que no han comenzado.
        El historial y los volantes anteriores quedan en una papelera
        recuperable. Si el número queda liberado, el próximo mensaje abrirá una
        atención nueva.
      </p>
      <p>
        Se solicitará la contraseña de tu cuenta administradora después de
        revisar el contacto.
      </p>
      {disabled && <p>Guarda o descarta primero los cambios de esta ficha.</p>}
      <Button
        variant="quiet"
        disabled={disabled || task.busy}
        onClick={() =>
          void task.run(async () => {
            setConfirmed(false);
            const result = await call<Review>(
              `workspace/clients/${id}/deletion-review`,
              "POST",
              {},
            );
            setReview(result);
          })
        }
      >
        Revisar eliminación
      </Button>
      {review && (
        <section aria-label="Confirmar eliminación del contacto">
          <p>
            <strong>{review.name}</strong>: {review.conversations}{" "}
            conversaciones y {review.channels} identidades de canal.
          </p>
          {review.no_contact && (
            <Notice>
              Esta persona pidió No contactar. Su número seguirá bloqueado y no
              se liberará para campañas ni para crear otra atención.
            </Notice>
          )}
          <label>
            <input
              type="checkbox"
              checked={confirmed}
              onChange={(e) => setConfirmed(e.target.checked)}
            />
            Confirmo que quiero eliminar este contacto y conservar el historial
            en la papelera.
          </label>
          <div className="institution-actions">
            <Button
              disabled={!confirmed || disabled || task.busy}
              onClick={() =>
                void task.run(async () => {
                  const body = { review: review.review, confirmed: true };
                  await call(`workspace/clients/${id}/delete`, "POST", {
                    ...body,
                    operationId: intent.get({ id, ...body }),
                  });
                  intent.clear();
                  setReview(null);
                  deleted();
                })
              }
            >
              Eliminar con confirmación del administrador
            </Button>
            <Button
              variant="quiet"
              disabled={task.busy}
              onClick={() => {
                setReview(null);
                setConfirmed(false);
              }}
            >
              Cancelar
            </Button>
          </div>
        </section>
      )}
      {task.notices}
    </details>
  );
}

export function DeletedContacts({ changed }: { changed: () => void }) {
  const { session } = useInstitution();
  const [opened, setOpened] = useState(false);
  if (!["owner", "admin"].includes(session.user.role)) return null;
  return (
    <details
      className="panel"
      onToggle={(e) => setOpened(e.currentTarget.open)}
    >
      <summary>Papelera de contactos</summary>
      {opened && <Trash changed={changed} />}
    </details>
  );
}

function Trash({ changed }: { changed: () => void }) {
  const [offset, setOffset] = useState(0);
  const data = useResource<{
    items: {
      id: string;
      revision: number;
      name: string;
      number_reusable: boolean;
    }[];
    has_more: boolean;
  }>(`workspace/deleted-contacts?offset=${offset}`);
  const { call } = useInstitution();
  const task = useTask(),
    intent = useIntent();
  return (
    <>
      <p>
        Restaurar conserva las conversaciones cerradas y en Humano. No reactiva
        campañas ni permisos financieros. Si el número ya tiene un contacto
        nuevo, no se mezclarán sus historiales.
      </p>
      <Button
        variant="quiet"
        disabled={task.busy}
        onClick={() => void data.reload()}
      >
        Actualizar papelera
      </Button>
      {data.error && <Notice error>{data.error}</Notice>}
      {data.value?.items.map((item) => (
        <div className="institution-actions" key={item.id}>
          <span>
            {item.name}
            {!item.number_reusable ? " · No contactar conservado" : ""}
          </span>
          <Button
            variant="quiet"
            disabled={task.busy}
            onClick={() =>
              void task.run(async () => {
                const body = { revision: item.revision, confirmed: true };
                await call(`workspace/clients/${item.id}/restore`, "POST", {
                  ...body,
                  operationId: intent.get({ id: item.id, ...body }),
                });
                intent.clear();
                await data.reload();
                changed();
              }, "Contacto restaurado; la atención permanece en Humano.")
            }
          >
            Restaurar {item.name}
          </Button>
        </div>
      ))}
      {data.value && data.value.items.length === 0 && (
        <p>No hay contactos eliminados en esta página.</p>
      )}
      <div className="institution-actions">
        <Button
          variant="quiet"
          disabled={!offset || task.busy}
          onClick={() => setOffset(Math.max(0, offset - 25))}
        >
          Anterior
        </Button>
        <span>Página {offset / 25 + 1}</span>
        <Button
          variant="quiet"
          disabled={!data.value?.has_more || task.busy}
          onClick={() => setOffset(offset + 25)}
        >
          Siguiente
        </Button>
      </div>
      {task.notices}
    </>
  );
}
