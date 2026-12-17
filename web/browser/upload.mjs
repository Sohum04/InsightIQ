import assert from "node:assert/strict";
import { chromium } from "playwright-core";

const browser = await chromium.launch({ channel: "chrome" });
try {
  const page = await browser.newPage({ viewport: { width: 375, height: 800 } });
  page.setDefaultTimeout(8000);
  await page.goto("http://127.0.0.1:5173");
  const choose = page.getByRole("button", { name: /Choose a file/ });
  const upload = async text => {
    await page.waitForFunction(() => !document.querySelector("main button").disabled);
    const chooser = page.waitForEvent("filechooser");
    await choose.click();
    await (await chooser).setFiles({
      name: "cities.csv", mimeType: "text/csv", buffer: Buffer.from(text),
    });
  };
  await upload("city,City\nPune,Pune");
  await page.getByRole("alert").filter({ hasText: "Duplicate" }).waitFor();
  await upload("city,id\nPune,001");
  await page.getByRole("cell", {name: "001"}).waitFor();
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
  await page.reload();
  await page.getByRole("cell", {name: "Pune"}).waitFor();
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.getByRole("button", { name: /Switch to/ }).click();
  page.once("dialog", dialog => dialog.accept());
  await page.getByRole("button", { name: "Remove" }).click();
  await page.getByRole("table").waitFor({ state: "detached" });
  console.log("Upload, validation, mobile layout, reload and removal passed.");
} finally {
  await browser.close();
}
