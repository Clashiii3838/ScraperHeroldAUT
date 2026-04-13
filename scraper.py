"""
scraper.py — Herold.at Business Lead Scraper
Findet österreichische Betriebe ohne/mit schlechter Website für Kaltakquise.

Verwendung:
  python scraper.py --category elektriker --city wien
  python scraper.py --category restaurant --city graz --max-pages 5 --excel
  python scraper.py --list-categories
"""

from __future__ import annotations

import asyncio
import json
import random
import re
import sys
import time
from pathlib import Path

# Force UTF-8 output so German umlauts display correctly on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import pandas as pd
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

try:
    from playwright_stealth import Stealth
    HAS_STEALTH = True
except ImportError:
    HAS_STEALTH = False

from config import CATEGORIES, CITIES, build_url, parse_args

# ---------------------------------------------------------------------------
# Konstanten
# ---------------------------------------------------------------------------
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:123.0) Gecko/20100101 Firefox/123.0",
]

LISTING_SELECTORS = [
    "article",
    "[data-testid*='company']",
    "[data-testid*='result']",
    ".company-entry",
    ".search-result",
    ".listing-item",
    "li[class*='result']",
    "div[class*='entry']",
]

PHONE_BUTTON_SELECTORS = [
    "button:has-text('RUFNUMMER')",
    "button:has-text('Rufnummer')",
    "button:has-text('Nummer anzeigen')",
    "button:has-text('Tel.')",
    "[data-testid*='phone-reveal']",
    "[aria-label*='Rufnummer']",
]

BLOCKED_DOMAINS = {
    "herold.at", "google.com", "google.at", "maps.google",
    "apple.com", "facebook.com", "instagram.com", "twitter.com",
    "linkedin.com", "yelp.com", "tripadvisor.com", "booking.com",
    "foursquare.com", "youtube.com", "wikipedia.org",
}


# ---------------------------------------------------------------------------
# Hilfsfunktionen
# ---------------------------------------------------------------------------

def jitter(base: float, variance: float = 0.5) -> float:
    return max(0.5, base + random.uniform(-variance, variance))


def clean_phone(raw: str) -> str:
    phone = raw.replace("tel:", "").replace("Tel:", "").strip()
    phone = re.sub(r"\s+", " ", phone)
    return phone


def is_external_website(href: str) -> bool:
    if not href or not href.startswith("http"):
        return False
    for blocked in BLOCKED_DOMAINS:
        if blocked in href:
            return False
    return True


def extract_json_ld(html_content: str) -> list[dict]:
    results = []
    for match in re.finditer(
        r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        html_content, re.DOTALL | re.IGNORECASE
    ):
        try:
            data = json.loads(match.group(1))
            if isinstance(data, list):
                results.extend(data)
            elif isinstance(data, dict):
                results.append(data)
        except json.JSONDecodeError:
            pass
    return results


# ---------------------------------------------------------------------------
# Seitenzahl erkennen
# ---------------------------------------------------------------------------

async def get_total_pages(page) -> int:
    title = await page.title()
    match = re.search(r'[Ss]eite\s+\d+\s*/\s*(\d+)', title)
    if match:
        return int(match.group(1))

    # Fallback: Pagination-Elemente im DOM suchen
    try:
        pagination_text = await page.inner_text(
            "nav[aria-label*='Pagination'], .pagination, [class*='pagination']",
            timeout=3000,
        )
        match = re.search(r'/\s*(\d+)', pagination_text)
        if match:
            return int(match.group(1))
    except Exception:
        pass

    return 1


# ---------------------------------------------------------------------------
# Listing-Container finden
# ---------------------------------------------------------------------------

async def find_listing_container(page):
    for selector in LISTING_SELECTORS:
        try:
            await page.wait_for_selector(selector, timeout=5000)
            cards = await page.query_selector_all(selector)
            if len(cards) >= 3:
                return selector, cards
        except PlaywrightTimeoutError:
            continue
    return None, []


# ---------------------------------------------------------------------------
# Einzelnes Listing extrahieren
# ---------------------------------------------------------------------------

async def extract_listing(card, page, category_name: str, city_name: str) -> dict | None:
    result = {
        "Hat_Website": "Nein",
        "Name": "",
        "Telefon": "",
        "Adresse": "",
        "Website": "",
        "Kategorie": category_name,
        "Stadt": city_name,
        "Herold_URL": "",
    }

    # --- JSON-LD (zuverlässigste Quelle) ---
    card_html = await card.inner_html()
    json_ld_items = extract_json_ld(card_html)
    ld_data = {}
    for item in json_ld_items:
        if isinstance(item, dict) and item.get("@type") in (
            "LocalBusiness", "Organization", "Restaurant", "Store",
            "AutoRepair", "HomeAndConstructionBusiness",
        ):
            ld_data = item
            break

    # Name
    if ld_data.get("name"):
        result["Name"] = ld_data["name"].strip()
    else:
        for sel in ["h2", "h3", "h4", "[class*='name']", "[data-testid*='name']"]:
            try:
                el = await card.query_selector(sel)
                if el:
                    text = (await el.inner_text()).strip()
                    if text and len(text) > 2:
                        result["Name"] = text
                        break
            except Exception:
                pass

    if not result["Name"]:
        return None  # Kein Name = kein valides Listing

    # Herold-URL
    try:
        link = await card.query_selector("a[href*='/gelbe-seiten/']")
        if link:
            href = await link.get_attribute("href")
            if href:
                result["Herold_URL"] = (
                    href if href.startswith("http") else f"https://www.herold.at{href}"
                )
    except Exception:
        pass

    # Website (vor Telefon, weil manche Buttons nachladen)
    if ld_data.get("url") and is_external_website(ld_data["url"]):
        result["Website"] = ld_data["url"]
    else:
        try:
            links = await card.query_selector_all("a[href]")
            for link in links:
                href = await link.get_attribute("href") or ""
                if is_external_website(href):
                    result["Website"] = href
                    break
        except Exception:
            pass

    result["Hat_Website"] = "Ja" if result["Website"] else "Nein"

    # Telefon
    if ld_data.get("telephone"):
        result["Telefon"] = clean_phone(ld_data["telephone"])
    else:
        # Erst Reveal-Button klicken falls vorhanden
        for btn_sel in PHONE_BUTTON_SELECTORS:
            try:
                btn = await card.query_selector(btn_sel)
                if btn:
                    await btn.click()
                    await page.wait_for_timeout(int(random.uniform(300, 800)))
                    break
            except Exception:
                pass

        try:
            tel_link = await card.query_selector("a[href^='tel:']")
            if tel_link:
                raw = await tel_link.get_attribute("href") or ""
                result["Telefon"] = clean_phone(raw)
            else:
                # Text-Fallback: Nummer im Text suchen
                text = await card.inner_text()
                phone_match = re.search(
                    r'(\+43|0043|0)[1-9][\d\s/\-]{6,15}', text
                )
                if phone_match:
                    result["Telefon"] = re.sub(r'\s+', ' ', phone_match.group(0)).strip()
        except Exception:
            pass

    # Adresse
    if ld_data.get("address"):
        addr = ld_data["address"]
        if isinstance(addr, dict):
            parts = [
                addr.get("streetAddress", ""),
                addr.get("postalCode", ""),
                addr.get("addressLocality", ""),
            ]
            result["Adresse"] = ", ".join(p for p in parts if p).strip()
        elif isinstance(addr, str):
            result["Adresse"] = addr.strip()
    else:
        for sel in [
            "[itemprop='address']", "address", "[class*='address']",
            "[data-testid*='address']",
        ]:
            try:
                el = await card.query_selector(sel)
                if el:
                    text = (await el.inner_text()).strip()
                    text = re.sub(r'\s+', ' ', text)
                    if text and len(text) > 4:
                        result["Adresse"] = text
                        break
            except Exception:
                pass

    return result


# ---------------------------------------------------------------------------
# Haupt-Scraping-Funktion
# ---------------------------------------------------------------------------

async def scrape(
    category_key: str,
    city_key: str,
    max_pages: int = 0,
    delay: float = 2.0,
    headed: bool = False,
) -> list[dict]:

    category_slug, category_name = CATEGORIES[category_key]
    city_slug, city_name = CITIES[city_key]

    results = []
    request_count = 0

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=not headed)
        context = await browser.new_context(
            user_agent=random.choice(USER_AGENTS),
            viewport={"width": 1280, "height": 900},
            locale="de-AT",
            extra_http_headers={
                "Accept-Language": "de-AT,de;q=0.9,en;q=0.8",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            },
        )
        page = await context.new_page()

        if HAS_STEALTH:
            await Stealth().apply_stealth_async(page)
        else:
            print("[Hinweis] playwright-stealth nicht installiert — ohne Stealth-Modus.")

        # Erste Seite laden
        url = build_url(city_slug, category_slug, 1)
        print(f"\nLade: {url}")

        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        except Exception as e:
            print(f"[Fehler] Konnte Seite nicht laden: {e}")
            await browser.close()
            return results

        # Cookie-Banner wegklicken falls vorhanden
        for cookie_sel in [
            "button:has-text('Alle akzeptieren')",
            "button:has-text('Akzeptieren')",
            "button:has-text('Accept')",
            "#onetrust-accept-btn-handler",
            "[aria-label*='accept']",
        ]:
            try:
                btn = await page.query_selector(cookie_sel)
                if btn:
                    await btn.click()
                    await page.wait_for_timeout(1000)
                    break
            except Exception:
                pass

        total_pages = await get_total_pages(page)
        if max_pages > 0:
            total_pages = min(total_pages, max_pages)

        print(f"Gefundene Seiten: {total_pages} | Kategorie: {category_name} | Stadt: {city_name}\n")

        for page_num in range(1, total_pages + 1):
            if page_num > 1:
                url = build_url(city_slug, category_slug, page_num)
                print(f"Seite {page_num}/{total_pages}: {url}")
                try:
                    await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                except PlaywrightTimeoutError:
                    print(f"[Warnung] Timeout auf Seite {page_num}, überspringe...")
                    continue
                except Exception as e:
                    print(f"[Fehler] Seite {page_num}: {e}")
                    # Exponential Backoff
                    for wait in [10, 30, 60]:
                        print(f"  Warte {wait}s und versuche erneut...")
                        await asyncio.sleep(wait)
                        try:
                            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                            break
                        except Exception:
                            continue
                    else:
                        continue
            else:
                print(f"Seite 1/{total_pages}")

            selector, cards = await find_listing_container(page)
            if not cards:
                print(f"  [Warnung] Keine Listings auf Seite {page_num} gefunden.")
                print(f"  Seiten-Titel: {await page.title()}")
                continue

            print(f"  {len(cards)} Listings gefunden...")

            page_results = []
            for i, card in enumerate(cards):
                try:
                    data = await extract_listing(card, page, category_name, city_name)
                    if data:
                        page_results.append(data)
                except Exception as e:
                    print(f"  [Warnung] Fehler bei Listing {i+1}: {e}")
                    continue

            has_website = sum(1 for r in page_results if r["Hat_Website"] == "Ja")
            no_website = len(page_results) - has_website
            print(f"  Extrahiert: {len(page_results)} | Mit Website: {has_website} | Ohne: {no_website}")
            results.extend(page_results)

            request_count += 1

            # Längere Pause alle 50 Requests
            if request_count % 50 == 0:
                pause = random.uniform(15, 30)
                print(f"\n[Rate Limiting] Pause {pause:.0f}s nach {request_count} Requests...\n")
                await asyncio.sleep(pause)
            elif page_num < total_pages:
                await asyncio.sleep(jitter(delay))

        await browser.close()

    return results


# ---------------------------------------------------------------------------
# Ausgabe: CSV + Excel
# ---------------------------------------------------------------------------

def save_results(
    results: list[dict],
    output_path: str,
    save_excel: bool = False,
    no_website_only: bool = False,
):
    if not results:
        print("\nKeine Ergebnisse zum Speichern.")
        return

    df = pd.DataFrame(results, columns=[
        "Hat_Website", "Name", "Telefon", "Adresse",
        "Website", "Kategorie", "Stadt", "Herold_URL",
    ])

    # Remove duplicates (same listing can appear on multiple pages)
    before = len(df)
    df = df.drop_duplicates(subset=["Name", "Adresse"], keep="first")
    df = df.drop_duplicates(subset=["Name", "Telefon"], keep="first")
    removed = before - len(df)
    if removed:
        print(f"[Info] {removed} doppelte Einträge entfernt.")

    if no_website_only:
        df = df[df["Hat_Website"] == "Nein"]

    # Sortierung: Ohne Website zuerst, dann alphabetisch nach Name
    df = df.sort_values(["Hat_Website", "Name"], ascending=[True, True])
    df = df.reset_index(drop=True)

    # CSV (utf-8-bom für korrekte Umlaute in Excel)
    df.to_csv(output_path, index=False, encoding="utf-8-sig")
    print(f"\nCSV gespeichert: {output_path}")

    # Excel
    if save_excel:
        xlsx_path = str(Path(output_path).with_suffix(".xlsx"))
        with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Leads")
            ws = writer.sheets["Leads"]

            # Spaltenbreiten anpassen
            col_widths = {
                "A": 12, "B": 35, "C": 18, "D": 40,
                "E": 45, "F": 20, "G": 15, "H": 50,
            }
            for col, width in col_widths.items():
                ws.column_dimensions[col].width = width

            # Grüne Markierung für Zeilen ohne Website
            from openpyxl.styles import PatternFill
            green_fill = PatternFill(
                start_color="C6EFCE", end_color="C6EFCE", fill_type="solid"
            )
            for row_idx, hat_website in enumerate(df["Hat_Website"], start=2):
                if hat_website == "Nein":
                    for col_idx in range(1, 9):
                        ws.cell(row=row_idx, column=col_idx).fill = green_fill

        print(f"Excel gespeichert: {xlsx_path}")


# ---------------------------------------------------------------------------
# Zusammenfassung
# ---------------------------------------------------------------------------

def print_summary(results: list[dict], output_path: str):
    total = len(results)
    no_website = sum(1 for r in results if r["Hat_Website"] == "Nein")
    with_website = total - no_website

    print("\n" + "=" * 50)
    print("ERGEBNIS ZUSAMMENFASSUNG")
    print("=" * 50)
    print(f"  Gesamt gefunden:     {total}")
    print(f"  Ohne Website:        {no_website}  <-- primäre Leads")
    print(f"  Mit Website:         {with_website}")
    print(f"  Ausgabe:             {output_path}")
    print("=" * 50)

    if no_website > 0:
        print(f"\nTipp: {no_website} Betriebe haben keine Website — "
              f"ideal für Kaltakquise!\n")


# ---------------------------------------------------------------------------
# Einstiegspunkt
# ---------------------------------------------------------------------------

def main():
    args = parse_args()

    print(f"\nHerold.at Scraper gestartet")
    print(f"Kategorie : {CATEGORIES[args.category][1]}")
    print(f"Stadt     : {CITIES[args.city][1]}")
    print(f"Max Seiten: {'alle' if args.max_pages == 0 else args.max_pages}")
    print(f"Output    : {args.output}")

    if not HAS_STEALTH:
        print("\n[Hinweis] Für bessere Ergebnisse: pip install playwright-stealth\n")

    start_time = time.time()

    results = asyncio.run(scrape(
        category_key=args.category,
        city_key=args.city,
        max_pages=args.max_pages,
        delay=args.delay,
        headed=args.headed,
    ))

    elapsed = time.time() - start_time
    print(f"\nScraping abgeschlossen in {elapsed:.0f}s")

    save_results(
        results,
        output_path=args.output,
        save_excel=args.excel,
        no_website_only=args.no_website_only,
    )

    print_summary(results, args.output)


if __name__ == "__main__":
    main()
