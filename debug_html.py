"""
debug_html.py — Fängt Network-Requests ab um den Herold.at API-Endpoint zu finden
"""
import asyncio
import json
from playwright.async_api import async_playwright

URL = "https://www.herold.at/gelbe-seiten/wien/maler-lackierer/"

captured_responses = []

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        )
        page = await context.new_page()

        # --- Network-Logging ---
        interesting_keywords = [
            "api", "search", "listing", "result", "company",
            "business", "gelbe", "suggest", "query", "data", "graphql"
        ]

        async def handle_response(response):
            url = response.url
            url_lower = url.lower()
            if any(kw in url_lower for kw in interesting_keywords):
                ct = response.headers.get("content-type", "")
                if "json" in ct or "graphql" in ct:
                    try:
                        data = await response.json()
                        captured_responses.append({"url": url, "status": response.status, "data": data})
                        print(f"\n[API] {response.status} {url}")
                        preview = json.dumps(data, ensure_ascii=False)[:500]
                        print(f"  Preview: {preview}")
                    except Exception as e:
                        print(f"\n[API] {response.status} {url} (JSON parse fehler: {e})")
                else:
                    print(f"[REQ] {response.status} {url} [{ct[:40]}]")

        page.on("response", handle_response)
        # --- Ende Network-Logging ---

        print(f"Lade: {URL}\n")
        await page.goto(URL, wait_until="domcontentloaded", timeout=30000)

        # Cookie banner
        for sel in ["button:has-text('Alle akzeptieren')", "button:has-text('Akzeptieren')", "#onetrust-accept-btn-handler"]:
            try:
                btn = await page.query_selector(sel)
                if btn:
                    await btn.click()
                    await page.wait_for_timeout(1000)
                    print(f"Cookie-Banner geklickt: {sel}")
                    break
            except:
                pass

        # Warten bis alle Netzwerk-Requests abgeschlossen (Listings geladen)
        print("\nWarte auf networkidle...")
        try:
            await page.wait_for_load_state("networkidle", timeout=15000)
        except:
            print("networkidle Timeout — fahre trotzdem fort")

        await page.wait_for_timeout(3000)  # Extra-Puffer für späte API-Calls

        print(f"\nPage title: {await page.title()}")
        print(f"Page URL: {page.url}")

        # --- DOM-Analyse nach vollständigem Rendering ---
        print("\n=== SELEKTOR-TESTS (nach networkidle) ===")
        candidates = [
            "article",
            "[data-testid*='company']",
            "[data-testid*='result']",
            "[data-testid*='listing']",
            "[class*='company']",
            "[class*='listing']",
            "[class*='result']",
            "[class*='card']",
            "[class*='entry']",
            "[class*='item']",
            "li[class*='company']",
            "li[class*='listing']",
            "[itemtype*='LocalBusiness']",
            "[itemtype*='Organization']",
        ]
        for sel in candidates:
            try:
                els = await page.query_selector_all(sel)
                if els:
                    print(f"  {sel!r}: {len(els)} Treffer")
                    if len(els) >= 2 and sel in ("article", "li[class*='listing']", "li[class*='company']"):
                        for el in els[:3]:
                            t = await el.inner_text()
                            print(f"    → {t[:150]!r}")
            except Exception as e:
                print(f"  {sel!r}: FEHLER {e}")

        # Dump der Seite nach vollständigem Rendering
        body = await page.content()
        with open("debug_page.html", "w", encoding="utf-8") as f:
            f.write(body)
        print(f"\nSeite gespeichert: debug_page.html ({len(body):,} Zeichen)")

        # --- Zusammenfassung der API-Calls ---
        print(f"\n=== ZUSAMMENFASSUNG: {len(captured_responses)} JSON-API-Responses abgefangen ===")
        for i, r in enumerate(captured_responses):
            print(f"\n[{i+1}] {r['status']} {r['url']}")
            print(f"  Keys: {list(r['data'].keys()) if isinstance(r['data'], dict) else type(r['data']).__name__}")

        # Speichere alle API-Responses für Analyse
        with open("debug_api_responses.json", "w", encoding="utf-8") as f:
            json.dump(captured_responses, f, ensure_ascii=False, indent=2)
        print("\nAlle API-Responses gespeichert: debug_api_responses.json")

        await browser.close()

asyncio.run(main())
