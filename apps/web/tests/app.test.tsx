import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, test, vi } from "vitest";
import { i18n, i18nReady } from "@/i18n";
import en from "@/messages/en.json";
import ptBR from "@/messages/pt-BR.json";
import { createAppRouter } from "@/router";
import { essentialComponents, optionalComponents } from "@/status/readiness";

const components = Object.fromEntries([
  ...essentialComponents.map((key) => [key, "ok"]),
  ...optionalComponents.map((key) => [key, "disabled"]),
]);

function response(status = 200, services = components) {
  return new Response(
    JSON.stringify({
      status: status === 200 ? "ok" : status,
      components: services,
    }),
    { status },
  );
}

async function renderApp(path = "/status") {
  vi.spyOn(window, "scrollTo").mockImplementation(() => {});
  await i18nReady;
  await i18n.changeLanguage("pt-BR");
  document.documentElement.dataset.theme = "dark";
  const client = new QueryClient({
    defaultOptions: { queries: { gcTime: 0 } },
  });
  const router = createAppRouter(
    createMemoryHistory({ initialEntries: [path] }),
  );
  render(
    <QueryClientProvider client={client}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
  return { router, user: userEvent.setup() };
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  localStorage.clear();
});

test("uses grouped routes and switches themes and languages", async () => {
  const { router, user } = await renderApp("/");
  await screen.findByRole("heading", { name: "Visão geral" });
  const nav = screen.getByRole("navigation", { name: "Navegação principal" });
  expect(within(nav).getAllByRole("list")).toHaveLength(8);
  await user.click(within(nav).getByRole("link", { name: "Ativos" }));
  await screen.findByRole("heading", { name: "Ativos" });
  expect(router.state.location.pathname).toBe("/assets");
  expect(
    within(nav)
      .getByRole("link", { name: "Ativos" })
      .getAttribute("aria-current"),
  ).toBe("page");
  expect(document.activeElement).toBe(screen.getByRole("main"));
  expect(document.documentElement.lang).toBe("pt-BR");
  await user.selectOptions(
    screen.getByRole("combobox", { name: "Idioma" }),
    "en",
  );
  await screen.findByRole("heading", { name: "Assets" });
  expect(document.documentElement.lang).toBe("en");
  await user.click(screen.getByRole("button", { name: "Use light theme" }));
  expect(document.documentElement.dataset.theme).toBe("light");
  expect(localStorage.getItem("argus-theme")).toBe("light");
});

test("both shell locales supply the same translation keys", () => {
  expect(Object.keys(en)).toEqual(Object.keys(ptBR));
  for (const group of ["shell", "groups", "pages", "status"] as const) {
    expect(Object.keys(en[group])).toEqual(Object.keys(ptBR[group]));
  }
  expect(Object.keys(en.status.states)).toEqual(
    Object.keys(ptBR.status.states),
  );
  expect(Object.keys(en.status.components)).toEqual(
    Object.keys(ptBR.status.components),
  );
});

test("shows loading then a readiness report and observation time", async () => {
  let resolve!: (value: Response) => void;
  const promise = new Promise<Response>((complete) => {
    resolve = complete;
  });
  const fetch = vi.fn().mockReturnValue(promise);
  vi.stubGlobal("fetch", fetch);
  await renderApp();
  expect(
    await screen.findByText("Consultando o status do sistema…"),
  ).toBeTruthy();
  resolve(response());
  const essential = await screen.findByRole("region", {
    name: "Serviços essenciais",
  });
  const optional = screen.getByRole("region", {
    name: "Componentes opcionais",
  });
  expect(within(essential).getAllByText("Operacional")).toHaveLength(4);
  expect(within(optional).getAllByText("Desativado")).toHaveLength(11);
  expect(screen.getByText("Pronta", { exact: true })).toBeTruthy();
  expect(document.querySelector("time")?.dateTime).toMatch(/^\d{4}-\d\d-\d\dT/);
  expect(fetch).toHaveBeenCalledWith(
    "/health/ready",
    expect.objectContaining({ cache: "no-store" }),
  );
});

test("shows a 503 health report as down with unavailable components called out", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValue(
        response(503, { worker: "down", api: "ok", smtp: "disabled" }),
      ),
  );
  await renderApp();
  const essential = await screen.findByRole("region", {
    name: "Serviços essenciais",
  });
  expect(screen.getByText("Não pronta", { exact: true })).toBeTruthy();
  expect(within(essential).getByText("Inativo", { exact: true })).toBeTruthy();
  expect(within(essential).getAllByText("Indisponível")).toHaveLength(2);
  expect(
    screen.getByText("Alguns componentes não foram informados pela API."),
  ).toBeTruthy();
  expect(screen.queryByRole("alert")).toBeNull();
});

test("shows an empty response without fabricated component states", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response(200, {})));
  await renderApp();
  expect(
    await screen.findByText("A API não informou detalhes dos componentes."),
  ).toBeTruthy();
  expect(
    screen.queryByRole("region", { name: "Serviços essenciais" }),
  ).toBeNull();
});

test("can retry an unreadable response and preserves the last reading if a refresh fails", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValueOnce(new Response('{"status":503}', { status: 503 }))
      .mockResolvedValueOnce(response())
      .mockRejectedValueOnce(new TypeError("Network error")),
  );
  const { user } = await renderApp();
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(document.querySelector("time")).toBeNull();
  screen.getByRole("button", { name: "Tentar novamente" }).focus();
  await user.keyboard("{Enter}");
  await screen.findByRole("region", { name: "Serviços essenciais" });
  const timestamp = document.querySelector("time")?.dateTime;
  expect(timestamp).toBeTruthy();
  expect(document.activeElement).toBe(
    screen.getByRole("button", { name: "Atualizar status" }),
  );
  await user.keyboard("{Enter}");
  expect(
    await screen.findByText("A última leitura disponível é exibida abaixo."),
  ).toBeTruthy();
  expect(document.querySelector("time")?.dateTime).toBe(timestamp);
});
