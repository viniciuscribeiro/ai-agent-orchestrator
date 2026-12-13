import { expect, test } from "./fixtures";

test("demo workflow pauses for approval, then completes with persistent history", async ({
  page,
}) => {
  await page.goto("/");
  await page
    .getByRole("button", { name: /Entrar na demonstração local/ })
    .click();
  await expect(page.getByText("API conectada", { exact: true })).toBeVisible();
  const mission = `E2E validar documentos sinteticos ${Date.now()}`;
  await page.getByLabel("Objetivo", { exact: true }).fill(mission);
  await page.getByLabel("Provedor", { exact: true }).selectOption("demo");
  await page.getByRole("button", { name: /Iniciar execução/ }).click();
  const approve = page.getByRole("button", { name: "Aprovar", exact: true });
  await expect(approve).toBeVisible();
  const run = page.getByRole("button").filter({ hasText: mission });
  await expect(run).not.toContainText("completed");
  await approve.click();
  await expect(run).toContainText("completed", { timeout: 30_000 });
  await page.reload();
  await expect(
    page.getByRole("button").filter({ hasText: mission }),
  ).toContainText("completed");
  await expect(page.getByRole("alert")).toHaveCount(0);
});
