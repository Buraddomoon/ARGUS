import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { RouterProvider } from "@tanstack/react-router";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { themeStorageKey } from "@/components/shell";
import { i18nReady } from "@/i18n";
import { createAppRouter } from "@/router";
import "./styles.css";

if (localStorage.getItem(themeStorageKey) === "light") {
  document.documentElement.dataset.theme = "light";
}

const container = document.getElementById("root");
if (!container) throw new Error("Missing application root");

await i18nReady;
createRoot(container).render(
  <StrictMode>
    <QueryClientProvider client={new QueryClient()}>
      <RouterProvider router={createAppRouter()} />
    </QueryClientProvider>
  </StrictMode>,
);
