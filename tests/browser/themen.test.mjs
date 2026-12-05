// Zusatzthema „themenseiten“, Pilot „Verkehr und Mobilität“ (Plan vom 30.11.2026, CLAUDE.md 9) mit erfundenen
// Verkehrsvorlagen (testseite.py --themen). Geprüft: Seite thema/verkehr-und-mobilitaet/ mit sechs Strängen, Vorlagen
// der laufenden Wahlperiode und der Wahlperiode 2020–2025 eingeklappt, keine Bonner Angaben (Stadtname, OParl-Lite,
// berechnete Frist, Bürgerantrag-Link), Hinweis auf unvollständige Termine, Detailfeld eines Punkts per Tastatur;
// Übersicht thema/; axe (WCAG 2.0/2.1 A und AA) bei 1440, 1024 und 390 px, ohne waagrechten Bildlauf.
import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import { startenThemen, oeffnen, pruefen, axe, ohneOrtsteil } from "./hilfe.mjs";

let t;
before(async () => { t = await startenThemen(); });
after(async () => { await t?.stoppen(); });

const BREITEN = [[1440, 900], [1024, 768], [390, 844]];

test("Themenseite Verkehr und Mobilität: Stränge, frühere Wahlperiode, ohne Bonner Angaben, axe in drei Breiten", async () => {
  const s = await oeffnen(t.browser, t.themen + "thema/verkehr-und-mobilitaet/", { warten: false });
  const { page } = s;
  assert.equal(await page.locator("h1").textContent(), "Verkehr und Mobilität");
  const strange = await page.locator("main h3[id]").evaluateAll((hs) => hs.map((h) => h.id));
  for (const k of ["bus_bahn", "parken", "rad_fuss", "tempo", "strassen", "weitere"]) assert.ok(strange.includes(k), k);
  const text = (await page.locator("main").textContent()).replace(/\s+/g, " ");
  for (const muster of [/Neuer Radweg an der Teststraße/, /Haltestelle Testplatz barrierefrei/, /Tempo 30 vor der Testschule/,
    /Wahlperiode 2020–2025 \(1\)/, /einzelne kommende Sitzungen können fehlen/, /Hauptausschuss/]) assert.match(text, muster);
  // Bonner Angaben dürfen nicht erscheinen
  for (const muster of [/Bonn/, /OParl-Lite/, /21 Tage/, /GeschO §/, /bonn\.de/]) assert.doesNotMatch(text, muster);
  // frühere Wahlperiode eingeklappt, öffnet sich per Klick
  const frueher = page.locator("details.thema-frueher");
  assert.equal(await frueher.count(), 1);
  assert.equal(await frueher.evaluate((d) => d.open), false);
  await frueher.locator(":scope > summary").click();
  assert.match(await frueher.textContent(), /Parkplätze im Testquartier/);
  for (const [width, height] of BREITEN) {
    await page.setViewportSize({ width, height });
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1), `waagrechter Bildlauf bei ${width} px`);
    assert.deepEqual(await axe(page), [], `thema/verkehr-und-mobilitaet/ bei ${width} px`);
  }
  await ohneOrtsteil(page);
  // Zeitleiste und Detailfeld: Bild als PNG fehlt ohne Cairo (nur SVG), daher erwartet
  await pruefen(s, [/zeitleiste\.png$/]);
});

test("Übersicht thema/: Kachel Verkehr und Mobilität, axe", async () => {
  const s = await oeffnen(t.browser, t.themen + "thema/", { warten: false });
  const { page } = s;
  assert.equal(await page.locator("h1").textContent(), "Themen");
  assert.equal(await page.locator(".kachel h2 a").textContent(), "Verkehr und Mobilität");
  assert.doesNotMatch((await page.locator("main").textContent()).replace(/\s+/g, " "), /Bonn/);
  assert.deepEqual(await axe(page), [], "thema/");
  await pruefen(s);
});

test("Themenseite: Vorlagen als kompakte Zeilen, klebende Navigation mit Filter (05.12.2026), axe bei 1440 und 390 px", async () => {
  for (const [width, height] of [[1440, 900], [390, 844]]) {
    const s = await oeffnen(t.browser, t.themen + "thema/verkehr-und-mobilitaet/", { width, height, warten: false });
    const { page } = s;
    assert.equal(await page.locator("main table").count(), 0, "keine Tabelle der Vorlagen");
    const alle = await page.locator("li.vl").count();
    assert.ok(alle >= 4, `Vorlagen als Zeilen (${alle})`);
    assert.equal(await page.locator("li.vl .vl-ref a").first().evaluate((a) => a.getAttribute("href").startsWith("../../?gebiet=")), true,
      "Drucksache führt auf die Karte");
    assert.equal(await page.locator("li.vl a", { hasText: /^Karte$/ }).count(), 0, "kein eigener Link „Karte“");
    // Navigation: Stränge mit Zahl, klebend (breit: fest am Rand; schmal: sticky)
    assert.ok(await page.locator(".tn-straenge a[href='#bus_bahn'] span").count() === 1);
    const lage = await page.locator(".thema-nav").evaluate((n) => getComputedStyle(n).position);
    assert.equal(lage, width >= 1260 ? "fixed" : "sticky");
    await page.locator("#weitere").scrollIntoViewIfNeeded();
    assert.ok(await page.locator(".thema-nav").isVisible());
    assert.ok(await page.locator(".thema-nav").evaluate((n) => n.getBoundingClientRect().top < 40), "Navigation bleibt sichtbar");
    // Filter öffnet eingeklappte Abschnitte mit Treffern (frühere Wahlperiode)
    assert.equal(await page.locator(".tn-filter").isVisible(), true);
    await page.fill("#tn-suche", "Parkplätze im Testquartier");
    assert.equal(await page.locator("li.vl:visible").count(), 1);
    assert.equal(await page.locator("details.thema-frueher").evaluate((d) => d.open), true);
    assert.match(await page.locator(".tn-treffer").textContent(), new RegExp(`^1 von ${alle}$`));
    await page.fill("#tn-suche", "strasse");   // ß wie ss
    assert.ok(await page.locator("li.vl:visible").count() >= 1);
    await page.fill("#tn-suche", "");
    assert.equal(await page.locator("li.vl:visible").count(), alle - 1, "eingeklappt wie vorher");   // frühere Wahlperiode wieder zu
    assert.equal(await page.locator("details.thema-frueher").evaluate((d) => d.open), false);
    // „Mehr“ mit Grund
    await page.locator("li.vl .vl-mehr summary").first().click();
    assert.match(await page.locator("li.vl .vl-mehr").first().textContent(), /Grund:/);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1), `waagrechter Bildlauf bei ${width} px`);
    assert.deepEqual(await axe(page), [], `Zeilen und Navigation bei ${width} px`);
    await pruefen(s, [/zeitleiste\.png$/]);
  }
});
