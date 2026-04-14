"""
scraper.py — Herold.at Business Lead Scraper (API-basiert, kein Browser)

Herold.at nutzt Qwik-Framework. Listings werden via q-data.json Endpoints
als serialisierter Objekt-Graph geladen. Dieser Scraper ruft die Endpoints
direkt ab und dekodiert das Qwik-Format ohne Browser.

Verwendung:
  python scraper.py --category elektriker --city wien
  python scraper.py --category maler --city graz --max-pages 5 --excel
  python scraper.py --list-categories
"""

from __future__ import annotations

import json
import random
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

from config import CATEGORIES, CITIES, build_qdata_url, parse_args

# Force UTF-8 output so German umlauts display correctly on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# ---------------------------------------------------------------------------
# Konstanten
# ---------------------------------------------------------------------------

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
]

# Domains die nicht als "eigene Website" zählen
BLOCKED_DOMAINS = {
    "herold.at", "google.com", "google.at", "maps.google",
    "apple.com", "facebook.com", "instagram.com", "twitter.com", "x.com",
    "linkedin.com", "yelp.com", "tripadvisor.com", "booking.com",
    "foursquare.com", "youtube.com", "wikipedia.org", "wko.at",
}

# Keys die ein Business-Listing-Objekt eindeutig identifizieren
LISTING_REQUIRED_KEYS = frozenset({"name", "address", "contacts", "slug", "sid"})


# ---------------------------------------------------------------------------
# Qwik q-data.json Decoder
# ---------------------------------------------------------------------------

def _deref1(val: object, objs: list) -> object:
    """Löst einen einzelnen Qwik-Referenz-String (base36-Index) auf."""
    if isinstance(val, str):
        try:
            idx = int(val, 36)
            if 0 <= idx < len(objs):
                return objs[idx]
        except (ValueError, OverflowError):
            pass
    return val


def _deref(val: object, objs: list, depth: int = 5) -> object:
    """Rekursiver Qwik-Decoder — löst Referenzen bis zur angegebenen Tiefe auf."""
    if depth <= 0:
        return val
    resolved = _deref1(val, objs)
    if resolved is val:
        return val
    if isinstance(resolved, dict):
        return {k: _deref(v, objs, depth - 1) for k, v in resolved.items()}
    if isinstance(resolved, list):
        return [_deref(v, objs, depth - 1) for v in resolved]
    return _deref(resolved, objs, depth - 1)


def _find_pagination(objs: list) -> dict | None:
    """Sucht das Pagination-Objekt in _objs (hat Keys currentPage, totalPages etc.)."""
    pagination_keys = frozenset({"currentPage", "totalPages", "totalItems", "pageSize"})
    for obj in objs:
        if isinstance(obj, dict) and pagination_keys.issubset(set(obj.keys())):
            return obj
    return None


def _find_listings(objs: list) -> list[dict]:
    """Extrahiert alle Business-Listing-Objekte aus _objs."""
    return [
        obj for obj in objs
        if isinstance(obj, dict) and LISTING_REQUIRED_KEYS.issubset(set(obj.keys()))
    ]


# ---------------------------------------------------------------------------
# HTTP-Fetch mit Retry
# ---------------------------------------------------------------------------

def fetch_qdata(url: str, ua: str, retries: int = 3) -> dict | None:
    headers = {
        "User-Agent": ua,
        "Accept": "application/json, */*",
        "Accept-Language": "de-AT,de;q=0.9,en;q=0.8",
        "Referer": "https://www.herold.at/",
    }
    req = urllib.request.Request(url, headers=headers)
    last_err = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                if resp.status == 200:
                    return json.loads(resp.read().decode("utf-8"))
                print(f"  [HTTP {resp.status}] {url}")
                return None
        except urllib.error.HTTPError as e:
            if e.code == 404:
                print(f"  [404] URL nicht gefunden: {url}")
                return None
            last_err = e
            wait = 5 * (attempt + 1)
            print(f"  [HTTP {e.code}] Versuch {attempt+1}/{retries}, warte {wait}s...")
            time.sleep(wait)
        except Exception as e:
            last_err = e
            wait = 5 * (attempt + 1)
            print(f"  [Fehler] {e} — Versuch {attempt+1}/{retries}, warte {wait}s...")
            time.sleep(wait)
    print(f"  [Aufgegeben] {url}: {last_err}")
    return None


# ---------------------------------------------------------------------------
# Listing-Parsing
# ---------------------------------------------------------------------------

def _is_real_website(url: str) -> bool:
    if not isinstance(url, str) or not url.startswith("http"):
        return False
    return not any(blocked in url.lower() for blocked in BLOCKED_DOMAINS)


def _format_phone(raw: str) -> str:
    """Normalisiert die Herold-Telefonnummer (Format: '43 1 1234567' → '+43 1 1234567')."""
    if not isinstance(raw, str):
        return ""
    raw = raw.strip()
    if not raw:
        return ""
    # Herold liefert "43 ..." ohne führendes +
    if raw and not raw.startswith("+") and not raw.startswith("0"):
        raw = "+" + raw
    return re.sub(r"\s+", " ", raw)


def parse_listing(
    raw: dict,
    objs: list,
    category_name: str,
    city_name: str,
) -> dict | None:
    d = lambda v, depth=4: _deref(v, objs, depth)

    name = d(raw.get("name", ""), 2)
    if not isinstance(name, str) or not name.strip():
        return None
    name = name.strip()

    slug = d(raw.get("slug", ""), 2)
    herold_url = (
        f"https://www.herold.at/gelbe-seiten/{slug}/"
        if isinstance(slug, str) and slug
        else ""
    )

    # Adresse
    addr_raw = d(raw.get("address", {}), 1)
    adresse = ""
    if isinstance(addr_raw, dict):
        street = d(addr_raw.get("street", ""), 2)
        zip_obj = d(addr_raw.get("zip", {}), 1)
        city_obj = d(addr_raw.get("city", {}), 1)
        zip_name = d(zip_obj.get("name", ""), 2) if isinstance(zip_obj, dict) else ""
        city_name_addr = d(city_obj.get("name", ""), 2) if isinstance(city_obj, dict) else ""
        parts = [p for p in [street, zip_name, city_name_addr] if isinstance(p, str) and p.strip()]
        adresse = ", ".join(parts)

    # Contacts
    contacts_raw = d(raw.get("contacts", []), 1)
    telefon = ""
    website = ""
    email = ""

    if isinstance(contacts_raw, list):
        for c_ref in contacts_raw:
            c = d(c_ref, 3)
            if not isinstance(c, dict):
                continue
            ctype = d(c.get("type", ""), 2)
            cval = d(c.get("value", ""), 2)
            if not isinstance(ctype, str) or not isinstance(cval, str):
                continue
            if ctype == "PHONE" and not telefon:
                telefon = _format_phone(cval)
            elif ctype == "URL" and not website and _is_real_website(cval):
                website = cval
            elif ctype == "EMAIL" and not email and "@" in cval:
                email = cval

    return {
        "Hat_Website": "Ja" if website else "Nein",
        "Name": name,
        "Telefon": telefon,
        "Adresse": adresse,
        "Website": website,
        "Email": email,
        "Kategorie": category_name,
        "Stadt": city_name,
        "Herold_URL": herold_url,
    }


# ---------------------------------------------------------------------------
# Haupt-Scraping-Funktion
# ---------------------------------------------------------------------------

def scrape(
    category_key: str,
    city_key: str,
    max_pages: int = 0,
    delay: float = 1.5,
) -> list[dict]:

    category_slug, category_name = CATEGORIES[category_key]
    city_slug, city_name = CITIES[city_key]
    ua = random.choice(USER_AGENTS)

    results: list[dict] = []
    request_count = 0

    # --- Erste Seite laden, um Gesamtseitenzahl zu ermitteln ---
    url1 = build_qdata_url(city_slug, category_slug, 1)
    print(f"\nLade: {url1}")
    data = fetch_qdata(url1, ua)
    if data is None:
        print("[Fehler] Konnte erste Seite nicht laden. URL stimmt nicht oder Seite existiert nicht.")
        print(f"  Tipp: Prüfe ob https://www.herold.at/gelbe-seiten/{city_slug}/{category_slug}/ existiert.")
        return results

    objs = data.get("_objs", [])
    pagination = _find_pagination(objs)
    if pagination:
        def _safe_int(val, default):
            try:
                return int(val)
            except (TypeError, ValueError):
                return default
        total_pages = _safe_int(_deref(pagination.get("totalPages", 1), objs, 2), 1) or 1
        total_items = _safe_int(_deref(pagination.get("totalItems", 0), objs, 2), 0)
        print(f"Gefunden: {total_items} Einträge auf {total_pages} Seiten | "
              f"Kategorie: {category_name} | Stadt: {city_name}\n")
    else:
        total_pages = 1
        print(f"Keine Pagination gefunden, nehme 1 Seite an.\n")

    if max_pages > 0:
        total_pages = min(total_pages, max_pages)

    # --- Seite 1 auswerten ---
    listings = _find_listings(objs)
    page_results = []
    for raw in listings:
        entry = parse_listing(raw, objs, category_name, city_name)
        if entry:
            page_results.append(entry)
    has_web = sum(1 for r in page_results if r["Hat_Website"] == "Ja")
    print(f"Seite 1/{total_pages}: {len(page_results)} Listings "
          f"(mit Website: {has_web} | ohne: {len(page_results)-has_web})")
    results.extend(page_results)
    request_count += 1

    # --- Weitere Seiten ---
    for page_num in range(2, total_pages + 1):
        jitter = random.uniform(-0.3, 0.3)
        time.sleep(max(0.5, delay + jitter))

        # Längere Pause alle 50 Requests
        if request_count % 50 == 0:
            pause = random.uniform(15, 30)
            print(f"\n[Rate Limiting] Pause {pause:.0f}s nach {request_count} Requests...\n")
            time.sleep(pause)

        url = build_qdata_url(city_slug, category_slug, page_num)
        data = fetch_qdata(url, ua)
        if data is None:
            print(f"  [Warnung] Seite {page_num} konnte nicht geladen werden, überspringe.")
            continue

        objs = data.get("_objs", [])
        listings = _find_listings(objs)
        page_results = []
        for raw in listings:
            entry = parse_listing(raw, objs, category_name, city_name)
            if entry:
                page_results.append(entry)

        has_web = sum(1 for r in page_results if r["Hat_Website"] == "Ja")
        print(f"Seite {page_num}/{total_pages}: {len(page_results)} Listings "
              f"(mit Website: {has_web} | ohne: {len(page_results)-has_web})")
        results.extend(page_results)
        request_count += 1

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
        "Website", "Email", "Kategorie", "Stadt", "Herold_URL",
    ])

    # Duplikate entfernen — nur nach Name+Adresse, da leere Telefonnummern
    # bei drop_duplicates(Name, Telefon) verschiedene Firmen fälschlich entfernen würden
    before = len(df)
    df = df.drop_duplicates(subset=["Name", "Adresse"], keep="first")
    removed = before - len(df)
    if removed:
        print(f"[Info] {removed} doppelte Einträge entfernt.")

    if no_website_only:
        df = df[df["Hat_Website"] == "Nein"]

    # Sortierung: Ohne Website zuerst, dann alphabetisch
    df = df.sort_values(["Hat_Website", "Name"], ascending=[True, True])
    df = df.reset_index(drop=True)

    # CSV (utf-8-bom für korrekte Umlaute in Excel)
    df.to_csv(output_path, index=False, encoding="utf-8-sig")
    print(f"\nCSV gespeichert: {output_path}")

    # Excel
    if save_excel:
        xlsx_path = str(Path(output_path).with_suffix(".xlsx"))
        with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Leads", startrow=1)
            ws = writer.sheets["Leads"]

            col_widths = {
                "A": 12, "B": 35, "C": 18, "D": 40,
                "E": 45, "F": 30, "G": 20, "H": 15, "I": 55,
            }
            for col, width in col_widths.items():
                ws.column_dimensions[col].width = width

            from openpyxl.styles import PatternFill, Font, Alignment
            num_cols = len(df.columns)

            # --- Branding-Zeile (Zeile 1) ---
            ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=num_cols)
            brand_cell = ws.cell(row=1, column=1)
            brand_cell.value = "Arik Digital"
            brand_cell.font = Font(bold=True, size=13, color="FFFFFF", name="Calibri")
            brand_cell.fill = PatternFill(start_color="1A1A2E", end_color="1A1A2E", fill_type="solid")
            brand_cell.alignment = Alignment(horizontal="center", vertical="center")
            ws.row_dimensions[1].height = 22

            # --- Grüne Färbung für Einträge ohne Website ---
            green_fill = PatternFill(
                start_color="C6EFCE", end_color="C6EFCE", fill_type="solid"
            )
            for row_idx, hat_website in enumerate(df["Hat_Website"], start=3):
                if hat_website == "Nein":
                    for col_idx in range(1, num_cols + 1):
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

    print(f"\nHerold.at Scraper gestartet (API-Modus)")
    print(f"Kategorie : {CATEGORIES[args.category][1]}")
    print(f"Stadt     : {CITIES[args.city][1]}")
    print(f"Max Seiten: {'alle' if args.max_pages == 0 else args.max_pages}")
    print(f"Output    : {args.output}")

    start_time = time.time()

    results = scrape(
        category_key=args.category,
        city_key=args.city,
        max_pages=args.max_pages,
        delay=args.delay,
    )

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
