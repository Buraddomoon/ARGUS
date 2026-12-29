import { expect, test } from "@playwright/test";

test("renders readiness from the live core API", async ({ page, baseURL }) => {
  const [response] = await Promise.all([
    page.waitForResponse(new URL("/health/ready", baseURL).href),
    page.goto("/status"),
  ]);
  expect(response.status()).toBe(200);
  expect(await response.json()).toMatchObject({
    status: "ok",
    components: {
      api: "ok",
      postgres: "ok",
      redis: "ok",
      worker: "ok",
      runner: "disabled",
      dast: "disabled",
      smtp: "disabled",
    },
  });

  const main = page.getByRole("main");
  await expect(
    main.getByRole("heading", { name: "Status do sistema" }),
  ).toBeVisible();
  await expect(main.getByText("Pronta", { exact: true })).toBeVisible();
  await expect(main.getByText("Operacional", { exact: true })).toHaveCount(4);
});
