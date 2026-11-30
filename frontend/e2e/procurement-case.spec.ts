import { expect, test, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const fixtures = resolve("../demo_data/procurement");

async function upload(
  page: Page,
  filename: string,
  content = readFileSync(resolve(fixtures, filename)),
) {
  await page.goto("/upload");
  await page.getByLabel("Choose documents to upload").setInputFiles({
    name: filename,
    mimeType: "text/plain",
    buffer: content,
  });
  await page.getByRole("button", { name: "Start processing" }).click();
  const open = page.getByRole("link", { name: "Open document" });
  await expect(open).toBeVisible({ timeout: 30_000 });
  return (await open.getAttribute("href"))!;
}

test("reviewer traces the procurement finding and restores its history", async ({ page }, info) => {
  await page.setViewportSize({ width: 1440, height: 960 });
  await page.goto("/login");
  await page.getByLabel("Work email").fill(process.env.DOCUMIND_E2E_EMAIL || "");
  await page.getByLabel("Password").fill(process.env.DOCUMIND_E2E_PASSWORD || "");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Document operations" })).toBeVisible();

  await upload(page, "01-purchase-order.txt");
  const invoicePath = await upload(page, "02-invoice.txt");
  await upload(page, "03-receipt-a.txt");
  await upload(page, "04-receipt-b.txt");
  const similar = readFileSync(resolve(fixtures, "04-receipt-b.txt"), "utf8")
    .replace("SUP-174", "SUP-175")
    .replace("Indigo Parts", "Indigo Part");
  await upload(page, "05-late-receipt.txt", Buffer.from(similar));

  await page.goto("/graph?mode=document");
  await page.getByLabel("Document graph").click();
  await page.getByRole("option", { name: "02-invoice.txt", exact: true }).click();
  await expect(page.locator(".graph-canvas canvas").first()).toBeVisible();
  await page.screenshot({
    path: info.outputPath("before-explore-desktop.png"),
    animations: "disabled",
  });

  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole("button", { name: "Fit graph" }).click();
  await page.screenshot({
    path: info.outputPath("before-explore-narrow.png"),
    animations: "disabled",
    fullPage: true,
  });
  await page.setViewportSize({ width: 1440, height: 960 });

  await page.goto("/ask");
  await page.getByLabel("Scope", { exact: true }).click();
  await page.getByRole("option", { name: "Current document", exact: true }).click();
  await page.getByLabel("Document", { exact: true }).click();
  await page.getByRole("option", { name: "02-invoice.txt", exact: true }).click();
  await page
    .getByPlaceholder("Ask a question about your documents")
    .fill("Why was this invoice flagged?");
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  await expect(page.locator(".citation-row")).toHaveCount(4);
  await page.getByRole("button", { name: "View evidence path" }).click();
  const originalCase = page.url();
  const graph = page.getByLabel("Procurement relationships");
  await expect(graph.getByText("100 ordered", { exact: true })).toBeVisible();
  await expect(graph.getByText("100 billed", { exact: true })).toBeVisible();
  await expect(graph.getByText("80 documented received", { exact: true })).toBeVisible();
  await expect(graph.getByText("INR 20,000.00 pre-tax", { exact: true })).toBeVisible();
  await graph.getByRole("button", { name: /20 units above/ }).click();
  await expect(page.getByText(/max\(0, 100 - \(40 \+ 40\)\)/)).toBeVisible();
  await page.screenshot({
    path: info.outputPath("after-case-desktop.png"),
    animations: "disabled",
  });

  await graph.getByRole("button", { name: "GR-A documents quantity received" }).click();
  await expect(page.getByText(/Matched by supplier ID SUP-174/)).toBeVisible();
  await page.getByRole("button", { name: "Show finding" }).click();

  for (const [label, filename, quantity] of [
    ["Purchase order PO-8172", "01-purchase-order.txt", 100],
    ["Invoice INV-8172", "02-invoice.txt", 100],
    ["Goods receipt GR-A", "03-receipt-a.txt", 40],
    ["Goods receipt GR-B", "04-receipt-b.txt", 40],
  ] as const) {
    await page.getByRole("link", { name: `${label} · Page 1` }).click();
    await expect(page.getByText(new RegExp(`Quantity: ${quantity}.*Unit: units`))).toBeVisible();
    await page.getByRole("button", { name: "Open source page" }).click();
    await expect(page.getByRole("heading", { name: filename })).toBeVisible();
    await expect(page.getByText("Opened from answer citation on page 1.")).toBeVisible();
    await expect(page.locator(".focus-overlay")).toBeVisible();
    await page.goto(originalCase);
  }

  await page.setViewportSize({ width: 390, height: 844 });
  await expect(graph.getByText("80 documented received", { exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await page.screenshot({
    path: info.outputPath("after-case-narrow.png"),
    animations: "disabled",
    fullPage: true,
  });
  await graph.getByRole("button", { name: /20 units above/ }).click();
  await expect(page.getByLabel("Case evidence").getByText(/INR 20,000.00 pre-tax/)).toBeVisible();
  await expect(page.getByRole("dialog", { name: "Finding details" })).toBeInViewport();
  await page.screenshot({ path: info.outputPath("after-evidence-narrow.png") });
  await page.getByRole("button", { name: "Close evidence" }).click();
  await page.setViewportSize({ width: 1440, height: 960 });

  await page.goto(invoicePath);
  await page.getByRole("link", { name: "Open review" }).click();
  const reviewPath = page.url();
  await page.getByRole("button", { name: "Open case graph" }).click();
  await expect(page).toHaveURL(originalCase);
  await page.reload();
  await expect(graph.getByText("INR 20,000.00 pre-tax", { exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Back to Review" }).click();
  await expect(page).toHaveURL(new RegExp(reviewPath + "\\?finding="));
  await page.getByLabel("Reviewer comments").fill("Billed quantity exceeds documented receipts.");
  await page.locator(".decision-actions").getByRole("button", { name: "Reject" }).click();
  await page.getByRole("button", { name: "Record decision" }).click();
  await expect(page.getByRole("heading", { name: "Human review queue" })).toBeVisible();

  await upload(page, "05-late-receipt.txt");
  await page.goto(originalCase);
  await page.getByRole("link", { name: "Latest finding" }).click();
  await expect(graph.getByText("Quantity discrepancy cleared")).toBeVisible();
  await expect(graph.getByText("100 documented received", { exact: true })).toBeVisible();
  await expect(page.getByText("Finding version 2")).toBeVisible();
  await upload(page, "05-late-receipt.txt");
  await page.goto(originalCase);
  await expect(page.getByText(/Billed quantity exceeds documented receipts\./)).toBeVisible();
  await expect(page.getByRole("link", { name: /· Page 1/ })).toHaveCount(4);
  await page.getByRole("link", { name: "Latest finding" }).click();
  await expect(page.getByText("Finding version 2")).toBeVisible();
  await expect(graph.getByText("100 documented received", { exact: true })).toBeVisible();

  const alternateFiles = [
    ["01-purchase-order.txt", 100, 60],
    ["02-invoice.txt", 100, 50],
    ["03-receipt-a.txt", 40, 35],
  ] as const;
  let alternateInvoice = "";
  for (const [name, previous, quantity] of alternateFiles) {
    const content = readFileSync(resolve(fixtures, name), "utf8")
      .replace("Indigo Parts", "Indigo Part")
      .replace("SUP-174", "SUP-175")
      .replace("PO-8172", "PO-9123")
      .replace("INV-8172", "INV-9123")
      .replace(`Quantity: ${previous}`, `Quantity: ${quantity}`)
      .replace("INR 1000", "INR 250");
    const path = await upload(page, `alternate-${name}`, Buffer.from(content));
    if (name === "02-invoice.txt") alternateInvoice = path;
  }
  await page.goto(alternateInvoice);
  await page.getByRole("link", { name: "Open review" }).click();
  await page.getByRole("button", { name: "Open case graph" }).click();
  await expect(graph.getByText("60 ordered", { exact: true })).toBeVisible();
  await expect(graph.getByText("50 billed", { exact: true })).toBeVisible();
  await expect(graph.getByText("35 documented received", { exact: true })).toBeVisible();
  await expect(graph.getByText("INR 3,750.00 pre-tax", { exact: true })).toBeVisible();
});
