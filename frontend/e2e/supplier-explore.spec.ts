import { expect, request, test, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const fixtures = resolve("../demo_data/procurement");
const source = (filename: string) =>
  readFileSync(resolve(fixtures, filename), "utf8")
    .replace("Indigo Parts", "Aster Forge")
    .replace("SUP-174", "SUP-974");

async function upload(page: Page, filename: string, content: string) {
  await page.goto("/upload");
  await page.getByLabel("Choose documents to upload").setInputFiles({
    name: filename,
    mimeType: "text/plain",
    buffer: Buffer.from(content),
  });
  await page.getByRole("button", { name: "Start processing" }).click();
  await expect(page.getByRole("link", { name: "Open document" })).toBeVisible({ timeout: 30_000 });
}

test("supplier Explore scopes exact identities, order branches and evidence", async ({
  page,
}, info) => {
  test.setTimeout(120_000);
  const apiBase = process.env.DOCUMIND_E2E_API_URL || "http://127.0.0.1:8000/api/v1";
  const restrictedEmail = process.env.DOCUMIND_E2E_RESTRICTED_EMAIL;
  const restrictedPassword = process.env.DOCUMIND_E2E_RESTRICTED_PASSWORD;
  const restricted = await request.newContext();
  const login = await restricted.post(`${apiBase}/auth/login`, {
    data: { email: restrictedEmail, password: restrictedPassword },
  });
  expect(login.ok()).toBeTruthy();
  const token = (await login.json()).data.access_token;
  const hidden = source("01-purchase-order.txt")
    .replace("PO-8172", "PO-HIDDEN")
    .replace("Aster Forge Limited", "Aster Forge Confidential");
  const restrictedUpload = await restricted.post(`${apiBase}/documents/upload`, {
    headers: { Authorization: `Bearer ${token}` },
    multipart: {
      files: { name: "restricted-order.txt", mimeType: "text/plain", buffer: Buffer.from(hidden) },
    },
  });
  expect(restrictedUpload.ok()).toBeTruthy();
  const hiddenId = (await restrictedUpload.json()).data.document_ids[0];
  await expect
    .poll(async () => {
      const result = await restricted.get(`${apiBase}/documents/${hiddenId}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      return (await result.json()).data.ocr_lines.length;
    })
    .toBeGreaterThan(0);
  await restricted.dispose();

  await page.setViewportSize({ width: 1440, height: 960 });
  await page.goto("/login");
  await page.getByLabel("Work email").fill(process.env.DOCUMIND_E2E_EXPLORE_REVIEWER_EMAIL || "");
  await page.getByLabel("Password").fill(process.env.DOCUMIND_E2E_EXPLORE_REVIEWER_PASSWORD || "");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Document operations" })).toBeVisible();

  const visibleToken = await page.evaluate(() => sessionStorage.getItem("documind.access"));
  const reviewer = await page.request.get(`${apiBase}/auth/me`, {
    headers: { Authorization: `Bearer ${visibleToken}` },
  });
  expect((await reviewer.json()).data.role).toBe("REVIEWER");

  const files = ["01-purchase-order.txt", "02-invoice.txt", "03-receipt-a.txt", "04-receipt-b.txt"];
  for (const filename of files) {
    await upload(
      page,
      `explore-first-${filename}`,
      source(filename)
        .replaceAll("8172", "7210")
        .replaceAll("GR-A", "GR-7210-A")
        .replaceAll("GR-B", "GR-7210-B"),
    );
  }
  for (const [index, filename] of files.slice(0, 3).entries()) {
    const content = source(filename).replaceAll("8172", "7220").replaceAll("GR-A", "GR-7220-A");
    await upload(
      page,
      `explore-second-${filename}`,
      index === 1 ? content.replace("Aster Forge Limited", "Asterr Forge Ltd") : content,
    );
  }
  await upload(
    page,
    "explore-other-supplier.txt",
    source("01-purchase-order.txt")
      .replace("SUP-974", "SUP-975")
      .replace("PO-8172", "PO-OTHER")
      .replace("Aster Forge Limited", "Aster Forg Limited"),
  );
  await upload(
    page,
    "explore-ambiguous.txt",
    source("01-purchase-order.txt")
      .replace("Supplier ID: SUP-974\n", "")
      .replace("PO-8172", "PO-UNKNOWN")
      .replace("Aster Forge Limited", "Aster Forge Unverified"),
  );

  await page.goto("/graph");
  const search = async (value: string) => {
    await page.getByLabel("Supplier name or ID").fill(value);
    await page.getByRole("button", { name: "Search suppliers" }).click();
  };
  await search("Aster Forg");
  await expect(page.getByRole("heading", { name: "Suppliers (2)" })).toBeVisible();
  await expect(page.getByRole("link", { name: /SUP-975 · 1 order/ })).toBeVisible();
  await search("Asterr Forge");
  await expect(page.getByRole("heading", { name: "Suppliers (1)" })).toBeVisible();
  await page.getByRole("link", { name: /SUP-974/ }).click();
  const branches = page.getByLabel("Order branches");
  await expect(branches.getByRole("link")).toHaveCount(2);
  await expect(branches.getByRole("link", { name: "PO-7210 · 4 documents" })).toBeVisible();
  await expect(branches.getByRole("link", { name: "PO-7220 · 3 documents" })).toBeVisible();
  await expect(page.getByText(/Observed names:.*Asterr Forge Ltd/)).toBeVisible();
  await expect(page.getByText(/PO-HIDDEN|Confidential|PO-UNKNOWN|PO-OTHER/)).toHaveCount(0);
  await page.screenshot({ path: info.outputPath("supplier-two-orders.png") });

  const documents = page.getByLabel("Order documents");
  await branches.getByRole("link", { name: /PO-7210/ }).click();
  await expect(documents.getByText("Goods receipt GR-7210-A")).toBeVisible();
  await expect(documents.getByText("Goods receipt GR-7210-B")).toBeVisible();
  await expect(documents.getByText(/GR-7220|INV-7220/)).toHaveCount(0);
  await branches.getByRole("link", { name: /PO-7220/ }).click();
  await expect(documents.getByText("Goods receipt GR-7220-A")).toBeVisible();
  await expect(documents.getByText(/GR-7210|INV-7210/)).toHaveCount(0);
  await documents.getByRole("link", { name: "Inspect INV-7220 relationship" }).click();
  await expect(
    page.getByLabel("Relationship evidence").getByText("Supplier ID: SUP-974"),
  ).toBeVisible();
  await expect(
    page.getByLabel("Relationship evidence").getByText("Purchase Order Number: PO-7220"),
  ).toBeVisible();
  const selection = page.url();
  await page.screenshot({ path: info.outputPath("supplier-expanded-order.png") });
  await page.getByRole("button", { name: "Open Purchase Order Number source" }).click();
  await expect(page.getByRole("heading", { name: "explore-second-02-invoice.txt" })).toBeVisible();
  await expect(page.locator(".focus-overlay")).toBeVisible();
  await page.goto(selection);
  await page.getByRole("button", { name: "Open INV-7220 case" }).click();
  await expect(page).toHaveURL(/\/graph\/case\/[^?]+\?version=1&explore=/);
  await expect(
    page
      .getByLabel("Procurement relationships")
      .getByText("40 documented received", { exact: true }),
  ).toBeVisible();
  await page.reload();
  await page.getByRole("link", { name: "Explore View" }).click();
  await expect(page).toHaveURL(selection);
  await expect(page.getByLabel("Relationship evidence")).toBeVisible();

  const unauthorized = await page.request.get(
    `${apiBase}/graph/suppliers?supplier=SUP-974&order=PO-HIDDEN`,
    {
      headers: { Authorization: `Bearer ${visibleToken}` },
    },
  );
  expect(unauthorized.status()).toBe(404);
  const preview = await page.request.get(`${apiBase}/documents/${hiddenId}/pages/1/image`, {
    headers: { Authorization: `Bearer ${visibleToken}` },
  });
  expect(preview.status()).toBe(404);
  await search("Confidential");
  await expect(page.getByRole("heading", { name: "Suppliers (0)" })).toBeVisible();
  await search("Unverified");
  await expect(page.getByRole("heading", { name: "Suppliers (0)" })).toBeVisible();
});
