import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { RouterProvider } from "@tanstack/react-router";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { i18nReady } from "@/i18n";
import { createAppRouter } from "@/router";
import { readStoredTheme } from "@/theme";
import "./styles.css";

document.documentElement.dataset.theme = readStoredTheme();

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
