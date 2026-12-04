import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { InstitutionApp } from "./InstitutionApp";
import "../shared/tailwind.css";
import "../shared/tokens.css";
import "../shared/styles.css";
import "../shared/pilot.css";
import "./institution.css";
import { installP24Measurement } from "./p24Measurement";
try { installP24Measurement(); } catch { /* Optional measurements must not block startup. */ }
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <InstitutionApp />
  </StrictMode>,
);
