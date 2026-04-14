"""
config.py — Kategorien, Städte und CLI-Argumente für den Herold.at Scraper

Herold.at nutzt seit ~2024 Qwik-Framework. Daten werden via q-data.json
Endpoints geladen. URL-Schema:
  Seite 1:  /gelbe-seiten/{city}/{category}/q-data.json
  Seite N:  /gelbe-seiten/{city}/{category}/seite/{N}/q-data.json

Alle Slugs wurden live gegen die Herold.at API verifiziert (April 2026).
Slugs mit Umlauten werden in build_qdata_url() automatisch URL-encoded.
"""

import argparse
from urllib.parse import quote

BASE_URL = "https://www.herold.at/gelbe-seiten"

# ---------------------------------------------------------------------------
# Kategorien: user-key -> (herold-slug, display-name)
# Alle Slugs live verifiziert — 200 OK für /gelbe-seiten/wien/{slug}/q-data.json
# ---------------------------------------------------------------------------
CATEGORIES = {
    # Gastronomie
    "restaurant":   ("restaurant",                        "Restaurants"),
    "cafe":         ("kaffeehaus",                        "Kaffeehäuser"),
    "pizzeria":     ("pizzeria",                          "Pizzerien"),
    "baeckerei":    ("bäckereien",                        "Bäckereien"),
    "konditorei":   ("konditoren-zuckerbäcker",           "Konditoreien & Zuckerbäcker"),
    "bar":          ("nachtclubs-bars",                   "Bars & Nachtclubs"),
    "catering":     ("catering",                          "Catering"),
    # Handwerker
    "elektriker":   ("elektriker",                        "Elektriker"),
    "installateur": ("installateur",                      "Installateure"),
    "tischler":     ("tischlerei",                        "Tischlereien"),
    "maler":        ("maler-anstreicher-u-lackierer",     "Maler, Anstreicher & Lackierer"),
    "dachdecker":   ("dachdecker",                        "Dachdecker"),
    "spengler":     ("spenglerei",                        "Spenglereien"),
    "fliesenleger": ("fliesen--u-plattenverlegungen",     "Fliesen- & Plattenverlegungen"),
    "bodenleger":   ("parkettbodenverlegung",             "Parkettbodenverlegung"),
    "schlosser":    ("schlosserei",                       "Schlossereien"),
    "kfz":          ("kfz-reparatur",                     "KFZ-Reparatur"),
    "zimmerer":     ("zimmereien",                        "Zimmereien"),
    "bau":          ("bauunternehmen",                    "Bauunternehmen"),
    # Lokale Händler
    "lebensmittel": ("lebensmittel-einzelhandel",         "Lebensmittel / Einzelhandel"),
    "blumen":       ("blumenhändler",                     "Blumenhändler"),
    "mode":         ("bekleidung-einzelhandel",           "Bekleidung / Einzelhandel"),
    "haushaltsware":("haushaltsartikel",                  "Haushaltsartikel"),
    "optiker":      ("optiker",                           "Optiker"),
    "apotheke":     ("apotheke",                          "Apotheken"),
}

# ---------------------------------------------------------------------------
# Städte / Regionen: user-key -> (herold-slug, display-name)
#
# Herold.at bietet Suche nach Wien (als Stadt) und nach Bundesland.
# Stadtspezifische URLs für andere Städte (Graz, Linz, ...) existieren nicht.
# Die bekannten Städte sind daher auf den jeweiligen Bundesland-Slug gemappt.
# Alle Slugs live verifiziert (April 2026).
# ---------------------------------------------------------------------------
CITIES = {
    # Wien — eigene Stadt-URL
    "wien":             ("wien",                  "Wien"),
    # Bundesländer — Stadt-Keys zeigen auf das jeweilige Bundesland
    "graz":             ("steiermark",            "Steiermark (Graz)"),
    "linz":             ("oberösterreich",        "Oberösterreich (Linz)"),
    "salzburg":         ("salzburg",              "Salzburg"),
    "innsbruck":        ("tirol",                 "Tirol (Innsbruck)"),
    "klagenfurt":       ("kärnten",               "Kärnten (Klagenfurt)"),
    "bregenz":          ("vorarlberg",            "Vorarlberg (Bregenz)"),
    "st-poelten":       ("niederösterreich",      "Niederösterreich (St. Pölten)"),
    "eisenstadt":       ("burgenland",            "Burgenland (Eisenstadt)"),
    # Direkter Zugriff nach Bundesland
    "steiermark":       ("steiermark",            "Steiermark"),
    "oberoesterreich":  ("oberösterreich",        "Oberösterreich"),
    "niederoesterreich":("niederösterreich",      "Niederösterreich"),
    "tirol":            ("tirol",                 "Tirol"),
    "kaernten":         ("kärnten",               "Kärnten"),
    "vorarlberg":       ("vorarlberg",            "Vorarlberg"),
    "burgenland":       ("burgenland",            "Burgenland"),
}


def build_qdata_url(city_slug: str, category_slug: str, page: int = 1) -> str:
    """Gibt die q-data.json URL für eine Suchanfrage zurück.
    Slugs mit Umlauten (z.B. 'bäckereien') werden automatisch URL-encoded.
    """
    city = quote(city_slug, safe="-")
    category = quote(category_slug, safe="-")
    if page <= 1:
        return f"{BASE_URL}/{city}/{category}/q-data.json"
    return f"{BASE_URL}/{city}/{category}/seite/{page}/q-data.json"


def print_categories():
    print(f"\n{'Key':<16} {'Display Name':<38} {'Herold-Slug'}")
    print("-" * 78)
    groups = [
        ("--- Gastronomie ---", ["restaurant", "cafe", "pizzeria",
                                  "baeckerei", "konditorei", "bar", "catering"]),
        ("--- Handwerker ---",  ["elektriker", "installateur", "tischler", "maler",
                                  "dachdecker", "spengler", "fliesenleger", "bodenleger",
                                  "schlosser", "kfz", "zimmerer", "bau"]),
        ("--- Lokale Händler ---", ["lebensmittel", "blumen", "mode",
                                    "haushaltsware", "optiker", "apotheke"]),
    ]
    for group_name, keys in groups:
        print(f"\n{group_name}")
        for k in keys:
            slug, name = CATEGORIES[k]
            print(f"  {k:<14} {name:<38} {slug}")
    print()


def print_cities():
    print(f"\n{'Key':<20} {'Anzeigename':<35} {'Herold-Slug'}")
    print("-" * 75)
    print("  (Wien hat eine eigene Stadt-URL; alle anderen sind Bundesland-Suchen)")
    print()
    for k, (slug, name) in CITIES.items():
        print(f"  {k:<18} {name:<35} {slug}")
    print()


def parse_args():
    parser = argparse.ArgumentParser(
        description="Herold.at Scraper — Leads für Web-Agentur Kaltakquise",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Beispiele:
  python scraper.py --category elektriker --city wien
  python scraper.py --category restaurant --city graz --max-pages 5 --excel
  python scraper.py --category maler --city linz --no-website-only
  python scraper.py --list-categories
  python scraper.py --list-cities
        """,
    )

    parser.add_argument("--category", "-c",
                        help="Kategorie-Key (siehe --list-categories)")
    parser.add_argument("--city", "-s",
                        help="Stadt-Key (siehe --list-cities)")
    parser.add_argument("--max-pages", type=int, default=0,
                        help="Maximale Seitenanzahl (0 = alle, default: 0)")
    parser.add_argument("--output", "-o", default=None,
                        help="Ausgabe-CSV-Dateiname (default: leads_{category}_{city}.csv)")
    parser.add_argument("--delay", type=float, default=1.5,
                        help="Wartezeit zwischen Seiten in Sekunden (default: 1.5)")
    parser.add_argument("--excel", action="store_true",
                        help="Zusätzlich eine .xlsx Datei speichern")
    parser.add_argument("--no-website-only", action="store_true",
                        help="Nur Betriebe ohne Website ausgeben")
    parser.add_argument("--list-categories", action="store_true",
                        help="Alle Kategorien anzeigen und beenden")
    parser.add_argument("--list-cities", action="store_true",
                        help="Alle Städte anzeigen und beenden")

    args = parser.parse_args()

    if args.list_categories:
        print_categories()
        raise SystemExit(0)

    if args.list_cities:
        print_cities()
        raise SystemExit(0)

    if not args.category:
        parser.error("--category ist erforderlich. Tipp: --list-categories zeigt alle Optionen.")
    if not args.city:
        parser.error("--city ist erforderlich. Tipp: --list-cities zeigt alle Optionen.")

    if args.category not in CATEGORIES:
        parser.error(
            f"Unbekannte Kategorie: '{args.category}'. "
            f"Verfügbare Kategorien: {', '.join(CATEGORIES.keys())}"
        )
    if args.city not in CITIES:
        parser.error(
            f"Unbekannte Stadt: '{args.city}'. "
            f"Verfügbare Städte: {', '.join(CITIES.keys())}"
        )

    if args.output is None:
        args.output = f"leads_{args.category}_{args.city}.csv"

    return args
