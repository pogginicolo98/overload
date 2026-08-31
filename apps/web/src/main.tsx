import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { App } from "@/App";
import { initialiseI18n } from "@/i18n";

import "./index.css";

initialiseI18n();

const root = document.getElementById("root");
if (!root) throw new Error("index.html is missing its root element.");

createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
