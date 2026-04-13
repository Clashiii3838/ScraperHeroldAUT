"""
config.py — Kategorien, Städte und CLI-Argumente für den Herold.at Scraper
"""

import argparse

# ---------------------------------------------------------------------------
# Kategorien: user-key -> (herold-slug, display-name)
# ---------------------------------------------------------------------------
CATEGORIES = {
    # Gastronomie
    "restaurant":   ("restaurants-wirtshaeuser",    "Restaurants & Wirtshäuser"),
    "cafe":         ("cafes-kaffeehaeuser",          "Cafés & Kaffeehäuser"),
    "pizzeria":     ("pizzerien",                    "Pizzerien"),
    "fastfood":     ("imbiss-fastfood",              "Imbiss & Fast Food"),
    "baeckerei":    ("baeckereien",                  "Bäckereien"),
    "konditorei":   ("konditoreien",                 "Konditoreien & Patisserien"),
    "bar":          ("bars-pubs",                    "Bars & Pubs"),
    "catering":     ("catering",                     "Catering"),
    # Handwerker
    "elektriker":   ("elektriker",                   "Elektriker"),
    "installateur": ("installateur",                 "Installateure"),
    "tischler":     ("tischler",                     "Tischler & Schreiner"),
    "maler":        ("maler-lackierer",              "Maler & Lackierer"),
    "dachdecker":   ("dachdecker",                   "Dachdecker"),
    "spengler":     ("spengler",                     "Spengler"),
    "fliesenleger": ("fliesenleger",                 "Fliesenleger"),
    "bodenleger":   ("bodenleger",                   "Boden- & Parkettleger"),
    "schlosser":    ("schlossereien",                "Schlossereien"),
    "kfz":          ("kfz-werkstaetten",             "KFZ-Werkstätten"),
    "zimmerer":     ("zimmermeister",                "Zimmermeister"),
    "bau":          ("bauunternehmen",               "Bauunternehmen"),
    # Lokale Händler
    "lebensmittel": ("lebensmittelgeschaefte",       "Lebensmittelgeschäfte"),
    "blumen":       ("blumengeschaefte",             "Blumengeschäfte"),
    "mode":         ("bekleidungsgeschaefte",        "Bekleidungsgeschäfte"),
    "haushaltsware":("haushaltsartikel",             "Haushaltsartikel"),
    "spielzeug":    ("spielzeuggeschaefte",          "Spielzeuggeschäfte"),
    "optiker":      ("optiker",                      "Optiker"),
    "apotheke":     ("apotheken",                    "Apotheken"),
}

# ---------------------------------------------------------------------------
# Städte: user-key -> (herold-slug, display-name)
# ---------------------------------------------------------------------------
CITIES = {
    "wien":             ("wien",                "Wien"),
    "graz":             ("graz",                "Graz"),
    "linz":             ("linz",                "Linz"),
    "salzburg":         ("salzburg",            "Salzburg"),
    "innsbruck":        ("innsbruck",           "Innsbruck"),
    "klagenfurt":       ("klagenfurt",          "Klagenfurt"),
    "villach":          ("villach",             "Villach"),
    "wels":             ("wels",                "Wels"),
    "steyr":            ("steyr",               "Steyr"),
    "feldkirch":        ("feldkirch",           "Feldkirch"),
    "bregenz":          ("bregenz",             "Bregenz"),
    "dornbirn":         ("dornbirn",            "Dornbirn"),
    "amstetten":        ("amstetten",           "Amstetten"),
    "klosterneuburg":   ("klosterneuburg",      "Klosterneuburg"),
    "krems":            ("krems-an-der-donau",  "Krems an der Donau"),
    "st-poelten":       ("st-poelten",          "St. Pölten"),
    "wiener-neustadt":  ("wiener-neustadt",     "Wiener Neustadt"),
    "leoben":           ("leoben",              "Leoben"),
    "lienz":            ("lienz",               "Lienz"),
    "eisenstadt":       ("eisenstadt",          "Eisenstadt"),
}

BASE_URL = "https://www.herold.at/gelbe-seiten"


def build_url(city_slug: str, category_slug: str, page: int = 1) -> str:
    url = f"{BASE_URL}/{city_slug}/{category_slug}/"
    if page > 1:
        url += f"?page={page}"
    return url


def print_categories():
    print(f"\n{'Key':<16} {'Display Name':<35} {'Herold-Slug'}")
    print("-" * 75)
    groups = [
        ("--- Gastronomie ---", ["restaurant", "cafe", "pizzeria", "fastfood",
                                  "baeckerei", "konditorei", "bar", "catering"]),
        ("--- Handwerker ---",  ["elektriker", "installateur", "tischler", "maler",
                                  "dachdecker", "spengler", "fliesenleger", "bodenleger",
                                  "schlosser", "kfz", "zimmerer", "bau"]),
        ("--- Lokale Händler ---", ["lebensmittel", "blumen", "mode", "haushaltsware",
                                    "spielzeug", "optiker", "apotheke"]),
    ]
    for group_name, keys in groups:
        print(f"\n{group_name}")
        for k in keys:
            slug, name = CATEGORIES[k]
            print(f"  {k:<14} {name:<35} {slug}")
    print()


def print_cities():
    print(f"\n{'Key':<20} {'Display Name':<25} {'Herold-Slug'}")
    print("-" * 65)
    for k, (slug, name) in CITIES.items():
        print(f"  {k:<18} {name:<25} {slug}")
    print()


def parse_args():
    parser = argparse.ArgumentParser(
        description="Herold.at Scraper — Leads für Web-Agentur Kaltakquise",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Beispiele:
  python scraper.py --category elektriker --city wien
  python scraper.py --category restaurant --city graz --max-pages 5 --excel
  python scraper.py --category tischler --city linz --no-website-only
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
    parser.add_argument("--delay", type=float, default=2.0,
                        help="Wartezeit zwischen Seiten in Sekunden (default: 2.0)")
    parser.add_argument("--headed", action="store_true",
                        help="Browser-Fenster anzeigen (Debug-Modus)")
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
