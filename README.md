# Herold.at Business Lead Scraper

Ein HTTP-basierter Scraper für [herold.at](https://www.herold.at) (Österreichische Gelbe Seiten), der lokale Betriebe **ohne Website** findet — ideal für Kaltakquise einer Web-Agentur.

Kein Browser erforderlich. Der Scraper ruft die JSON-Daten-Endpoints von herold.at direkt ab.

## Was der Scraper macht

- Durchsucht herold.at nach Betrieben einer bestimmten Kategorie in einer Stadt
- Extrahiert: Name, Telefonnummer, Adresse, Website, E-Mail, Herold-Profil-Link
- Markiert Betriebe **ohne Website** als primäre Leads
- Exportiert die Ergebnisse als **CSV** (und optional als **Excel** mit grüner Markierung)

---

## Installation

### 1. Repository klonen
```bash
git clone https://github.com/Clashiii3838/ScraperHeroldAUT.git
cd ScraperHeroldAUT
```

### 2. Abhängigkeiten installieren
```bash
pip install -r requirements.txt
```

---

## Verwendung

### Grundlegende Verwendung
```bash
python scraper.py --category KATEGORIE --city STADT
```

### Beispiele

```bash
# Elektriker in Wien scrapen
python scraper.py --category elektriker --city wien

# Restaurants in Graz, maximal 5 Seiten
python scraper.py --category restaurant --city graz --max-pages 5

# Tischler in Linz — nur Betriebe OHNE Website ausgeben
python scraper.py --category tischler --city linz --no-website-only

# Maler in Salzburg — CSV + Excel exportieren
python scraper.py --category maler --city salzburg --excel
```

---

## Alle verfügbaren Optionen

| Option | Beschreibung |
|--------|-------------|
| `--category` / `-c` | Kategorie-Key (Pflichtfeld) |
| `--city` / `-s` | Stadt-Key (Pflichtfeld) |
| `--max-pages N` | Maximal N Seiten scrapen (Standard: alle) |
| `--output datei.csv` | Eigener Dateiname für die CSV-Ausgabe |
| `--delay N` | Wartezeit zwischen Seiten in Sekunden (Standard: 1.5) |
| `--excel` | Zusätzlich eine `.xlsx`-Datei speichern (mit grüner Markierung für Betriebe ohne Website) |
| `--no-website-only` | Nur Betriebe ohne Website in die Ausgabe aufnehmen |
| `--list-categories` | Alle verfügbaren Kategorien anzeigen |
| `--list-cities` | Alle verfügbaren Städte anzeigen |

---

## Verfügbare Kategorien

```bash
python scraper.py --list-categories
```

| Key | Kategorie |
|-----|-----------|
| `restaurant` | Restaurants & Wirtshäuser |
| `cafe` | Cafés & Kaffeehäuser |
| `pizzeria` | Pizzerien |
| `fastfood` | Imbiss & Fast Food |
| `baeckerei` | Bäckereien |
| `konditorei` | Konditoreien & Patisserien |
| `bar` | Bars & Pubs |
| `catering` | Catering |
| `elektriker` | Elektriker |
| `installateur` | Installateure |
| `tischler` | Tischler & Schreiner |
| `maler` | Maler, Anstreicher & Lackierer |
| `dachdecker` | Dachdecker |
| `spengler` | Spengler |
| `fliesenleger` | Fliesenleger |
| `bodenleger` | Boden- & Parkettleger |
| `schlosser` | Schlossereien |
| `kfz` | KFZ-Werkstätten |
| `zimmerer` | Zimmermeister |
| `bau` | Bauunternehmen |
| `lebensmittel` | Lebensmittelgeschäfte |
| `blumen` | Blumengeschäfte |
| `mode` | Bekleidungsgeschäfte |
| `haushaltsware` | Haushaltsartikel |
| `spielzeug` | Spielzeuggeschäfte |
| `optiker` | Optiker |
| `apotheke` | Apotheken |

---

## Verfügbare Städte / Regionen

```bash
python scraper.py --list-cities
```

> **Hinweis:** Herold.at bietet nur für Wien eine stadtspezifische Suche an. Alle anderen Einträge liefern Ergebnisse für das gesamte Bundesland.

| Key | Sucht in |
|-----|----------|
| `wien` | Wien |
| `graz` | Steiermark (inkl. Graz) |
| `linz` | Oberösterreich (inkl. Linz) |
| `salzburg` | Salzburg |
| `innsbruck` | Tirol (inkl. Innsbruck) |
| `klagenfurt` | Kärnten (inkl. Klagenfurt) |
| `bregenz` | Vorarlberg (inkl. Bregenz) |
| `st-poelten` | Niederösterreich (inkl. St. Pölten) |
| `eisenstadt` | Burgenland (inkl. Eisenstadt) |
| `steiermark` | Steiermark |
| `oberoesterreich` | Oberösterreich |
| `niederoesterreich` | Niederösterreich |
| `tirol` | Tirol |
| `kaernten` | Kärnten |
| `vorarlberg` | Vorarlberg |
| `burgenland` | Burgenland |

---

## Ausgabe

Die CSV-Datei wird im aktuellen Verzeichnis gespeichert: `leads_{kategorie}_{stadt}.csv`

### Spalten in der Ausgabe

| Spalte | Beschreibung |
|--------|-------------|
| `Hat_Website` | `Ja` oder `Nein` |
| `Name` | Firmenname |
| `Telefon` | Telefonnummer |
| `Adresse` | Straße, PLZ, Ort |
| `Website` | Website-URL (falls vorhanden) |
| `Email` | E-Mail-Adresse (falls vorhanden) |
| `Kategorie` | Gewählte Kategorie |
| `Stadt` | Gewählte Stadt |
| `Herold_URL` | Link zum Herold-Profil |

Einträge ohne Website erscheinen **zuerst** in der Liste. Mit `--excel` werden sie zusätzlich grün markiert.

---

## Hinweise

- Der Scraper respektiert Rate Limits mit zufälligen Pausen zwischen Seiten
- Nur für den persönlichen/geschäftlichen Gebrauch — bitte die Nutzungsbedingungen von herold.at beachten
