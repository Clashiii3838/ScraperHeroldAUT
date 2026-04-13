# Herold.at Business Lead Scraper

Ein Playwright-basierter Scraper für [herold.at](https://www.herold.at) (Österreichische Gelbe Seiten), der lokale Betriebe **ohne Website** findet — ideal für Kaltakquise einer Web-Agentur.

## Was der Scraper macht

- Durchsucht herold.at nach Betrieben einer bestimmten Kategorie in einer Stadt
- Extrahiert: Name, Telefonnummer, Adresse, Website, Herold-Profil-Link
- Markiert Betriebe **ohne Website** als primäre Leads
- Exportiert die Ergebnisse als **CSV** (und optional als **Excel** mit grüner Markierung)

---

## Installation

### 1. Repository klonen
```bash
git clone https://github.com/Clashiii3838/ScraperHeroldAUT.git
cd herold-scraper
```

### 2. Abhängigkeiten installieren
```bash
pip install -r requirements.txt
```

### 3. Playwright-Browser installieren
```bash
playwright install chromium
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

# Mit sichtbarem Browser-Fenster (für Debugging)
python scraper.py --category kfz --city innsbruck --headed
```

---

## Alle verfügbaren Optionen

| Option | Beschreibung |
|--------|-------------|
| `--category` / `-c` | Kategorie-Key (Pflichtfeld) |
| `--city` / `-s` | Stadt-Key (Pflichtfeld) |
| `--max-pages N` | Maximal N Seiten scrapen (Standard: alle) |
| `--output datei.csv` | Eigener Dateiname für die CSV-Ausgabe |
| `--delay N` | Wartezeit zwischen Seiten in Sekunden (Standard: 2.0) |
| `--excel` | Zusätzlich eine `.xlsx`-Datei speichern (mit grüner Markierung für Betriebe ohne Website) |
| `--no-website-only` | Nur Betriebe ohne Website in die Ausgabe aufnehmen |
| `--headed` | Browser-Fenster anzeigen (Debug-Modus) |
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
| `maler` | Maler & Lackierer |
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

## Verfügbare Städte

```bash
python scraper.py --list-cities
```

Wien, Graz, Linz, Salzburg, Innsbruck, Klagenfurt, Villach, Wels, Steyr, Feldkirch, Bregenz, Dornbirn, Amstetten, Klosterneuburg, Krems, St. Pölten, Wiener Neustadt, Leoben, Lienz, Eisenstadt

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
| `Kategorie` | Gewählte Kategorie |
| `Stadt` | Gewählte Stadt |
| `Herold_URL` | Link zum Herold-Profil |

Einträge ohne Website erscheinen **zuerst** in der Liste. Mit `--excel` werden sie zusätzlich grün markiert.

---

## Hinweise

- Der Scraper respektiert Rate Limits mit zufälligen Pausen zwischen Seiten
- `playwright-stealth` reduziert die Wahrscheinlichkeit einer Bot-Erkennung
- Nur für den persönlichen/geschäftlichen Gebrauch — bitte die Nutzungsbedingungen von herold.at beachten
