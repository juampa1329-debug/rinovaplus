import { lazy, useCallback, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import type { ComponentType } from "react";
import { Button, Field, Notice, PageHeading, SelectField } from "../shared/ui";
import { useTheme } from "../shared/theme";
import { RuntimeContext, featureNames } from "../shared/runtimeCapabilities";
import type { UiCapabilities } from "../shared/runtimeCapabilities";
import { WorkspaceSessionProvider } from "../shared/workspaceSession";
import { InboxSessionProvider } from "../shared/inboxSession";
import { bindInstitutionSession } from "../shared/institutionSession";
import { useClients } from "../modules/clients/hooks/useClients";
import { Clients } from "../modules/clients/pages/Clients";
import { useCrmConfiguration } from "../modules/crm-configuration/hooks/useCrmConfiguration";
import { CrmConfiguration } from "../modules/crm-configuration/pages/CrmConfiguration";
import { Inbox } from "../modules/inbox/pages/Inbox";
import { InstitutionNavigation } from "./InstitutionNavigation";
import { send, SessionBoundary, useInstitution, useTask } from "./api";
import type { Contract, Session } from "./api";
import {
  ProviderKeys,
  ResourceState,
  SettingPage,
  useResource,
} from "./Settings";
import { Audit, Profile, Roles, Security, Users } from "./Access";
import { Channels, ChannelWebhooks, Webhooks } from "./Channels";
const Comments = lazy(() => import("./Comments").then(module => ({ default: module.Comments })));
import { CommentNotifications } from "./CommentNotifications";
import { ChannelRuntime } from "./ChannelOperations";
import { allowNavigation } from "./drafts";
const AgentsWorkspace = lazy(() => import("./AgentsWorkspace").then(module => ({ default: module.AgentsWorkspace })));
const AcademicPrograms = lazy(() => import("./AcademicPrograms").then(module => ({ default: module.AcademicPrograms })));
import { KnowledgeWorkspace } from "./KnowledgeWorkspace";
const CampaignWorkspace = lazy(() => import("./CampaignWorkspace").then(module => ({ default: module.CampaignWorkspace })));
const AdsWorkspace = lazy(() => import("./AdsWorkspace").then(module => ({ default: module.AdsWorkspace })));
const LearningWorkspace = lazy(() => import("./LearningWorkspace").then(module => ({ default: module.LearningWorkspace })));
const OperationsWorkspace = lazy(() => import("./OperationsWorkspace").then(module => ({ default: module.OperationsWorkspace })));
const DiagnosticsWorkspace = lazy(() => import("./DiagnosticsWorkspace").then(module => ({ default: module.DiagnosticsWorkspace })));
const EmailWorkspace = lazy(() => import("./EmailWorkspace").then(module => ({ default: module.EmailWorkspace })));
const EmailPreferences = lazy(() => import("./EmailWorkspace").then(module => ({ default: module.EmailPreferences })));
const VoiceWorkspace = lazy(() => import("./VoiceWorkspace").then(module => ({ default: module.VoiceWorkspace })));
const BroadcastWorkspace = lazy(() => import("./BroadcastWorkspace").then(module => ({ default: module.BroadcastWorkspace })));
import "./knowledge.css";
import { AssistantChat as AgentAssistantChat } from "../modules/ai/pages/AgentAssistantChat";
import { BrandMark } from "../shared/BrandMark";
import { Icon } from "../shared/Icon";
const Dashboard = lazy(() => import("./Dashboard").then(module => ({ default: module.Dashboard })));
const SiieWorkspace = lazy(() => import("./SiieWorkspace").then(module => ({ default: module.SiieWorkspace })));
import { AccessLayout } from "./AccessLayout";
import { DeferredPage } from "./DeferredPage";

const sections = [
  ["overview", "Dashboard"],
  ["admissions", "Admisiones"],
  ["academic", "Académico"],
  ["inbox", "Inbox"],
  ["clients", "CRM"],
  ["channels", "Canales"],
  ["comments", "Comentarios"],
  ["assistant", "Asistente"],
  ["agents", "Agentes"],
  ["knowledge", "Conocimiento"],
  ["memory", "Memoria colectiva"],
  ["broadcasts", "Mensajería masiva"],
  ["campaigns", "Campañas"],
  ["ads", "Publicidad"],
  ["intelligence", "Inteligencia"],
  ["settings", "Ajustes"],
];
const settingsTabs = [
  ["institution", "Institución", "settings.institution.read"],
  ["profile", "Mi perfil", "self"],
  ["ai", "Inteligencia artificial", "settings.ai.read"],
  ["models", "APIs y modelos", "settings.providers.read"],
  ["voice", "Voces y audios", "settings.ai.read"],
  ["channels", "Canales", "settings.channels.read"],
  ["webhooks", "Webhooks", "settings.webhooks.read"],
  ["modules", "Módulos", "settings.modules.read"],
  ["budgets", "Límites técnicos", "settings.budgets.read"],
  ["users", "Usuarios", "users.read"],
  ["roles", "Roles y permisos", "roles.read"],
  ["security", "Seguridad y sesiones", "self"],
  ["audit", "Auditoría", "audit.read"],
  ["crm", "Configuración CRM", "settings.crm.read"],
  ["operations", "Operación", "users.manage"],
  ["diagnostics", "Diagnósticos", "users.manage"],
  ["notifications", "Correos y notificaciones", "users.manage"],
];
function route() {
  const [page, tab] = window.location.hash.replace(/^#\/?/, "").split("/");
  return {
    page: sections.some((row) => row[0] === page) ? page : "overview",
    tab: tab?.split("?")[0] || "profile",
  };
}
const navigate = (page: string, tab?: string) => {
  window.location.hash = `/${page}${tab ? `/${tab}` : ""}`;
};
const capabilities: UiCapabilities = {
  version: "cbn-ui-capabilities-v1",
  profile: "foundation",
  mode: "local_foundation",
  scope: "restored_rehearsal_only",
  modules: ["overview", "clients", "inbox", "settings"],
  features: Object.fromEntries(
    featureNames.map((name) => [name, false]),
  ) as UiCapabilities["features"],
};

function accessRequest() {
  const fragment = window.location.hash.slice(1);
  const path = window.location.pathname.replace(/\/$/, "");
  const token = new URLSearchParams(fragment.startsWith("token=") ? fragment : fragment.split("?")[1] ?? "").get("token") ?? "";
  return { token, requested: !!token || path === "/access/redeem" || fragment.split("?")[0] === "/access/redeem" };
}

export function InstitutionApp({
  core: CoreView = Core,
}: { core?: ComponentType<{ page: string; showComments?: boolean }> } = {}) {
  const [accessLink] = useState(accessRequest);
  const [session, setSession] = useState<Session | null>(null),
    [initialized, setInitialized] = useState<boolean | null>(null),
    [error, setError] = useState("");
  const expire = useCallback(() => {
    bindInstitutionSession("");
    setSession(null);
  }, []);
  useEffect(() => {
    let active = true;
    void send<{ initialized: boolean }>("auth/status")
      .then(async (status) => {
        if (!active) return;
        if (status.initialized && !accessLink.requested) {
          try {
            const current = await send<Session>("auth/me");
            if (active) setSession(current);
          } catch {
            /* Login is required when no cookie remains. */
          }
        }
        if (active) setInitialized(status.initialized);
      })
      .catch((failure: unknown) => {
        if (active)
          setError(
            failure instanceof Error
              ? failure.message
              : "No se pudo consultar el acceso.",
          );
      });
    return () => {
      active = false;
      bindInstitutionSession("");
    };
  }, [accessLink]);
  if (initialized === null)
    return (
      <AccessLayout>
        <h1 id="access-title">Acceso a RinovaPlus</h1>
        <ResourceState error={error} />
      </AccessLayout>
    );
  if (!session)
    return (
      <AccessScreen
        accessLink={accessLink}
        initialized={initialized}
        accepted={(value) => {
          navigate("overview");
          setInitialized(true);
          setSession(value);
        }}
      />
    );
  return (
    <SessionBoundary key={session.session_id} initial={session} expire={expire}>
      <WorkspaceSessionProvider>
        <InboxSessionProvider>
          <Shell core={CoreView} />
        </InboxSessionProvider>
      </WorkspaceSessionProvider>
    </SessionBoundary>
  );
}
function ProductBrand() {
  return (
    <>
      <BrandMark />
      <span>
        <strong>RinovaPlus</strong>
        <small>CRM inteligente de CBN</small>
      </span>
    </>
  );
}

function AccessScreen({
  accessLink,
  initialized,
  accepted,
}: {
  accessLink: { token: string; requested: boolean };
  initialized: boolean;
  accepted: (session: Session) => void;
}) {
  const task = useTask();
  const resetToken = accessLink.token;
  const [mode, setMode] = useState(accessLink.requested ? "redeem" : initialized ? "login" : "bootstrap"),
    [email, setEmail] = useState(""),
    [password, setPassword] = useState(""),
    [name, setName] = useState(""),
    [token, setToken] = useState(resetToken),
    [challenge, setChallenge] = useState(""),
    [code, setCode] = useState(""),
    [showPassword, setShowPassword] = useState(false);
  useEffect(() => {
    if (resetToken) window.history.replaceState(null, "", window.location.pathname + window.location.search + "#/access/redeem");
  }, [resetToken]);
  return (
    <AccessLayout>
      <h1 id="access-title">
        {challenge
          ? "Verifica tu identidad"
          : mode === "bootstrap"
            ? "Configura tu acceso"
            : mode === "recover"
              ? "Recupera tu acceso"
              : mode === "redeem"
              ? "Activa o recupera tu cuenta"
              : "Bienvenido de nuevo"}
      </h1>
      <p>
        {mode === "bootstrap"
          ? "Crea la primera cuenta de administración con el código privado de configuración."
          : mode === "redeem" ? "Crea tu contraseña personal para activar o recuperar el acceso. El enlace sólo puede usarse una vez y vence en una hora." : "Inicia sesión en tu espacio de trabajo."}
      </p>
      {task.notices}
      <form
        onSubmit={(event) => {
          event.preventDefault();
          void task.run(
            async () => {
              if (mode === "recover") {
                await send("auth/recover-email", "POST", { email });
                return;
              }
              if (mode === "redeem") {
                await send("auth/redeem", "POST", {
                  token,
                  new_password: password,
                  ...(code ? { code } : {}),
                });
                setToken("");
                setPassword("");
                setShowPassword(false);
                setCode("");
                window.history.replaceState(null, "", "/#/access");
                setMode("login");
                return;
              }
              const result = challenge
                ? await send<Session>("auth/verify", "POST", {
                    challenge_token: challenge,
                    code,
                  })
                : await send<
                    Session & {
                      mfa_required?: boolean;
                      challenge_token?: string;
                    }
                  >(
                    mode === "bootstrap" ? "auth/bootstrap" : "auth/login",
                    "POST",
                    {
                      email,
                      password,
                      ...(mode === "bootstrap"
                        ? { full_name: name, bootstrap_token: token }
                        : {}),
                    },
                  );
              if (
                "mfa_required" in result &&
                result.mfa_required &&
                "challenge_token" in result
              ) {
                setChallenge(String(result.challenge_token));
                setPassword("");
                setShowPassword(false);
                setCode("");
              } else {
                setPassword("");
                setShowPassword(false);
                setToken("");
                setCode("");
                accepted(result);
              }
            },
            mode === "recover"
              ? "Si la cuenta está habilitada y tiene correo configurado, recibirás las instrucciones de recuperación."
              : mode === "redeem"
              ? "Contraseña guardada. Ya puedes iniciar sesión."
              : "Acceso verificado.",
          );
        }}
      >
        <fieldset disabled={task.busy}>
          {challenge ? (
            <Field
              id="login-code"
              label="Código del autenticador o de recuperación"
              autoComplete="one-time-code"
              required
              autoFocus
              value={code}
              onChange={(event) => setCode(event.target.value)}
            />
          ) : (
            <>
              {mode !== "redeem" && (
                <Field
                  id="login-email"
                  label="Correo"
                  type="email"
                  autoComplete="username"
                  placeholder="nombre@institucion.edu.co"
                  required
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                />
              )}
              {mode === "bootstrap" && (
                <Field
                  id="login-name"
                  label="Nombre completo"
                  autoComplete="name"
                  maxLength={180}
                  required
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                />
              )}
              {!["login", "recover"].includes(mode) && (
                <Field
                  id="login-token"
                  label={
                    mode === "bootstrap"
                      ? "Código privado de configuración"
                      : "Código de activación o recuperación"
                  }
                  type="password"
                  autoComplete="off"
                  required
                  value={token}
                  onChange={(event) => setToken(event.target.value)}
                />
              )}
              {mode !== "recover" && <div className="access-password"><Field
                id="login-password"
                label={mode === "redeem" ? "Nueva contraseña" : "Contraseña"}
                type={showPassword ? "text" : "password"}
                autoComplete={
                  mode === "login" ? "current-password" : "new-password"
                }
                minLength={mode === "login" ? 1 : 15}
                maxLength={128}
                required
                value={password}
                hint={mode !== "login" ? "De 15 a 128 caracteres." : undefined}
                onChange={(event) => setPassword(event.target.value)}
              /><button
                className="access-password-toggle"
                type="button"
                aria-label={showPassword ? "Ocultar contraseña" : "Mostrar contraseña"}
                aria-pressed={showPassword}
                aria-controls="login-password"
                onClick={() => setShowPassword(!showPassword)}
              >
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" aria-hidden="true">
                  <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" />
                  <circle cx="12" cy="12" r="3" />
                  {showPassword && <path d="m3 3 18 18" />}
                </svg>
              </button></div>}
              {initialized && mode === "login" && <Button className="access-forgot" variant="quiet" onClick={() => { setPassword(""); setShowPassword(false); setMode("recover"); }}>Olvidé mi contraseña</Button>}
              {mode === "redeem" && (
                <Field
                  id="redeem-code"
                  label="Código del autenticador, si está activo"
                  autoComplete="one-time-code"
                  value={code}
                  onChange={(event) => setCode(event.target.value)}
                />
              )}
            </>
          )}
          <Button type="submit" className="access-submit">
            {task.busy
              ? "Comprobando…"
              : challenge
                ? "Verificar código"
                : mode === "bootstrap"
                  ? "Crear cuenta de administración"
                  : mode === "recover"
                    ? "Solicitar recuperación"
                    : mode === "redeem"
                    ? "Guardar contraseña"
                    : "Iniciar sesión"}
            {!task.busy && !challenge && mode === "login" && <span className="access-submit-plus" aria-hidden="true">+</span>}
          </Button>
        </fieldset>
      </form>
      {initialized && mode === "recover" && <Button variant="quiet" onClick={() => { setShowPassword(false); setMode("login"); }}>Volver al acceso</Button>}
      {initialized && mode !== "recover" && (
        <Button
          variant="quiet"
          className="access-redeem"
          onClick={() => {
            setChallenge("");
            setToken("");
            setPassword("");
            setShowPassword(false);
            setMode(mode === "redeem" ? "login" : "redeem");
          }}
        >
          {mode !== "redeem" && <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M15 3a6 6 0 0 0-5.5 8.4L2 19v3h4v-3h3v-3l2.6-2.5A6 6 0 1 0 15 3Z" /><circle cx="16" cy="7" r="1" /></svg>}
          <span>
          {mode === "redeem"
            ? "Volver al acceso"
            : "Tengo un código de activación o recuperación"}
          </span>
        </Button>
      )}
    </AccessLayout>
  );
}
function Shell({
  core: CoreView,
}: {
  core: ComponentType<{ page: string; showComments?: boolean }>;
}) {
  const { session, call, expire } = useInstitution(),
    runtime = useResource<{
      notification_operations?: boolean;
      channel_operations?: boolean;
      agent_operations?: boolean;
      knowledge_operations?: boolean;
      broadcast_operations?: boolean;
      campaign_operations?: boolean;
      ads_operations?: boolean;
      learning_operations?: boolean;
      institutional_operations?: boolean;
      modules: {
        id: string;
        enabled: boolean;
        implemented: boolean;
        operational: boolean;
      }[];
    }>("runtime"),
    contract = useResource<Contract>("contracts"),
    task = useTask(),
    theme = useTheme();
  const [location, setLocation] = useState(route),
    [menu, setMenu] = useState(false);
  const menuTrigger = useRef<HTMLButtonElement>(null);
  const closeMenu = useCallback(() => setMenu(false), []);
  const [collapsed, setCollapsed] = useState(() => {
    try { return localStorage.getItem("rinovaplus.sidebar.collapsed") === "true"; }
    catch { return false; }
  });
  const [tooltip, setTooltip] = useState<{ label: string; left: number; top: number } | null>(null);
  const showTooltip = (element: HTMLElement, label: string) => {
    if (!collapsed || !window.matchMedia("(min-width: 901px)").matches) return;
    const rect = element.getBoundingClientRect();
    setTooltip({ label, left: rect.right + 12, top: Math.min(rect.top + rect.height / 2, window.innerHeight - 24) });
  };
  const routeBeforeChange = useRef(location);
  useEffect(() => {
    const change = () => {
      if (!allowNavigation()) {
        const previous = routeBeforeChange.current;
        window.history.replaceState(
          null,
          "",
          `#/${previous.page}${previous.tab ? `/${previous.tab}` : ""}`,
        );
        return;
      }
      routeBeforeChange.current = route();
      setLocation(route());
      setMenu(false);
      setTooltip(null);
    };
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  const allowed = (action: string) =>
      action === "self" || session.actions.includes(action),
    currentTab = settingsTabs.find((row) => row[0] === location.tab),
    enabled = runtime.value?.modules.find(
      (row) =>
        row.id === (location.page === "comments" ? "inbox" : location.page),
    )?.enabled;
  const core =
    ["clients", "inbox"].includes(location.page) ||
    (location.page === "settings" && location.tab === "crm");
  return (
    <RuntimeContext.Provider
      value={{
        status: "ready",
        capabilities,
        reload: () => void runtime.reload(),
        actions: session.actions,
      }}
    >
      <div className="app-shell pilot-shell institution-shell" data-nav-collapsed={collapsed || undefined}>
        <InstitutionNavigation open={menu} close={closeMenu} trigger={menuTrigger}>
          <div className="institution-sidebar-heading">
          <a className="institution-brand" href="#/overview" aria-label="RinovaPlus, inicio" onClick={closeMenu}>
            <ProductBrand />
          </a>
          <Button className="institution-collapse" variant="quiet"
            aria-label={collapsed ? "Expandir menú" : "Plegar menú"}
            title={collapsed ? "Expandir menú" : "Plegar menú"}
            aria-expanded={!collapsed} aria-controls="institution-navigation"
            onClick={() => {
              const next = !collapsed;
              setCollapsed(next);
              setTooltip(null);
              try { localStorage.setItem("rinovaplus.sidebar.collapsed", String(next)); }
              catch { /* The current preference remains usable without storage. */ }
            }}>
            <Icon name={collapsed ? "panelExpand" : "panelCollapse"} />
          </Button>
          </div>
          <nav id="institution-navigation" aria-label="Navegación principal" onScroll={() => setTooltip(null)}>
            {sections
              .filter(([id]) => {
                if (id === "comments") return runtime.value?.channel_operations;
                if (id === "academic")
                  return (
                    runtime.value?.institutional_operations &&
                    allowed("agents.manage")
                  );
                return true;
              })
              .map(([id, label]) => (
                <a
                  key={id}
                  href={`#/${id}`}
                  aria-label={label}
                  aria-current={location.page === id ? "page" : undefined}
                  onClick={closeMenu}
                  aria-describedby={tooltip?.label === label ? "institution-nav-tooltip" : undefined}
                  onMouseEnter={(event) => showTooltip(event.currentTarget, label)}
                  onMouseLeave={() => setTooltip(null)}
                  onFocus={(event) => showTooltip(event.currentTarget, label)}
                  onBlur={() => setTooltip(null)}
                >
                  <Icon name={id} />
                  <span className="institution-nav-label">{label}</span>
                </a>
              ))}
          </nav>
          <div className="institution-account">
            <strong className="institution-account-name">{session.user.full_name}</strong>
            <small className="institution-account-role">
              {(
                {
                  owner: "Propietario",
                  admin: "Administrador",
                  supervisor: "Supervisor",
                  agent: "Asesor",
                  viewer: "Consulta",
                } as Record<string, string>
              )[session.user.role] ?? session.user.role}
            </small>
            <Button
              variant="secondary"
              aria-label="Mi perfil"
              title={collapsed ? "Mi perfil" : undefined}
              onClick={() => navigate("settings", "profile")}
            >
              <Icon name="user" />
              <span className="institution-nav-label">Mi perfil</span>
            </Button>
            <Button
              variant="quiet"
              aria-label="Cerrar sesión"
              title={collapsed ? "Cerrar sesión" : undefined}
              disabled={task.busy}
              onClick={() =>
                void task.run(async () => {
                  await call("auth/logout", "POST");
                  expire();
                })
              }
            >
              <Icon name="logout" />
              <span className="institution-nav-label">Cerrar sesión</span>
            </Button>
          </div>
        </InstitutionNavigation>
        {tooltip && createPortal(
          <div id="institution-nav-tooltip" role="tooltip" className="institution-nav-tooltip"
            style={{ left: tooltip.left, top: tooltip.top }}>
            {tooltip.label}
          </div>, document.body,
        )}
        <main className="institution-main" inert={menu}>
          <header className="institution-topbar">
            <Button
              variant="secondary"
              className="institution-menu"
              aria-controls="institution-sidebar"
              aria-label={menu ? "Cerrar menú" : "Abrir menú"}
              aria-expanded={menu}
              onClick={(event) => {
                menuTrigger.current = event.currentTarget;
                setMenu(!menu);
              }}
            >
              Menú
            </Button>
            <span className="institution-name">
              Corporación Bolivariana del Norte
            </span>
            <span className="institution-mobile-brand">RinovaPlus</span>
            <div className="institution-topbar-controls">
              {runtime.value?.channel_operations &&
                allowed("inbox.read") &&
                runtime.value.modules.find((module) => module.id === "inbox")
                  ?.enabled && <CommentNotifications />}
              <SelectField
                id="workspace-theme"
                label="Apariencia"
                value={theme.preference}
                options={[
                  { value: "system", label: "Sistema" },
                  { value: "dark", label: "Oscura" },
                  { value: "light", label: "Clara" },
                ]}
                onChange={(event) =>
                  theme.chooseTheme(
                    event.target.value as "dark" | "light" | "system",
                  )
                }
              />
            </div>
          </header>
          <div className="institution-content">
            <PageHeading
              title={
                sections.find((row) => row[0] === location.page)?.[1] ??
                "RinovaPlus"
              }
              description={
                location.page === "inbox" || location.page === "comments"
                  ? ""
                  : location.page === "settings"
                    ? "Configuración institucional y personalización de tu espacio de trabajo."
                    : location.page === "channels"
                      ? "Cuentas, credenciales y conexiones de mensajería."
                      : "Tu espacio de trabajo institucional."
              }
            />
            {task.notices}
            {runtime.value &&
              contract.value &&
              (runtime.error || contract.error) && (
                <Notice error>
                  {runtime.error || contract.error} Se conserva la última
                  configuración consultada. Actualiza la página antes de
                  continuar.
                </Notice>
              )}
            {!runtime.value || !contract.value ? (
              <ResourceState error={runtime.error || contract.error} />
            ) : (
              <>
                {location.page === "settings" && (
                  <nav
                    className="institution-tabs"
                    aria-label="Apartados de ajustes"
                  >
                    {settingsTabs
                      .filter(
                        (row) =>
                          allowed(row[2]) &&
                          (row[0] !== "operations" ||
                            runtime.value?.institutional_operations),
                      )
                      .map(([id, label]) => (
                        <a
                          key={id}
                          href={`#/settings/${id}`}
                          aria-current={
                            location.tab === id ? "page" : undefined
                          }
                        >
                          {label}
                        </a>
                      ))}
                  </nav>
                )}
                <DeferredPage key={`${location.page}:${location.tab}`}>
                {enabled === false ? (
                  <Notice>
                    Este módulo está deshabilitado por la institución. Un
                    administrador puede habilitarlo en Ajustes → Módulos.
                  </Notice>
                ) : location.page === "overview" ? (
                  <Dashboard name={session.user.full_name} />
                ) : location.page === "admissions" && runtime.value.institutional_operations ? (
                  allowed("agents.manage") ? <div className="admissions-workspace"><header className="operations-hero"><div><span className="operations-eyebrow">DE LA PRIMERA PREGUNTA AL SIGUIENTE PASO</span><h2>Admisiones, con contexto.</h2><p>Encuentra a la persona y acompaña su proceso académico.</p></div></header><SiieWorkspace admissions /></div> : <Denied />
                ) : location.page === "academic" &&
                  runtime.value.institutional_operations ? (
                  allowed("agents.manage") ? (
                    <AcademicPrograms />
                  ) : (
                    <Denied />
                  )
                ) : location.page === "comments" &&
                  runtime.value.channel_operations ? (
                  allowed("inbox.read") ? (
                    <Comments
                      key={location.tab}
                      initialComment={
                        /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i.test(
                          location.tab,
                        )
                          ? location.tab
                          : ""
                      }
                    />
                  ) : (
                    <Denied />
                  )
                ) : location.page === "intelligence" &&
                  runtime.value.learning_operations ? (
                  allowed("agents.manage") && allowed("crm.read") ? (
                    <LearningWorkspace />
                  ) : (
                    <Denied />
                  )
                ) : location.page === "ads" && runtime.value.ads_operations ? (
                  allowed("ads.manage") && allowed("crm.read") ? (
                    <AdsWorkspace />
                  ) : (
                    <Denied />
                  )
                ) : location.page === "campaigns" &&
                  runtime.value.campaign_operations ? (
                  allowed("campaigns.manage") && allowed("crm.read") ? (
                    <CampaignWorkspace />
                  ) : (
                    <Denied />
                  )
                ) : location.page === "broadcasts" &&
                  runtime.value.broadcast_operations ? (
                  allowed("campaigns.manage") && allowed("crm.read") ? (
                    <BroadcastWorkspace />
                  ) : (
                    <Denied />
                  )
                ) : ["knowledge", "memory"].includes(location.page) &&
                  runtime.value.knowledge_operations ? (
                  allowed("sources.manage") ? (
                    <KnowledgeWorkspace
                      key={location.page}
                      memory={location.page === "memory"}
                    />
                  ) : (
                    <Denied />
                  )
                ) : ["agents", "assistant"].includes(location.page) &&
                  runtime.value.agent_operations ? (
                  allowed("agents.manage") ? (
                    location.page === "agents" ? (
                      <AgentsWorkspace
                        academicPrograms={
                          runtime.value.institutional_operations
                        }
                      />
                    ) : (
                      <AgentAssistantChat active selectedOnly />
                    )
                  ) : (
                    <Denied />
                  )
                ) : core ? (
                  <CoreView
                    page={location.page}
                    showComments={!!runtime.value.channel_operations}
                  />
                ) : location.page === "channels" ? (
                  allowed("settings.channels.read") ? (
                    <Channels
                      openWebhooks={() => navigate("settings", "webhooks")}
                    />
                  ) : (
                    <Denied />
                  )
                ) : location.page === "settings" ? (
                  !currentTab || !allowed(currentTab[2]) ? (
                    <Denied />
                  ) : location.tab.split("?")[0] === "diagnostics" ? (
                    <DiagnosticsWorkspace />
                  ) : location.tab === "operations" ? (
                    runtime.value.institutional_operations ? (
                      <OperationsWorkspace />
                    ) : (
                      <Denied />
                    )
                  ) : location.tab === "notifications" ? (
                    <EmailWorkspace />
                  ) : location.tab === "voice" ? (
                    <VoiceWorkspace />
                  ) : location.tab === "profile" ? (
                    <>
                      <Profile key={session.user.revision} contract={contract.value} />
                      {runtime.value.notification_operations && <EmailPreferences />}
                    </>
                  ) : location.tab === "users" ? (
                    <Users emailAvailable={runtime.value.notification_operations} />
                  ) : location.tab === "roles" ? (
                    <Roles contract={contract.value} />
                  ) : location.tab === "security" ? (
                    <Security />
                  ) : location.tab === "audit" ? (
                    <Audit />
                  ) : location.tab === "channels" ? (
                    <Channels
                      openWebhooks={() => navigate("settings", "webhooks")}
                    />
                  ) : location.tab === "webhooks" ? (
                    runtime.value.channel_operations ? (
                      <>
                        <ChannelWebhooks />
                        <ChannelRuntime />
                      </>
                    ) : (
                      <Webhooks />
                    )
                  ) : (
                    <>
                      <SettingPage
                        key={location.tab}
                        section={location.tab}
                        contract={contract.value}
                        liveModels={runtime.value.institutional_operations}
                        onSaved={
                          location.tab === "modules"
                            ? runtime.reload
                            : undefined
                        }
                      />
                      {location.tab === "models" && (
                        <ProviderKeys contract={contract.value} />
                      )}
                    </>
                  )
                ) : (
                  <section className="panel">
                    <h2>Integración pendiente</h2>
                    <p>
                      Este apartado forma parte de la adaptación institucional.
                      Sus funciones estarán disponibles cuando se complete su
                      integración.
                    </p>
                    <Button
                      variant="secondary"
                      onClick={() => navigate("overview")}
                    >
                      Volver al resumen
                    </Button>
                  </section>
                )}
                </DeferredPage>
              </>
            )}
          </div>
        </main>
      </div>
    </RuntimeContext.Provider>
  );
}
function Denied() {
  return (
    <Notice>
      Tu rol no permite acceder a este apartado. Solicita el permiso
      correspondiente al administrador.
    </Notice>
  );
}
function Core({ page }: { page: string }) {
  const { session } = useInstitution();
  const permission =
    page === "settings"
      ? "settings.crm.read"
      : page === "inbox"
        ? "inbox.read"
        : "crm.read";
  if (
    !session.actions.includes(permission) ||
    !session.actions.includes("settings.crm.read")
  )
    return <Denied />;
  return <CoreWorkspace page={page} />;
}
function CoreWorkspace({ page }: { page: string }) {
  const store = useClients(),
    cfg = useCrmConfiguration(),
    [selected, setSelected] = useState(""),
    [request, setRequest] = useState(0),
    { session } = useInstitution();
  if (page === "settings")
    return (
      <fieldset disabled={!session.actions.includes("settings.crm.write")}>
        <CrmConfiguration
          config={cfg.config}
          clients={store.clients}
          onChange={cfg.save}
          onReload={() => void cfg.reload()}
          revision={cfg.revision}
          loadError={cfg.error}
          ready={cfg.ready}
          openRequest={1}
        />
      </fieldset>
    );
  if (page === "inbox")
    return (
      <Inbox
        config={cfg.config}
        configReady={cfg.ready}
        configurationError={cfg.error}
        onManageConfiguration={() => navigate("settings", "crm")}
        selectedId={selected}
        threadOpenRequest={request}
        onSelect={setSelected}
        onConfirmed={() => void store.reload()}
        onClient={() => navigate("clients")}
      />
    );
  return (
    <Clients
      clients={store.clients}
      threads={store.threads}
      config={cfg.config}
      onSave={store.save}
      onInbox={(id) => {
        setSelected(id);
        setRequest((n) => n + 1);
        navigate("inbox");
      }}
      initialSelected={selected}
      openRequest={request}
      onConfigChange={cfg.save}
      onConfigReload={cfg.reload}
      configurationRevision={cfg.revision}
      configurationError={cfg.error}
      ready={store.status === "ready" && cfg.ready}
      busy={store.busy}
      serverRevision={store.revision}
      contactGroups={store.contactGroups}
      onReload={() => void store.reload()}
    />
  );
}
