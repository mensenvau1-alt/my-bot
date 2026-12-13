import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import { AdminAuthProvider } from "./lib/auth";
import { AdminI18nProvider } from "./lib/i18n";
import "./index.css";

const basename = import.meta.env.BASE_URL.replace(/\/$/, "");

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <BrowserRouter basename={basename || undefined}>
      <AdminI18nProvider>
        <AdminAuthProvider>
          <App />
        </AdminAuthProvider>
      </AdminI18nProvider>
    </BrowserRouter>
  </React.StrictMode>,
);
