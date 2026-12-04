export type AgentAttention = {
  id: string;
  name: string;
  school: string;
  source: "manual" | "last_execution";
  at?: string | null;
};
export type AgentOption = {
  id: string;
  name: string;
  school: string;
  state: string;
};

export function schoolKey(school: string) {
  const name = school
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase();
  return (
    [
      "turismo",
      "gastronom",
      "logistica",
      "administracion",
      "salud",
      "idiomas",
      "educacion",
      "tic",
      "preparacion",
    ].find((key) => name.includes(key)) || "general"
  );
}

export function InboxAgent({
  agent,
  human,
}: {
  agent?: AgentAttention;
  human: boolean;
}) {
  const label = agent
    ? `${human ? "Atención humana. " : ""}${agent.source === "manual" ? "Agente asignado" : "Último agente que respondió"}: ${agent.name}${agent.school ? ` · ${agent.school}` : ""}`
    : human
      ? "Atención humana · sin agente IA registrado"
      : "Sin agente IA registrado todavía";
  return (
    <span
      className="inbox-agent-indicator"
      data-school={schoolKey(agent?.school || "")}
      title={label}
      role="img"
      aria-label={label}
    >
      <i aria-hidden="true" />
      <span className="inbox-agent-tooltip" aria-hidden="true">
        {label}
      </span>
    </span>
  );
}
