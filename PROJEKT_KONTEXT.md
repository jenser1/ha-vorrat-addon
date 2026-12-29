# 🥫 Vorratsverwaltung – Projekt-Kontext für Claude Code

## Überblick
Home Assistant Add-on für Haushalts-Vorratsverwaltung mit Rezepten, Einkaufslisten und Web-Import.

**GitHub:** https://github.com/jenser1/ha-vorrat-addon
**Aktuelle Version:** 2.2.0

---

## Tech-Stack
- **Backend:** Python 3.11 + Flask + SQLAlchemy
- **Frontend:** Jinja2 Templates + Inline CSS
- **Datenbank:** SQLite unter `/share/vorratsverwaltung/vorrat.db`
- **Container:** Python 3.11 Alpine (kein HA Base Image)
- **PDF:** pdfplumber
- **Web-Scraping:** requests + BeautifulSoup

---

## Verzeichnisstruktur
```
ha-vorrat-addon/
├── config.yaml          # HA Add-on Konfiguration
├── Dockerfile
├── run.sh               # Startskript
├── hacs.json
├── SECURITY.md
├── README.md
├── ROADMAP.md           # Öffentliche Roadmap (feste Reihenfolge, mit Jens abgestimmt) – beim Release nachziehen
├── CHANGELOG.md         # Änderungen je Version – HA zeigt sie beim Update an (Format: "## X.Y.Z")
├── .gitattributes       # CHANGELOG.md immer mit LF (sonst greift HAs Regex nicht)
├── repository.json      # HA-Repository-Metadaten (name, url, maintainer)
├── icon.png / logo.png  # Add-on-Icon (Store/Seitenleiste) + Logo (Infoseite/README)
└── app/
    ├── app.py           # Flask-App (alle Routen & Logik)
    ├── translations.py  # DE/EN/FR/ES Übersetzungen
    ├── requirements.txt
    ├── static/          # Icons, manifest.json, scan.js (Barcode-Scanner), zuordnen.js (Produkt-Auswahl), zxing-0.21.3.min.js + zxing-LICENSE.txt
    └── templates/
        ├── base.html              # Layout, Bottom-Nav, Themes
        ├── index.html             # Produktübersicht mit Stepper
        ├── produkt_form.html      # Neues Produkt anlegen
        ├── produkt_detail.html    # Produktseite: Überblick + EIN Bearbeiten-Formular
        ├── _produkt_felder.html   # Include: Grundfelder (Neu + Produktseite)
        ├── _scanner.html          # Include: Kamerabild, Meldung, Foto-Aufnahme für static/scan.js
        ├── einkauf_uebersicht.html # Einkaufslisten-Übersicht
        ├── einkauf.html           # Einkaufsliste Detail
        ├── scan_station.html      # Scan-Station: Modus wählen, jeder Scan bucht sofort
        ├── rezepte.html           # Rezeptübersicht
        ├── rezept_detail.html     # Rezept mit Vorrat-Abgleich
        ├── rezept_form.html       # Rezept anlegen/bearbeiten
        ├── rezept_pdf_import.html # PDF-Upload & Extraktion
        ├── rezept_web_import.html # Web-Import
        ├── grocy_import.html      # Import aus Grocy: verbinden, Vorschau, Bericht
        └── einstellungen.html     # Sprache, Währung, Theme
```

---

## Datenbank-Modelle

```python
Produkt: id, name, menge, einheit, mindestmenge, lagerort,
         kategorie, mhd, angebrochen, gebinde, erstellt,
         notiz, bild, barcode, kcal, eiweiss, fett, kohlenhydrate,
         angebrochen_prozent, eingefroren, einfrierdatum, herkunft,
         behaelter, markierung, eingekocht, einkochdatum
         (alle Konservierungs-/Zusatzspalten: nur per Raw-SQL, nicht im ORM)
         inhalt (Float, Inhalt je Einheit, z.B. 500), inhalt_einheit (g|kg|ml|l|Stück)
         (normale ORM-Spalten + ALTER-TABLE-Migration; bei g/kg/ml/l immer leer)
         preis (Float, je Einheit – bei g also je g; Eingabe/Anzeige je kg/l über preis_je/preis_faktor),
         liste_id (Geschäft = EinkaufsListe.id, NULL = Ziel-Liste aus den Einstellungen) – gelten fürs ganze Produkt,
         NUR über kaufdaten_setzen() schreiben (alle Zeilen); Ziel eines Eintrags: ziel_liste(p), Preis:
         preis_fuer_eintrag(p, einheit), zurück vom Listeneintrag: preis_am_produkt_merken(e, vorher); Gesamtpreis je Zeile:
         produkt_wert(p) (auf Cent, Anbruch zählt voll); Löschen einer Liste setzt liste_id zurück (SQLite vergibt IDs neu)
         barcode = immer der erste aus ProduktBarcode (nur noch für ältere App-Versionen)

ProduktBarcode: id, produkt_id, code, bezeichnung, menge (je Scan, Einheit des Produkts; NULL = automatisch)
                – beliebig viele je Produkt, Kopie an jeder Zeile (MHD, Lagerort)

GrocyZuordnung: id, grocy_id, grocy_erstellt, produkt_id, name, einheit, importiert – schon übernommene
                Grocy-Produkte, damit ein zweiter Import nichts doppelt anlegt

ZutatZuordnung: id, begriff (normalisierter Zutatenname, UNIQUE), produkt_name
                ("" = Zutat nicht aus dem Vorrat prüfen) – gemerkte 🔗-Zuordnung, gilt für alle Rezepte

EinkaufsListe: id, name, erstellt,
               ha_todo_entity ("" = kein Abgleich) – abgeglichene To-do-Liste in HA, je To-do-Liste höchstens eine Liste

Einkaufsliste: id, liste_id, name, menge, einheit,
               einzelpreis, erledigt, in_bestand,
               position, hinzugefuegt,
               produkt_id (Integer, optional, ohne Fremdschlüssel; seit 2.0.5, PR #12 von Wambo86) – verknüpftes
               Produkt; Migration einkauf_produkte_verknuepfen() verknüpft alte Einträge einmalig per Namen

Rezept: id, name, beschreibung, anleitung, portionen,
        kategorie, quell_url, erstellt,
        vorbereitungszeit, kochzeit, gesamtzeit (Minuten, optional; normale ORM-Spalten + ALTER-TABLE-Migration wie quell_url),
        zuletzt_gekocht (Date), koch_zaehler (Integer, 0) – „🍳 Gekocht“,
        anlaesse (Text, kommagetrennt, z. B. "Herbst,Weihnachten,Party") – Saison & Anlass;
        feste Auswahl in ANLAESSE, eigene Anlässe ohne Datum; Property anlass_liste, Filter |anlass
        bild (VARCHAR 200, "") – Rezeptfoto rezept_<id>.<ext> in BILDER_DIR (neben den Produktbildern);
        Property bild_version (mtime, gegen Browser-Cache), Route /rezept/<id>/bild

RezeptZutat: id, rezept_id, name, menge, einheit

Einstellungen: id, sprache, waehrung, theme (light|dark|ha|glas – THEMES), farbe (FARBEN), kalender_entity,
               timer_notify (notify-Dienst, "" = keiner), timer_text (Vorlage, "" = Standard),
               mindest_auto_liste (Bool) – unter Mindestmenge beim Ausbuchen automatisch auf die Liste,
               scan_liste_id (None = älteste Liste) – Ziel-Liste für Scans und automatische Einträge,
               ha_todo_einbuchen (Bool) – in HA abgehakt → einbuchen, für alle abgeglichenen Listen,
               scan_modus_hand / scan_modus_kamera ("" = Kachel der Scan-Station, sonst fester Modus je Eingabeweg),
               ki_task_entity (ai_task.* für den Foto-Import, "" = bevorzugter KI-Dienst von HA)

HaTodoZuordnung: id, eintrag_id (UNIQUE, Einkaufsliste.id), entity_id (To-do-Liste), uid (HA-To-do-uid),
               erledigt_stand, text_stand – zuletzt abgeglichener Stand für den 3-Wege-Vergleich (#7)

ScanQuelle: id, name (UNIQUE: quelle aus vorrat_scan bzw. ESPHome-Gerätename), modus ("" = wie gesendet, sonst
            aus|ein|liste fest), zuletzt, esphome (Bool, über esphome.barcode_scanned gesehen) – Scanner über HA, beim
            ersten Scan von selbst angelegt (höchstens SCAN_QUELLEN_MAX)

Stammdaten: id, typ (lagerort/kategorie/einheit), name, ist_frost
            (UNIQUE: typ + name) – verwaltbare Listen
            (ist_frost: Lagerort = Gefrierfach ❄️, nur per Raw-SQL)

Essensplan: id, datum, mahlzeit (fruehstueck/mittag/abend),
            rezept_id, freitext, personen, erstellt, cal_synced_at
            (UNIQUE: datum + mahlzeit)
```

---

## Wichtige Besonderheiten

### SQLAlchemy Cache Problem
Neue Spalten (angebrochen, gebinde) werden von SQLAlchemy
nicht automatisch erkannt. Lösung: direkt per sqlite3 lesen:
```python
_conn = sqlite3.connect(DB_PATH)
_rows = _conn.execute("SELECT id, angebrochen, gebinde FROM produkt").fetchall()
_conn.close()
_angebrochen_ids = set(r[0] for r in _rows if r[1])
_gebinde_map = {r[0]: int(r[2] or 0) for r in _rows}
```

### HA Ingress
Die App läuft hinter HA Ingress (Pfad-Prefix).
Lösung: ReverseProxied Middleware + immer url_for() nutzen,
nie hardcodierte Pfade!
Auf dem Handy läuft sie in der **Home-Assistant-App** (Companion) als Seitenleisten-Eintrag
(„In der Seitenleiste anzeigen“). Panel-Pfad = `/<slug>` (lokal `/local_vorratsverwaltung`,
aus dem Store `/<8-Zeichen-Hash>_vorratsverwaltung` – je Installation anders, in Doku nie fest
eintragen). „Zum Startbildschirm“ im Browser greift nicht (Seite läuft im Ingress-iframe, der
Browser nimmt das HA-Manifest) → README empfiehlt HA-App + Android-Verknüpfung bzw.
iOS-Kurzbefehl `homeassistant://navigate/<pfad>`.

### Benennung in Home Assistant (seit 2026.2)
Add-ons heißen in der HA-Oberfläche „Apps“: **Einstellungen → Apps → App-Store → ⋮ → Repositories**.
Technisch unverändert (config.yaml, repository.json, /addons-API) – nur Menünamen in Doku anpassen.

### CSRF-Schutz
Token pro Session (`csrf_token()`). `before_request` prüft POST/PUT/PATCH/DELETE;
`after_request` injiziert automatisch ein `<input name="_csrf">` in jedes POST-Formular –
kein Template muss es selbst setzen. AJAX/JSON sendet es per `X-CSRF-Token`-Header
(Meta-Tag in base.html). `SECRET_KEY`: ENV oder persistenter Zufallsschlüssel
(`.secret_key` neben der DB), kein hartkodierter Default.
Session-Cookie: `SameSite=Lax` + `HttpOnly`.

### SSRF-Schutz & Härtung (seit 1.7.1)
Jeder Abruf einer fremden URL (Web-Import, Open-Food-Facts-Bild) läuft über
`_get_sicher()` → `url_sicher()`: nur http/https zu **öffentlichen** IPs; Loopback, private
Netze, Link-Local, IPv4-in-IPv6 (`::ffff:127.0.0.1`) und HA-interne Hostnamen
(`supervisor`, `*.local`, …) sind gesperrt – **jeder Redirect wird einzeln geprüft**
(`allow_redirects=False`). `seite_laden()` streamt mit 5-MB-Limit (`MAX_SEITE_BYTES`).
Neue Abrufe fremder URLs IMMER über `_get_sicher()`/`seite_laden()`, nie direkt `requests.get`.
Einzige Ausnahme: `grocy_get()` (Grocy steht im Heimnetz): nur feste `/api`-Pfade, keine Redirects, 20-MB-Limit,
`grocy_host_pruefen()` sperrt Supervisor, Loopback und Link-Local; Antworttexte werden nie angezeigt.
Weitere Regeln: notify-Dienstname gegen `NOTIFY_DIENST_RE` (`^[a-z0-9_]+$`, landet im API-Pfad),
Nachrichtenvorlagen per `str.replace` statt `str.format` (Format-String-Injection),
Eingabelängen begrenzt (Text-Import 200 KB, URL 2000 Zeichen).

### Gebinde-Funktion
Produkte können eine Gebindegröße haben (z.B. 12 für 12er-Kiste).
In der Übersicht: zwei Stepper (Kiste und Einzeln).
Werte werden per direktem SQL gespeichert/geladen (nicht ORM).

### Packungsinhalt & Vorrat-Abgleich
- `menge` zählt weiter Packungen/Dosen; `inhalt` sagt, wie viel in **einer** Einheit steckt.
  Eine angebrochene Packung zählt mit ihrem Rest: `menge - 1 + angebrochen_prozent/100`
  (`produkt_bestaende()` liefert je Vergleichs-Einheit, z.B. `{'packung': 2.6, 'g': 1300}`).
- Einheiten: `einheit_basis()` → Masse g, Volumen ml, Anzahl Stück; Behälter (Packung, Dose …)
  nur über `inhalt` umrechenbar. EL/TL (`_LOEFFEL`: 15/5) werden je nach Produkt in ml oder g
  umgerechnet (Näherung 1 EL ≈ 15 ml ≈ 15 g); ohne ml-/g-Bestand – und Prise, Msp. usw. immer –
  „kleine Menge“ → vorhanden, sobald etwas da ist.
- `rezept_abgleich(rezept, faktor)` ist die **eine** Quelle für Rezeptseite, „Fehlende Zutaten
  hinzufügen“ (`rezept_zur_liste`, auch Essensplan) und „verwendet in Rezepten“. Gleicher
  Produktname an mehreren Lagerorten = eine Gruppe; Bedarf mehrerer Zutaten fürs selbe
  Produkt wird summiert; Fehlmenge geht in Produkt-Einheit auf die Liste (Packungen aufgerundet).
- Namensvergleich (`produkt_fuer_zutat`): gemerkte Zuordnung > sicherer Treffer (gleiches Wort,
  Synonym `_ZUTAT_SYNONYME`, Grundwort mit neutraler Vorsilbe `_NEUTRALE_VORSILBEN`:
  Weizen|mehl, Schlag|sahne) > **unsicher** (Kokos|milch ↔ Milch, Tomaten → Tomaten|mark).
  Unsicher wird ❓ angezeigt und zur Sicherheit eingekauft, bis per 🔗 bestätigt.
  Wasser/Leitungswasser (`_IMMER_DA`) wird nie als fehlend gemeldet.

### „🍳 Gekocht“ – Zutaten abbuchen
- `koch_abbuchung(rezept, faktor, ohne)` plant auf Basis von `rezept_abgleich()` (schreibt nichts);
  dieselbe Funktion liefert die Vorschau (`GET /rezept/<id>/gekocht/vorschau`, per fetch in den
  Dialog) und die Buchung (`POST /rezept/<id>/gekocht`). Status je Zutat: abbuchen, teilweise,
  fehlt (auch ❓ unsicher), pruefen (Einheit nicht umrechenbar), klein, ignoriert, abgewaehlt.
- Abgewählt = `angeboten` − `zutat` (Checkboxen der Vorschau) – so gilt eine Zutat ohne Häkchen-
  Angebot nie versehentlich als abgewählt.
- Reihenfolge je Produktgruppe: angebrochene Zeile zuerst, dann frühestes MHD. Packung/Dose/Stück
  bleiben ganz, der Rest steckt im Anbruch (`_zeile_neu`: menge + angebrochen + angebrochen_prozent,
  so dass `produkt_bestaende()` genau den Rest ergibt); g/kg/ml/l werden einfach weniger.
  Keine 15-%-Regel wie beim Schieberegler – es wird exakt gerechnet (Prozent als Ganzzahl).
- Ergebnis (Anzeige, Einkauf, Rückgängig) liegt nur im Speicher (`_KOCH_ERGEBNISSE`, Token in der
  URL `?gekocht=…`, max. 30). Rückgängig setzt nur Produkte zurück, deren Stand noch dem nach der
  Buchung entspricht. `?kochen=<Personen>&von=essensplan&woche=N` öffnet den Dialog (Essensplaner).
- `Rezept.zuletzt_gekocht` (Date) + `koch_zaehler` (Integer) – ORM-Spalten + ALTER-TABLE-Migration.

### Portionen-Umrechner (Rezeptseite)
- `?portionen=<n>` (sonst `?kochen=`, sonst die des Rezepts) → `koch_portionen()` → faktor für
  `rezept_abgleich()`; jeder Eintrag hat `menge` (umgerechnet). Anzeige über Filter `|menge(einheit)`
  (`menge_anzeige`: g/ml ab 100 ganzzahlig, kg/l mit Komma, sonst Brüche ¼ ⅓ ½ ⅔ ¾).
- Der Umrechner (− / Zahl / +) holt per fetch die Rezeptseite neu und tauscht `#rz-abgleich` und
  `#koch-zutaten-inhalt` aus – keine zweite Rechnung im JavaScript. Gekocht-/Essensplan-Dialog und
  „Fehlende Zutaten hinzufügen“ (verstecktes Feld `portionen`) übernehmen die Zahl.
- Einkaufsliste: `einkauf_runden()` – Stück/Packung/Dose … ganz aufgerundet, g/ml genau.

### Erscheinungsbild (base.html)
- `data-theme` bleibt immer light|dark (davon hängen die Dunkel-Regeln ab), `data-skin` = ha|glas.
- **ha:** Skript direkt nach `<body>` liest per `window.parent.getComputedStyle(document.documentElement)`
  die HA-Theme-Variablen (Ingress-iframe = gleiche Adresse wie HA) und setzt `--bg`, `--card`,
  `--primary`, Rundung, `--lovelace-background` … auf `body`; Hell/Dunkel aus der Helligkeit von
  `--primary-background-color`; MutationObserver übernimmt Theme-Wechsel live. Halbtransparente
  HA-Karten → `data-glas` (Weichzeichner, feste `--flaeche` für Dialoge/Kochmodus).
  Außerhalb von HA: Hell/Dunkel nach `prefers-color-scheme`.
  Kontrastprüfung (seit 2.0.4, PR #11 von redfox1921): Text unter 4,5:1 und Akzentfarben unter 3:1
  (`MIN_AKZENT`) werden angepasst – das HA-Standard-Theme soll dabei aussehen wie in HA.
- **glas:** Farbverlauf aus `--primary` (color-mix), Karten rgba + backdrop-filter,
  Abschnittsüberschriften `.card-header .card-title` in Großbuchstaben mit Linie.
- Karten nutzen `--card-radius` / `--card-shadow` (Standard 16px / leichter Schatten).

### Rezeptfotos
- Upload im Rezeptformular (`enctype=multipart`), Web-Import übernimmt schema.org `image` bzw.
  `og:image` (Haken „Foto der Webseite übernehmen“, Feld `bild_url`) → `rezept_bild_aus_formular()`.
- Download nur über `bild_herunterladen()` (= `_get_sicher`, 5 MB); Bildtyp per `bild_endung()` an
  den ersten Bytes (jpg/png/gif/webp), nie am Dateinamen.

---

## Features

### ✅ Implementiert
- Produktverwaltung mit MHD, Mindestmenge, Lagerort, Kategorie
- Mehrere MHD je Produkt (seit 2.0.4, PR #9 von redfox1921): je MHD eine eigene `produkt`-Zeile, keine neue Tabelle
  - `_gruppen_schluessel()` = Name + Einheit → Mindest- und Gesamtmenge über alle Zeilen (gruppen_summen,
    unter_mindest_gruppen; auch Einkauf „Auto“ und Sensor)
  - `_zeilen_schluessel()` = zusätzlich Lagerort + Konservierung → was die Übersicht zu EINER Zeile zusammenfasst;
    Aktionen wirken auf die Zeile mit dem frühesten MHD, MHD-Badges öffnen die einzelne Zeile
  - Scan mit anderem MHD: produkt_zeile_fuer_mhd() legt die neue Zeile an (nur gleicher Ort/gleiche Konservierung)
- Farbränder: rot (abgelaufen/unter Minimum), orange (Warnung/angebrochen)
- Angebrochen-Status mit orangem Rahmen
- Produktseite (Klick auf Namen) = EINZIGER Platz zum Bearbeiten (Wunsch des Users):
  oben Überblick + Schnell-Aktionen (+/−, Anbruch-Regler), darunter EIN Formular „✏️ Bearbeiten“
  (alle Grundfelder + Konservierung + Bild + Nährwerte + Notiz, multipart) → POST /produkt/<id>/bearbeiten
  - Grundfelder als Include `_produkt_felder.html` – gemeinsam mit „Neues Produkt“ (produkt_form.html)
  - GET /produkt/<id>/bearbeiten leitet nur noch auf /produkt/<id>#bearbeiten (alte Lesezeichen)
  - Kein ✏️-Knopf mehr in der Übersicht; alte Routen /detail-speichern und /tiefkuehl entfernt
  - „Speichern & zur Übersicht“ → `uebersicht_url(id)`: zuletzt benutzter Filter (session["filter"],
    gesetzt in index()) + Sprung zur Zeile `#p<id>` (scroll-margin + kurze Markierung per :target)
  - Bild/Nährwerte/Notiz nur übernehmen, wenn das Feld im Formular steht (alter Tab löscht nichts)
  - JS-Schutz: ungespeicherte Formular-Änderungen → Rückfrage vor +/−, Anbruch, OFF, Wegnavigieren
  - Route /produkt/<id>, Bild /produkt/<id>/bild
  - Bild-Upload nach BILDER_DIR (/share/vorratsverwaltung/bilder), send_from_directory
  - Open Food Facts: /produkt/<id>/off-suche (Namenssuche) + /off-import (per Barcode/code)
    openfoodfacts_suche() nutzt search.openfoodfacts.org (Fallback /cgi/search.pl)
- Barcode-Scan (seit 2.0.0, Grundlage PR #5 von redfox1921) – Scan-Box auf „Neues Produkt“ und 📷-Knopf an der
  Suche der Übersicht. Scanner für alle Seiten: static/scan.js (`barcodeScanner(beiCode, beiEintippen,
  optionen)`) + Include _scanner.html; die Seiten selbst regeln nur, was mit dem erkannten Code passiert.
  optionen.dauer (Scan-Station): Live-Kamera bleibt offen, ein Code zählt erst wieder nach 2 s außer Bild:
  - Wege: Scanner der Companion-App über den External Bus des HA-Frontends (`bar_code/scan`;
    `window.top.externalBus` wird nur während des Scans umgeleitet – interne, undokumentierte Schnittstelle),
    Live-Kamera (BarcodeDetector, sonst ZXing; nur mit HTTPS), Foto-Scan (ZXing, auch über http://),
    Handscanner/Tastatur ins EAN-Feld (Enter = Suchen)
  - ZXing liegt lokal in app/static (kein fremdes Skript im HA-Origin) und wird erst bei Bedarf geladen
  - GET /api/barcode/<code>: erst eigener Vorrat (barcode_varianten: UPC-A = EAN-13 mit führender 0), sonst
    openfoodfacts_abrufen(); POST /api/barcode/<id>/zubuchen (AJAX mit X-CSRF-Token)
  - GET /api/barcode/<code>/vorrat (Übersicht): nur eigener Vorrat, ohne OFF und unabhängig vom Filter; ein
    Treffer je Übersichtszeile (_zeilen_schluessel). 1 Treffer → Produktseite, mehrere → Auswahl, keiner →
    /produkt/neu?barcode=<code> (schlägt dort sofort nach)
  - scan_zubuchmenge(): beim Barcode eingetragene Menge > Packung/Stück → 1, g/kg/ml/l → ganze Packung aus OFF
    (off_inhalt_parsen(gesamt=True), Multipacks über _off_stueckzahl, Tausenderpunkte über _off_zahl)
  - off_bild_speichern(): OFF-Bild über bild_herunterladen() (SSRF-geschützt), Typ per bild_endung()
  - Import aus Grocy (ab 2.2.0, /grocy-import): grocy_abrufen() holt alles einmal, die Daten liegen 1 h nur im
    Arbeitsspeicher (GROCY_VORSCHAU), der API-Schlüssel nirgends. grocy_plan(daten, form) rechnet Vorschau UND Import
    (schreibt nichts), grocy_uebernehmen(plan) führt ihn in EINER Transaktion aus – darin nie Helfer mit eigenem
    Commit oder eigener Verbindung zum Schreiben benutzen (SQLite-Sperre). Vorher db_sicherung_anlegen() →
    sicherungen/, die letzten 5. Umrechnung in Grocy: 1 from_qu = factor to_qu. Ein offener Rest von 0,5 Packung
    wird 1 Packung mit 50 % Füllstand. Preis/Geschäft aus products_last_purchased (sonst Bestand), nur wo noch leer. Geprüft gegen Daten der Grocy-Demo 4.8.1
  - Mehrere Barcodes je Produkt (ab 2.2.0): Tabelle ProduktBarcode, NUR über barcodes_von(p) (alle Zeilen der
    Gruppe, ohne Doppelte) / barcodes_setzen(p, liste) (schreibt alle Zeilen der Gruppe + Produkt.barcode, ohne
    Commit); suchen über produkte_mit_barcode(code) – liefert alle Zeilen des Produkts. db_migrieren() ergänzt
    bei jedem Start fehlende Einträge aus Produkt.barcode. Wer Produkte direkt anlegt (Tests), ruft danach
    barcodes_setzen() oder db_migrieren() auf, sonst findet ein Scan sie nicht
  - Produktseite: Liste in _produkt_felder.html (`{% if produkt %}`, Felder bc_code/bc_text/bc_menge je Zeile, Marker
    bc_liste) → barcodes_aus_formular(). „Neues Produkt“ hat weiter EIN Feld (id f-barcode, vom Scan gefüllt) →
    barcode_aus_formular(). barcode_doppelt_hinweis(p, codes) warnt, wenn ein anderes Produkt den Code hat
  - „Vorhandenem Produkt zuordnen“ (seit 2.0.5): static/zuordnen.js (`produktAuswahl(box, opt)` = Suchliste,
    `barcodeZuordnen(url, id, melden)`) auf Übersicht, „Neues Produkt“ und Einkaufsliste.
    GET /api/produkte/auswahl (produkte_auswahl(): ein Eintrag je Name + Einheit, Vertreter = älteste frische
    Zeile); POST /api/barcode/<code>/zuordnen ergänzt den Barcode beim Produkt (keine Rückfrage mehr)
  - Übersichtssuche: `<tr data-barcode>` (alle Codes, durch Leerzeichen getrennt); findet Teil-EAN und UPC/EAN mit führenden Nullen; Enter bei genau
    einem Treffer öffnet das Produkt, Enter mit ganzer EAN ohne Treffer sucht im ganzen Vorrat (codeSuchen)
- Angebrochen-Balken auf der Detailseite: Füllstand-Schieberegler (angebrochen_prozent)
  - Route /produkt/<id>/anbruch (aktion=start/stop/set); unter 15 % → menge-1, angebrochen=0
  - farbige Füll-Div (orange, <15 % rot), Slider transparent darüber (WebKit-tauglich)
- Konservierung (❄️ Einfrieren / 🥫 Einkochen): Reste/Garten-Ernte haltbar machen
  - Im Produktformular (Neu + Produktseite): Auswahl "Konservierung" (Keine/eingefroren/eingekocht)
    blendet Herkunft/Behälter/Kennzeichnung/Art/Datum/Verbrauchen-bis ein
    (konserv_effektives_mhd, konservierung_felder_speichern); Buttons → /produkt/neu?konserv=…
    „Verbrauchen bis“ geleert → kein Datum (mhd = None)
  - mhd = "Verbrauchen bis" = Datum + Richtwert (monate_addieren; EINFRIER_RICHTWERT bzw. EINKOCH_RICHTWERT)
  - Spalten eingefroren/einfrierdatum/eingekocht/einkochdatum/herkunft/behaelter/markierung
  - Kennzeichnung als Pille + ❄️/🥫-Badge in der Übersicht; Herkunft-Filter
  - eingefroren = Flag ODER Lagerort ist Gefrierfach (abgeleitet), aber nicht wenn eingekocht
  - Produktseite zeigt Tiefkühl/Eingekocht, Datum, Kennzeichnung, Behälter im Kopf; bearbeitet wird im Formular
  - Lagerorte als Gefrierfach markierbar (Stammdaten.ist_frost, Route /stammdaten/frost)
  - Sensoren sensor.vorrat_tiefkuehl + sensor.vorrat_eingekocht
- Gebinde-Funktion (Kisten, Pakete) mit zwei Steppern
- Nullbestände automatisch ans Ende sortiert
- Mehrere Einkaufslisten mit Drag & Drop
- Einzelpreis × Menge Berechnung
- Alle erledigten in Vorrat buchen (einzeln oder alle auf einmal)
  - Ziel-Produkt (seit 2.0.5): produkt_fuer_eintrag() = Verknüpfung produkt_id > genau gleicher Name
    (_bestes_produkt: gleiche Einheit, sonst kleinste ID) > keins → eintrag_in_bestand() legt
    „Nicht zugeordnet“ an. Ohne Treffer zeigt die Liste „🔗 zuordnen“ (/einkauf/item/<id>/zuordnen bzw.
    produkt_id im Buchen-Formular, eintrag_produkt_aus_formular()); „Alle buchen“ warnt vorher (data-ohne)
  - einkauf_erledigt bucht nur, wenn der Eintrag noch nicht in_bestand ist (Doppelklick-Schutz)
- Rezeptverwaltung mit Vorrat-Abgleich
- Zeitangaben (vorbereitungszeit/kochzeit/gesamtzeit, Minuten): Web-Import übernimmt
  schema.org prepTime/cookTime/totalTime (zeit_zu_minuten, ISO-8601 -> Min), Text-Import
  erkennt "Zubereitungszeit: 30 min" (zeit_label_erkennen). Anzeige via Jinja-Filter |dauer
  (minuten_formatiert) auf Rezeptseite + Kochmodus-Zeitleiste. Formular-Parsing: form_minuten()
- Kochmodus: Vollbild-Overlay auf der Rezeptseite (rezept_detail.html), Schritt für Schritt
  (Anleitung wird clientseitig in Schritte geparst), Fortschritt, einblendbare Zutaten,
  Wake Lock (Bildschirm an), Tastatur ← → / Esc – reines JS/CSS, kein Server-Code
- Küchen-Timer: EINE Implementierung global in base.html (FAB unten rechts + Modal + JS);
  Kochmodus nutzt denselben Dialog via timerModalOeffnen(KOCH_PRESETS) + Chip im Header,
  FAB wird bei offenem Kochmodus ausgeblendet (timerFabSync). Backend: /kochtimer/start|stop|
  status|test, threading.Timer, _kochtimer-State mit Lock. Ablauf -> _kochtimer_melden():
  HA-Event vorrat_kochtimer_fertig + sensor.vorrat_kochtimer + optionale Notify
  (Einstellungen.timer_notify/timer_text). kochtimer_sensor_aktualisieren() läuft auch in der
  5-Min-Schleife -> Sensor überlebt HA-Neustarts (REST-States sind sonst flüchtig).
  HA-Helfer _ha_post() mit raise_for_status + Logging. Portabel: notify-Liste live per
  ha_notify_dienste() (/api/services), nichts hartkodiert.
- Websocket zu HA: EINE Verbindung für alles (Daemon-Thread ha_websocket_starten() → _ha_ws_schleife(),
  ws://supervisor/core/websocket): Abo id 1 = subscribe_events vorrat_scan, id 2 = esphome.barcode_scanned
  (ESPHOME_SCAN_EVENT → esphome_scan_annehmen()); dazu je abgeglichener To-do-Liste
  ein todo/item/subscribe (eigene id; Soll = _ha_todo_entities_lesen() bei jedem Schleifendurchlauf, Änderung
  in den Einstellungen → unsubscribe_events für weggefallene, subscribe für neue auf derselben Verbindung).
  HA_TODO_STATUS.abos {entity: bestätigt}, .abo_fehler {entity: Grund} – dann für diese Liste nur 5-Min-Takt.
  ping bei Stille, Neuverbindung mit Backoff 5→60 s; SCAN_STATUS/HA_TODO_STATUS für die Einstellungen.
- Scan-Event (ESP32-/USB-Scanner über HA): scan_event_annehmen(): fester Modus der ScanQuelle (quelle) gilt
  statt modus aus dem Event (modus_fest im Ergebnis), dann Entprellung (gleicher Code+Modus < 2 s); quelle
  wird durchgereicht und per scan_quelle_merken() mit Zeitpunkt gemerkt (Einstellungen: Felder
  scan_quelle_<id> im Formular scan_einstellungen, ✕ = POST /einstellungen/scanner/<id>/vergessen in eigenem
  Formular außerhalb, damit Enter nichts löscht). Feuert vorrat_scan_ergebnis (meldung + meldung_kurz für
  Ansagen, _kurzname()). esphome_scan_annehmen(): ESPHome-Scanner direkt (barcode + device) – merkt das Gerät
  (esphome=True); gebucht wird NUR mit festem Modus (über scan_event_annehmen mit quelle = Gerätename), sonst
  bliebe es bei einer Automation → keine Doppelbuchung; die 2-s-Entprellung fängt Automation + direkt ab.
  scan_verarbeiten(barcode, modus, menge): aus/ein/liste, unbekannter Code → status „unbekannt“ (nichts
  anlegen). Mehrere Zeilen mit demselben Barcode: scan_reihenfolge() – EINE Stelle, auch für den Scan in
  der App (api_barcode): Bestand zuerst, Eingefrorenes/Eingekochtes/Gefrierfach-Lagerort zuletzt, dann
  frühestes MHD; bestand/mindestmenge im Ergebnis über gruppe_bestand() je Produkt. Ausbuchen von mehr als
  1 Packung (nicht g/ml) nimmt den Rest von den nächsten Zeilen.
- Abgleich Einkaufslisten ↔ HA-To-do (#7): je Einkaufsliste höchstens eine To-do-Liste
  (EinkaufsListe.ha_todo_entity), jede To-do-Liste höchstens einer Einkaufsliste (Einstellungen prüfen das);
  HaTodoZuordnung.entity_id = To-do-Liste der Zuordnung. ha_todo_abgleich_einmal() räumt Zuordnungen zu nicht
  mehr zugewiesenen To-do-Listen weg (_ha_todo_zuordnungen_aufraeumen(), Einträge bleiben in HA) und ruft je
  Liste _ha_todo_liste_abgleichen(); scheitert eine Liste, laufen die anderen weiter, danach RuntimeError mit
  den Listennamen. Je Liste: App-Einträge, HA-Einträge (todo.get_items) und Zuordnungen dieser To-do-Liste
  (letzter Stand) vergleichen: Seite mit Abweichung vom Stand hat geändert und gewinnt; Eintrag weg = dort
  gelöscht (auch: Eintrag gehört nicht mehr zu dieser Liste → aus HA nehmen). Offene Einträge, die noch an
  einer anderen To-do-Liste hängen (Listen umgestellt/getauscht), warten, bis jene sie freigibt (warten →
  gleich noch ein Durchlauf). Neue HA-Einträge → App (gleicher Name wird zusammengelegt), neue
  App-Einträge → todo.add_item, danach neu lesen und per Text zuordnen (add_item liefert keine uid).
  get_items-Fehler → Abbruch ohne Löschen. Text in HA: ha_todo_text() / ha_todo_text_lesen() („Milch
  (2 Packung)“). Paar-Abgleich in _ha_todo_paar_abgleichen(). In HA gelöscht, aber in der App erledigt und
  nicht eingebucht → Eintrag bleibt (nur Zuordnung weg), für „📦 Alle buchen“. Commit nach jedem geänderten
  Paar und vor den add_item-Aufrufen (keine DB-Schreibsperre während HA-Aufrufen). Anstoß: after_request bei
  POST, nach Scans, Websocket (_ha_ws_schleife), sonst alle 5 Min (_ha_todo_arbeiter).
  ha_todo_einstellungen_setzen(s, {liste_id: entity}, einbuchen): unter _ha_todo_lock (wie der Abgleich, der
  die Zuweisungen erst darin liest); Formularfelder ha_todo_<liste_id>, einbuchen gilt für alle Listen.
  Zuordnungen bleiben, solange ihre To-do-Liste irgendeiner Liste gehört (bekommt sie eine andere Liste, nimmt
  deren Abgleich die alten Einträge aus HA heraus, statt sie zu kopieren). Teststand aus PR #14
  (Einstellungen.ha_todo_entity/ha_todo_liste_id, nie veröffentlicht) übernimmt db_migrieren() an die Liste.
- Scan-Station (GET /scan-station[?modus=ein|aus|liste], AJAX POST /scan-station/scan mit code, modus, weg, menge):
  nutzt scan_verarbeiten() wie das Scan-Event, aber ohne Entprellung (zwei Scans = zwei Packungen) und ohne
  vorrat_scan_ergebnis; Antwort + url/neu_url + modus_fest. weg = hand (Tastatur/Handscanner) | kamera (Kamera,
  Scanner der HA-App): scan_station_fest() aus Einstellungen.scan_modus_hand/_kamera schlägt den Kachel-Modus
  (Server entscheidet; Nachbuchen nach Menge/Zuordnen schickt keinen weg, sondern den Modus des ersten Versuchs).
  Beide fest → Kacheln ausgeblendet. menge_noetig im Ergebnis (g/ml ohne Packungsgröße) → Station
  fragt die Menge nach. Handscanner: keydown-Handler (Capture) leitet Ziffern ins Barcode-Feld, auch wenn der
  Fokus woanders liegt; ein reiner Barcode + Enter in einem anderen Feld (Menge, Produktsuche) gilt als Scan.
  Scans laufen nacheinander (Promise-Kette), Modus/Ton in localStorage, Verlauf in sessionStorage.
- „Unter Mindestmenge → Einkaufsliste“: EINE Stelle mindestmenge_auf_liste(p, liste, ueberall) für
  „⚡ Auto“, Scan „aus“ und ➖ (nachkauf_pruefen() prüft die Einstellung mindest_auto_liste), gerechnet
  wie unter_mindest_gruppen() über alle MHD-Zeilen (gruppe_zeilen()/gruppe_bestand());
  Ziel-Liste über ziel_liste(p): Geschäft des Produkts, sonst standard_einkaufsliste(scan_liste_id).
  „⚡ Auto“ nimmt über auto_kandidaten(liste) nur Produkte ohne oder mit genau diesem Geschäft.
- Einkaufsliste per Scan (Listen-Seite, AJAX POST /einkauf/liste/<id>/scan, aktion auf_liste|abhaken|gekauft):
  scan_auf_liste() (Fehlmenge bis Mindestmenge, sonst eine Packung – auch Scan-Event Modus liste),
  scan_eintrag_offen() (verknüpft mit einer Zeile des Produkts oder Freitext mit gleichem Namen),
  scan_abhaken(): je Scan eine Packung (scan_zubuchmenge), Rest bleibt offen, Gescanntes sammelt sich in
  einem erledigten, nicht gebuchten Eintrag; eingebucht wird erst mit „📦 Alle buchen“. Nicht auf der Liste
  → Rückfrage (aktion gekauft). Meldung nach dem Neuladen per sessionStorage wieder am Knopf.
- Foto-Import per KI (POST /rezept/foto-import, Karte auf der Import-Seite nur wenn ha_ki_dienste() etwas
  findet = ai_task.* mit supported_features GENERATE_DATA|SUPPORT_ATTACHMENTS): Browser verkleinert auf
  2000 px/JPEG, Reihenfolge per ↑/↓; Server prüft Anzahl (5), Größe (4 MB) und Typ (Magic Bytes).
  ai_task braucht media-source-IDs → Fotos per /api/media_source/local_source/upload in die lokale
  Medienablage, EIN generate_data-Aufruf (?return_response) mit allen Fotos, danach im finally per
  Websocket media_source/local_source/remove löschen. Antwort → rezept_aus_text() → dieselbe Vorschau
  (quelle "foto"). KI_KEIN_REZEPT als Antwort = klare Meldung statt leerer Vorschau.
- PDF-Import mit Spalten-Erkennung (Kaufland-Format, seit 2.0.4 auch ausgedruckte Rezeptseiten, PR #10 von
  redfox1921): pdf_spalten_grenze() sucht die echte Lücke, pdf_seitenrand() erkennt Kopf-/Fußzeilen nur am
  Seitenrand, zutat_parsen() zerlegt in Menge/Einheit/Name; Zutatenzeile als Include _zutat_zeile.html
- Web-Import via Schema.org (Chefkoch, Kaufland, etc.)
  - HEADERS ohne "br" (Brotli): requests dekodiert nur gzip/deflate ohne Zusatzpaket,
    sonst kommt Binärmüll zurück und der Import scheitert ("Kein Rezept gefunden")
- Text-Import (rezept_aus_text): freier Text/Caption -> Titel/Zutaten/Schritte
  (Überschriften Zutaten:/Zubereitung:, Bullets, Nummerierung, Komma-Listen, Portionen,
  Hashtags werden ignoriert). Route rezept_web_import nimmt "url" ODER "text",
  gleiche editierbare Vorschau (rezept_web_import.html), speichert an rezept_neu
- Kaufland-spezifischer Parser
- Quell-URL beim Web-Import gespeichert
- 4 Sprachen: DE, EN, FR, ES
- 4 Währungen: €, CHF, £, $
- Erscheinungsbild Hell / Dunkel / Wie Home Assistant (live aus dem HA-Theme) / Glas + 6 Farbthemen
- Rezeptfotos (Upload, automatisch beim Web-Import)
- Portionen-Umrechner auf der Rezeptseite
- PWA-fähig (als App installierbar)
- Bottom-Navigation (mobil) + Sidebar (Desktop); Knöpfe in der Kopfzeile: Text in `<span class="tb-text">`
  (am Handy/Tablet ausgeblendet) + `title`/`aria-label`, sonst wird die Seite breiter als der Bildschirm
- HA Dashboard-Sensoren (abgelaufen, bald, unter Minimum)
- 🛒 Button: Produkte direkt zur Einkaufsliste
- Produkte direkt zur Einkaufsliste hinzufügen (Modal)
- 📅 Essensplaner (Wochenansicht, Frühstück/Mittag/Abend, Rezept/Freitext)
- 📅 HA-Kalender-Anbindung (Zwei-Wege-Sync über Lokaler Kalender)
  - REST calendar.create_event zum Erstellen, GET /calendars zum Lesen
  - WebSocket calendar/event/delete zum Löschen (websocket-client)
  - Marker [essensplan:ID] in der Event-Beschreibung; cal_synced_at + 90s-Schutz

### 🔧 Bekannte Einschränkungen
- Lidl-Kochen: Zutaten werden per JavaScript geladen
  (nicht scrappbar), Anleitung funktioniert
- HA Sensoren aktualisieren sich alle 5 Minuten
- Scanner der Companion-App hängt an einer internen Schnittstelle des HA-Frontends (External Bus) –
  bei größeren HA-Updates prüfen; ohne sie greifen Live-Kamera und Foto-Scan

---

## Deployment

### Lokal testen
```bash
cd ha-vorrat-addon/app
pip install -r requirements.txt
DB_PATH=/tmp/vorrat.db python app.py
```

### HA Add-on
1. Ordner nach `/addons/ha-vorrat-addon/` kopieren
2. HA: Einstellungen → Apps → App-Store (früher „Add-on Store") → ⋮ → lokale Apps neu einlesen
3. Installieren & starten

### CHANGELOG.md (zeigt HA beim Update an)
- Liegt im Repo-Root **neben `config.yaml`** (= App-Ordner). HA-Core (`hassio/update.py`,
  `async_release_notes`) schneidet per Regex `^#* <neue Version>\n … bis ^#* <installierte Version>`
  den passenden Teil aus → Überschriften **exakt `## X.Y.Z`** (kein Datum, kein „v", kein Zusatz),
  neueste oben, **LF-Zeilenenden** (`.gitattributes`: `CHANGELOG.md text eol=lf`).
  Passt die Überschrift nicht, zeigt HA den kompletten Changelog.
- Laufende Arbeit sammelt sich unter `## Nächste Version`; die Nummer wählt der User beim Release.
- README zeigt im Abschnitt „📝 Changelog" nur die **aktuelle und die vorherige Version** (wörtlich
  aus der CHANGELOG.md) plus Verweis; beim Release eine Version nachrücken, die älteste entfernen.
- Prüfskript-Idee: Regex aus HA nachbauen und 1.7.1 → X.Y.Z simulieren (zeigt nur die neuen Einträge?).

### GitHub Update (Release – nur nach Release-OK des Users)
1. `CHANGELOG.md`: `## Nächste Version` → `## X.Y.Z` (vom User gewählte Nummer)
2. Version in `config.yaml` auf dieselbe Nummer setzen
2a. README-Changelog: neue Version als „aktuelle", bisherige als „vorherige", älteste raus
3. Commit, Tag `vX.Y.Z`, push
4. Release auf GitHub aus dem Tag erstellen

Persönliche Einstellungen des Maintainers (Git-Identität, Entwicklungs-PC, eigene HA-Installation)
stehen in `CLAUDE.local.md` – per `.gitignore` vom Upload ausgeschlossen.

---

## Häufige Fehler & Lösungen

| Fehler | Ursache | Lösung |
|--------|---------|--------|
| 404 überall | Ingress-Pfad fehlt | ReverseProxied Middleware prüfen |
| AttributeError neue Spalte | SQLAlchemy Cache | Direkt per sqlite3 lesen |
| Kein Log bei Button-Klick | JS-Fehler | Kein `const` in Funktionen, `var` nutzen |
| Internal Server Error | Jinja-Block fehlt | {% endblock %} prüfen |
| Build-Fehler | config.yaml doppelt | Duplikate entfernen |
| Web-Import „Kein Rezept gefunden" | Brotli-Antwort (br) nicht dekodierbar | Kein `br` in Accept-Encoding (nur gzip/deflate) |
| Event `vorrat_kochtimer_fertig` „nicht da" | HA listet Custom-Events nirgends | Entwicklerwerkzeuge → Ereignisse lauschen, oder Sensor-Trigger `sensor.vorrat_kochtimer` → `fertig` |
| REST-Sensor nach HA-Neustart weg | `POST /api/states` ist nicht persistent | Sensor regelmäßig neu setzen (5-Min-Schleife) |
| Web-Import „URL abgelehnt (interne Adresse gesperrt)" | SSRF-Schutz (`url_sicher`) – gewollt | Nur öffentliche Rezeptseiten importierbar; LAN/HA-intern ist gesperrt |
| Rezept: Zutat „❓ vielleicht …?" | Nur ähnlicher Name (zusammengesetztes Wort) – gewollt vorsichtig | Per 🔗 bestätigen/zuordnen; ggf. Vorsilbe in `_NEUTRALE_VORSILBEN` ergänzen |
| Rezept: „Tipp: Inhalt pro Dose eintragen" | Rezept in g/ml, Produkt als Dose/Packung ohne Inhalt | Beim Produkt „Inhalt pro …" setzen, dann rechnet der Abgleich |

---

## Nächste geplante Features
- Barcode-Scan & Behälter mit QR-Code: Reihenfolge steht öffentlich in **ROADMAP.md** (Schritte 1–7,
  Einfrieren/Einkochen zuletzt) – dort pflegen, nicht hier doppelt
- Übersicht aufräumen: Filter als 3 Auswahllisten, Kacheln anklickbar, „A“-Knopf als Symbol
- Doppelte Lagerorte (z.B. „Küche“ + „Küche “ mit Leerzeichen) zusammenführen + beim Speichern strippen
- Übersetzungen: Niederländisch, Polnisch
- Pull Requests von Community willkommen
- HACS Default Repository (wenn genug Stars)
