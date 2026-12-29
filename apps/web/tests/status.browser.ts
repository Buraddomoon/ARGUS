import {
  expect,
  test as base,
  type Locator,
  type Page,
} from "@playwright/test";
import { contrast } from "./contrast";

const test = base.extend<{ cspGuard: void }>({
  cspGuard: [
    async ({ page }, use) => {
      const violations: string[] = [];
      await page.exposeFunction(
        "recordCspViolation",
        (directive: string, uri: string) => {
          violations.push(`${directive}: ${uri}`);
        },
      );
      await page.addInitScript(() => {
        const record = (
          window as typeof window & {
            recordCspViolation: (directive: string, uri: string) => void;
          }
        ).recordCspViolation;
        document.addEventListener("securitypolicyviolation", (event) => {
          record(event.violatedDirective, event.blockedURI);
        });
      });
      await use(undefined);
      await page.evaluate(async () => {
        await document.fonts.ready;
      });
      expect(violations).toEqual([]);
    },
    { auto: true },
  ],
});

async function tabTo(page: Page, target: Locator) {
  for (let attempt = 0; attempt < 35; attempt++) {
    if (await target.evaluate((element) => element === document.activeElement))
      return;
    await page.keyboard.press("Tab");
  }
  await expect(target).toBeFocused();
}

function rgbHex(color: string) {
  const parts = /^rgb\((\d+), (\d+), (\d+)\)$/.exec(color);
  if (!parts)
    throw new Error(`Expected opaque rendered sRGB, received ${color}`);
  return `#${parts
    .slice(1)
    .map((part) => Number(part).toString(16).padStart(2, "0"))
    .join("")}`;
}

async function checkPair(
  sample: Locator,
  label: string,
  foreground: string,
  background: string,
  indicator = false,
) {
  const colors = await sample.evaluate((element, useOutline) => {
    const style = getComputedStyle(element);
    let painted: Element | null = useOutline ? element.parentElement : element;
    while (
      painted &&
      getComputedStyle(painted).backgroundColor === "rgba(0, 0, 0, 0)"
    ) {
      painted = painted.parentElement;
    }
    if (!painted) throw new Error("No painted background found");
    return [
      useOutline ? style.outlineColor : style.color,
      getComputedStyle(painted).backgroundColor,
    ];
  }, indicator);
  const rendered = colors.map(rgbHex);
  expect(rendered, label).toEqual([foreground, background]);
  const ratio = contrast(rendered[0], rendered[1]);
  expect(ratio, label).toBeGreaterThanOrEqual(indicator ? 3 : 4.5);
  console.log(`${label}: ${rendered.join(" / ")} = ${ratio.toFixed(2)}:1`);
}

const palettes = [
  {
    name: "dark",
    bg: "#0b0f14",
    surface: "#121821",
    body: "#e5e7eb",
    info: "#94a3b8",
    ring: "#2dd4bf",
  },
  {
    name: "light",
    bg: "#ffffff",
    surface: "#f1f5f9",
    body: "#0f172a",
    info: "#475569",
    ring: "#0f766e",
  },
] as const;

test("live readiness, keyboard navigation, and rendered contrast at desktop width", async ({
  page,
}) => {
  const response = await page.goto("/");
  expect(response?.headers()["content-security-policy"]).toContain(
    "frame-ancestors 'none'",
  );
  const nav = page.getByRole("navigation");
  const statusLink = nav.getByRole("link", { name: "Status do sistema" });
  await tabTo(page, statusLink);
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/status$/);
  const main = page.getByRole("main");
  await expect(main).toBeFocused();
  const ready = main.getByText("Pronta", { exact: true });
  const disabled = main.getByText("Desativado", { exact: true });
  await expect(ready).toBeVisible();
  await expect(disabled).toHaveCount(11);
  await expect(main.getByText("Operacional", { exact: true })).toHaveCount(4);

  const refresh = page.getByRole("button", { name: "Atualizar status" });
  await tabTo(page, refresh);
  const refreshed = page.waitForResponse((item) =>
    item.url().endsWith("/health/ready"),
  );
  await page.keyboard.press("Enter");
  expect((await refreshed).status()).toBe(200);
  await expect(refresh).toBeFocused();

  for (const theme of palettes) {
    if (theme.name === "light") {
      const themeButton = page.getByRole("button", {
        name: "Ativar tema claro",
      });
      await tabTo(page, themeButton);
      await page.keyboard.press("Enter");
    }
    await expect(page.locator("html")).toHaveAttribute(
      "data-theme",
      theme.name,
    );
    await checkPair(
      main.getByRole("heading", { level: 1 }),
      `${theme.name} heading`,
      theme.body,
      theme.bg,
    );
    await checkPair(
      main.getByText("Acompanhe a disponibilidade", { exact: false }),
      `${theme.name} description`,
      theme.info,
      theme.bg,
    );
    await checkPair(
      main.getByText("PostgreSQL", { exact: true }),
      `${theme.name} service`,
      theme.body,
      theme.surface,
    );
    await checkPair(
      main.getByText("Última leitura da API"),
      `${theme.name} timestamp label`,
      theme.info,
      theme.surface,
    );
    await checkPair(
      statusLink,
      `${theme.name} active link`,
      "#ffffff",
      "#1e3a8a",
    );
    await checkPair(refresh, `${theme.name} refresh`, "#ffffff", "#1e3a8a");
    await checkPair(ready, `${theme.name} ready badge`, "#ffffff", "#0f766e");
    await checkPair(
      disabled.first(),
      `${theme.name} disabled badge`,
      "#ffffff",
      "#64748b",
    );
    await tabTo(page, refresh);
    await expect(refresh).toHaveCSS("outline-style", "solid");
    await checkPair(
      refresh,
      `${theme.name} focus ring`,
      theme.ring,
      theme.bg,
      true,
    );
  }
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  const assets = nav.getByRole("link", { name: "Ativos" });
  await tabTo(page, assets);
  await page.keyboard.press("Enter");
  await expect(main.getByRole("heading", { name: "Ativos" })).toBeVisible();
  await page.reload();
  await expect(main.getByRole("heading", { name: "Ativos" })).toBeVisible();
});

test("360px keyboard disclosure, skip link and rendered degraded state", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Visão geral" }),
  ).toBeVisible();
  await page.keyboard.press("Tab");
  await expect(
    page.getByRole("link", { name: "Ir para o conteúdo" }),
  ).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("main")).toBeFocused();
  await page.reload();
  const menu = page.getByRole("button", { name: "Abrir navegação" });
  await tabTo(page, menu);
  await page.keyboard.press("Enter");
  const link = page
    .getByRole("navigation")
    .getByRole("link", { name: "Status do sistema" });
  await tabTo(page, link);
  await page.keyboard.press("Escape");
  await expect(menu).toBeFocused();
  await page.keyboard.press("Enter");
  await tabTo(page, link);
  // A deterministic degraded report exercises the warning color independently of the live stack.
  await page.route("**/health/ready", (route) =>
    route.fulfill({
      status: 503,
      contentType: "application/problem+json",
      json: {
        status: 503,
        components: {
          api: "ok",
          postgres: "ok",
          redis: "ok",
          worker: "down",
          runner: "disabled",
        },
      },
    }),
  );
  await page.keyboard.press("Enter");
  await expect(menu).toHaveAttribute("aria-expanded", "false");
  const main = page.getByRole("main");
  await expect(main).toBeFocused();
  await expect(main.getByText("Não pronta", { exact: true })).toBeVisible();
  const down = main.getByText("Inativo", { exact: true });
  await checkPair(down, "dark down badge", "#0b0f14", "#ea580c");
  const language = page.getByRole("combobox", { name: "Idioma" });
  await tabTo(page, language);
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("Enter");
  await expect(
    main.getByRole("heading", { name: "System status" }),
  ).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  const themeButton = page.getByRole("button", { name: "Use light theme" });
  await tabTo(page, themeButton);
  await page.keyboard.press("Enter");
  await checkPair(
    main.getByText("Down", { exact: true }),
    "light down badge",
    "#0b0f14",
    "#ea580c",
  );
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    360,
  );
});

test("component tooltips explain reported and omitted states from the keyboard", async ({
  page,
}) => {
  await page.route("**/health/ready", async (route) => {
    const upstream = await route.fetch();
    const body = await upstream.json();
    body.components.runner = "degraded";
    body.components.scanners = "unavailable";
    delete body.components.smtp;
    await route.fulfill({ response: upstream, json: body });
  });
  await page.goto("/status");
  const main = page.getByRole("main");
  await expect(main.getByText("Degradado", { exact: true })).toBeVisible();
  await expect(
    main.getByText(
      "Alguns estados de componentes estão ausentes ou são inválidos.",
    ),
  ).toBeVisible();
  const reported = main.getByRole("button", { name: "Scanners: Indisponível" });
  await tabTo(page, reported);
  await expect(reported).toHaveAccessibleDescription(
    "A API informou que este componente está indisponível.",
  );
  await page.keyboard.press("Escape");
  await expect(page.getByRole("tooltip")).toHaveCount(0);
  await expect(reported).toBeFocused();
  const omitted = main.getByRole("button", { name: "SMTP: Indisponível" });
  await tabTo(page, omitted);
  await expect(omitted).toHaveAccessibleDescription(
    "A API não informou o estado deste componente.",
  );
});

for (const blocked of ["getter", "write"] as const) {
  test(`theme stays usable with local storage blocked at ${blocked}`, async ({
    page,
  }) => {
    await page.addInitScript((blockedAccess) => {
      const deny = () => {
        throw new DOMException("Storage is blocked", "SecurityError");
      };
      if (blockedAccess === "getter") {
        Object.defineProperty(window, "localStorage", { get: deny });
      } else {
        Storage.prototype.setItem = deny;
      }
    }, blocked);
    await page.goto("/status");
    await expect(
      page.getByRole("heading", { name: "Status do sistema" }),
    ).toBeVisible();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
    await page.getByRole("button", { name: "Ativar tema claro" }).click();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
    await page.getByRole("button", { name: "Ativar tema escuro" }).click();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  });
}
