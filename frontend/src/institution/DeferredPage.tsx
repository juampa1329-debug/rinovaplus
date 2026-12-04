import { Component, Suspense } from "react";
import type { ReactNode } from "react";
import { Button, Notice } from "../shared/ui";
import { allowNavigation } from "./drafts";

export class DeferredPage extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() {
    if (this.state.failed) return (
      <Notice error>
        No se pudo cargar este apartado. Conserva tus cambios antes de recargar.
        <Button onClick={() => { if (allowNavigation()) window.location.reload(); }}>
          Recargar RinovaPlus
        </Button>
      </Notice>
    );
    return <Suspense fallback={<p role="status">Cargando apartado…</p>}>{this.props.children}</Suspense>;
  }
}
