// Leiste und Startfenster nach Bonn (allris-test @730d593, Pull Requests #219, #221, #222), Wuppertaler Fassung (Entscheidung 17.11.2026):
// Ansichten ohne Schalter „Vorgang“, Menüs „Mitmachen“ und „Über“ als Kacheln, Block „Aktuell in Wuppertal“ im Fenster
// „Los geht's“ (höchstens drei Einträge je Karte, Klick öffnet den Vorgang, auf dem Telefon eingeklappt), drei Rückwege
// (Schriftzug, Link am Ende des Vorgangs, Kachel im Menü „Mitmachen“), Kennzahlen und Verfahrenswege von der Liste aus,
// Tour bis zum Ende; axe (WCAG 2.0/2.1 A und AA) bei 1440, 1024 und 390 px. Erfundene Daten (testseite.py).
import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import { starten, oeffnen, pruefen, axe } from "./hilfe.mjs";

let t;
before(async () => { t = await starten(); });
after(async () => { await t?.stoppen(); });

const titel = (page) => page.locator("#detail-heading").textContent();

test("Leiste: Ansichten, Menüs „Mitmachen“ und „Über“, kein Schalter „Vorgang“; Menüs als Kacheln, axe in drei Breiten", async () => {
  for (const [width, height] of [[1440, 900], [1024, 768], [390, 844]]) {
    const s = await oeffnen(t.browser, t.voll, { width, height });
    const { page } = s;
    // „Themen“ nur mit dem Zusatzthema „haushalt“ (in dieser Testseite aus)
    assert.deepEqual(await page.locator(".nav .menu-btn[data-mega]").evaluateAll((bs) => bs.filter((b) => !b.hidden).map((b) => b.dataset.mega)),
      ["mega-mitmachen", "mega-ueber"]);
    assert.equal(await page.locator('.toggle[data-panel="panel-detail"], .toggle[data-panel="panel-prozesse"]').count(), 0);
    assert.equal(await page.locator(".nav-ai").isVisible(), false, "Assistent abgeschaltet");
    if (width < 900) { await page.keyboard.press("Escape"); await page.locator("#nav-burger").click(); }
    for (const id of ["mega-mitmachen", "mega-ueber"]) {
      await page.locator(`.menu-btn[data-mega="${id}"]`).click();
      assert.ok(await page.locator(`#${id}`).isVisible(), `${id} offen (${width} px)`);
      if (width < 900) assert.ok(await page.locator(`#nav-more #${id}`).count(), "klappt im Menü-Blatt auf");
      assert.deepEqual(await axe(page), [], `${id} bei ${width} px`);
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `waagrechter Bildlauf ${width} px`);
    }
    const ueber = page.locator("#mega-ueber");
    const karten = await ueber.locator(".card:not([hidden])").evaluateAll((cs) => cs.map((c) => c.querySelector(".card-title").textContent));
    assert.deepEqual(karten, ["Begriffe erklärt", "Tour durch alle Funktionen", "Über den Ratsatlas", "Wie verlässlich sind die Angaben?",
      "Was ist neu?", "Hinweis geben", "Datenpaket (Zip)", "Verortete Vorlagen (GeoJSON)", "Datensatzbeschreibung (DCAT-AP)",
      "Feeds abonnieren und einbinden"]);
    assert.equal(await page.locator('#mega-mitmachen a[href*="bonn"]').count(), 0);
    await pruefen(s);
  }
});

test("Startfenster: „Aktuell in Wuppertal“, Vorlage öffnet den Vorgang, drei Rückwege; auf dem Telefon eingeklappt", async () => {
  let s = await oeffnen(t.browser, t.voll);
  let { page } = s;
  const block = page.locator("#detail .aktuell");
  assert.equal(await block.count(), 1, "Block „Aktuell“");
  assert.match(await block.locator("summary").textContent(), /^Aktuell in Wuppertal/);
  assert.equal(await block.evaluate((d) => d.open), true, "auf dem Desktop aufgeklappt");
  for (const liste of await block.locator(".akt-list").all()) assert.ok(await liste.locator("li").count() <= 3);
  const neu = block.locator(".akt-open");
  assert.ok(await neu.count() >= 1 && await neu.count() <= 3, "neue Vorlagen");
  assert.deepEqual(await axe(page), [], "Startfenster");
  const ref = await neu.first().getAttribute("data-open-ref");
  await neu.first().click();
  await page.waitForFunction((r) => decodeURIComponent(location.hash) === "#" + r, ref);
  assert.equal(await titel(page), "Vorgang");
  // 1. Schriftzug
  await page.click("a.brand");
  await page.waitForFunction(() => document.querySelector("#detail-heading").textContent === "Los geht's");
  assert.ok(!page.url().includes("#"), "kein Vorgang mehr in der Adresse");
  // 2. Link am Ende des Vorgangs
  await page.locator("#detail .akt-open").first().click();
  await page.waitForFunction(() => document.querySelector("#detail-heading").textContent === "Vorgang");
  await page.click("#detail .back-home button");
  await page.waitForFunction(() => document.querySelector("#detail-heading").textContent === "Los geht's");
  assert.equal(await page.locator("#detail .aktuell").evaluate((d) => d.open), true);
  // 3. Kachel „Aktuell in Wuppertal“ im Menü „Mitmachen“
  await page.locator("#detail .akt-open").first().click();
  await page.waitForFunction(() => document.querySelector("#detail-heading").textContent === "Vorgang");
  await page.click('[data-mega="mega-mitmachen"]');
  await page.click('#mega-mitmachen [data-home="aktuell"]');
  assert.equal(await page.locator("#mega-mitmachen").isHidden(), true);
  await page.waitForFunction(() => document.querySelector("#detail-heading").textContent === "Los geht's");
  assert.equal(await page.evaluate(() => document.activeElement?.closest("#aktuell") !== null), true, "Fokus auf „Aktuell“");
  await pruefen(s);
  ({ page } = s = await oeffnen(t.browser, t.voll, { width: 390, height: 844 }));
  assert.equal(await page.locator("#detail .aktuell").evaluate((d) => d.open), false, "auf dem Telefon eingeklappt");
  assert.deepEqual(await axe(page), [], "Startfenster 390 px");
  await pruefen(s);
});

test("Kennzahlen und Verfahrenswege von der Liste aus; Tour bis zum Ende ohne Schritte für fehlende Menüs", async () => {
  const s = await oeffnen(t.browser, t.voll);
  const { page } = s;
  await page.locator('.toggle[data-panel="panel-list"]').click();
  await page.locator('#panel-list [data-open-tab="stats"]').click();
  assert.ok(await page.locator("#panel-auswertung").isVisible());
  await page.keyboard.press("Escape");
  await page.locator(".tour-cta[data-tour]").click();
  await page.waitForSelector(".tour-card");
  const titles = [];
  for (let i = 0; i < 30; i++) {
    titles.push(await page.locator("#tour-title").textContent());
    const weiter = page.locator('.tour-card [data-tour-act="next"]');
    if (/Fertig|Ende|Schließen/.test(await weiter.textContent())) { await weiter.click(); break; }
    await weiter.click();
    await page.waitForTimeout(150);
  }
  await page.waitForFunction(() => !document.querySelector(".tour"));
  for (const t_ of ["Menü „Mitmachen“", "Menü „Über“"]) assert.ok(titles.includes(t_), `${t_} fehlt: ${titles.join(" | ")}`);
  for (const t_ of ["Menü „Wer entscheidet“", "Menü „Themen“", "Der Ratsassistent", "Wer entscheidet was?"]) assert.ok(!titles.includes(t_), t_);
  await pruefen(s);
});

test("Startfenster mit fester Uhr (Tag des Datenstands): „Aktuell“ zuerst, zwei Knöpfe, kurze Zeile; Unterseiten, axe bei 1440 und 390 px", async () => {
  for (const [width, height] of [[1440, 900], [390, 844]]) {
    const s = await oeffnen(t.browser, t.voll, { width, height });
    const { page } = s;
    const heute = await page.evaluate(async () => (await (await fetch("data/export/wuppertal/index.json")).json()).aktuell.heute);
    await page.clock.setFixedTime(new Date(`${heute}T10:00:00+01:00`));
    await page.reload({ waitUntil: "networkidle" });
    await page.waitForFunction(() => document.querySelector("#f-area")?.value && document.querySelector("#detail .aktuell"));
    assert.equal(await page.evaluate(() => new Intl.DateTimeFormat("sv-SE", { timeZone: "Europe/Berlin" }).format(new Date())), heute);
    const block = page.locator("#detail .aktuell");
    if (width < 900) await block.locator(":scope > summary").click();
    // Reihenfolge: „Aktuell in Wuppertal“ vor Leitsatz, Tour und Grenzen
    assert.equal(await page.evaluate(() => {
      const d = document.querySelector("#detail"), a = d.querySelector(".aktuell");
      return [".intro-lead", ".tour-cta", "details.acc"].every((sel) => a.compareDocumentPosition(d.querySelector(sel)) & Node.DOCUMENT_POSITION_FOLLOWING);
    }), true, "Aktuell zuerst");
    // Sitzungen der Testseite: 7 und 12 Tage nach dem Datenstand, die erste mit Tagesordnung
    assert.equal(await block.locator(".akt-sitzung").count(), 2);
    assert.equal(await block.locator(".akt-sitzung .akt-to").count(), 1);
    assert.match(await block.locator(".akt-sitzung").nth(1).textContent(), /Tagesordnung folgt/);
    assert.equal(await block.locator("[data-open-termine]").count(), 0, "kein „Alle Termine →“");
    assert.deepEqual(await block.locator("a.akt-cta").evaluateAll((as) => as.map((a) => a.getAttribute("href"))),
      ["naechste-sitzungen/", "neu-eingereicht/"]);
    assert.match((await block.locator(".akt-hinweis").textContent()).replace(/\s+/g, " "), /^Alle Termine auch im Ratsinformationssystem/);
    assert.equal(await block.locator("text=Termine unvollständig").count(), 0, "kein langer Hinweis im Startfenster");
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `waagrechter Bildlauf ${width} px`);
    assert.deepEqual(await axe(page), [], `Startfenster ${width} px`);
    // Unterseite „Nächste Sitzungen“
    await block.locator('a.akt-cta[href="naechste-sitzungen/"]').click();
    await page.waitForURL(/naechste-sitzungen\/$/);
    assert.equal(await page.locator("h1").textContent(), "Nächste Sitzungen");
    assert.equal(await page.locator(".akts-sitzung").count(), 2);
    assert.equal(await page.locator(".akts-to").count(), 1);
    assert.match(await page.locator("main").textContent(), /Einzelne kommende Sitzungen können fehlen/);
    assert.doesNotMatch(await page.locator("main").textContent(), /Frist für Anträge:|berechnet|Bonn/);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `waagrechter Bildlauf ${width} px`);
    assert.deepEqual(await axe(page), [], `naechste-sitzungen/ ${width} px`);
    // Unterseite „Neu eingereicht“
    await page.goto(t.voll + "neu-eingereicht/", { waitUntil: "networkidle" });
    assert.equal(await page.locator("h1").textContent(), "Neu eingereicht");
    assert.doesNotMatch(await page.locator("main").textContent(), /Bonn/);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `waagrechter Bildlauf ${width} px`);
    assert.deepEqual(await axe(page), [], `neu-eingereicht/ ${width} px`);
    await pruefen(s);
  }
});
