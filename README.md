<p align="center">
  <img src="https://raw.githubusercontent.com/jenser1/ha-vorrat-addon/main/logo.png" width="260" alt="ha-vorrat addon Logo">
</p>

# 🥫 Vorratsverwaltung – Home Assistant Add-on

[![PayPal](https://img.shields.io/badge/Sponsor-PayPal-blue?logo=paypal)](https://paypal.me/jenser1)
[![GitHub stars](https://img.shields.io/github/stars/jenser1/ha-vorrat-addon?style=social)](https://github.com/jenser1/ha-vorrat-addon)
[![GitHub release](https://img.shields.io/github/v/release/jenser1/ha-vorrat-addon)](https://github.com/jenser1/ha-vorrat-addon/releases)
[![Erstellt mit Claude Code](https://img.shields.io/badge/Erstellt%20mit-Claude%20Code-D97757)](https://claude.com/claude-code)

Vollständige Haushalts-Vorratsverwaltung direkt in Home Assistant – mit Rezepten, Einkaufslisten, Web-Import und Dashboard-Sensoren.

> 🤖 **Mit KI erstellt:** Diese App wurde mit künstlicher Intelligenz (Anthropic Claude) über **[Claude Code](https://claude.com/claude-code)** entwickelt.

## 🎬 Kurz gezeigt

https://github.com/user-attachments/assets/2beb3bbe-1006-4bad-8492-f8aa60174484

---

## ✨ Features

### 📦 Vorratsverwaltung
- Produkte mit Menge, Einheit, Lagerort und Kategorie verwalten
- **MHD-Warnungen** – farbcodiert (grün/gelb/rot/grau)
- **📅 Mehrere MHD je Produkt**: gleiche Produkte mit verschiedenem MHD getrennt erfassen – in der Übersicht eine Zeile mit Gesamtmenge und je MHD ein Schildchen („2 × 20.10.2027“)
- **Mindestmengen** – automatische Warnung bei Unterschreitung (je Produkt, über alle MHD und Lagerorte)
- Menge direkt per +/- Stepper anpassen
- **✏️ Bearbeiten an einem Platz**: Klick auf den Produktnamen öffnet die Produktseite – dort stehen alle Angaben in einem Formular (Name, Menge, Inhalt, Lagerort, Kategorie, MHD, Gebinde, Einfrieren/Einkochen, Bild, Nährwerte, Notiz) mit einem Speichern-Knopf; „Speichern & zur Übersicht" springt zurück zur Zeile des Produkts. Dazu „verwendet in Rezepten"
- **📷 Barcode-Scan** beim Anlegen – mit dem Scanner der Home-Assistant-App (Android & iPhone), der Handykamera, per Foto oder mit einem Handscanner: Name, Packungsinhalt, Nährwerte und Bild kommen automatisch aus **Open Food Facts**; ein schon bekannter Barcode bucht nur die Menge zu, auf Wunsch mit eigenem MHD
- **🔎 Scan-Knopf an der Suche**: in der Übersicht 📷 antippen, Barcode scannen – das Produkt öffnet sich direkt. Die Suche findet Produkte auch über die eingetippte EAN oder mit einem Handscanner
- **Bild & Nährwerte** per Foto-Upload oder automatisch über **Open Food Facts** (per Barcode oder Namenssuche)
- **⚖️ Packungsinhalt**: optional „Inhalt pro Packung/Dose/Stück" (z. B. 500 g, 1 l) – die Übersicht zeigt dann „3 Packung · à 500 g · 1,5 kg"; Open Food Facts trägt den Inhalt automatisch ein
- **Angebrochen-Balken**: Füllstand der offenen Packung per Schieberegler (mit Packungsinhalt auch in Gramm, z. B. „noch 300 g") – unter 15 % wird automatisch 1 abgezogen
- **❄️ Einfrieren & 🥫 Einkochen**: Reste/Garten-Ernte konservieren – mit Behälter, Kennzeichnung (zum Wiedererkennen), Herkunft und automatischem „Verbrauchen bis"; Lagerorte als Gefrierfach markierbar

### 🛒 Einkaufslisten
- **Mehrere Listen** – z.B. Edeka, Aldi, Drogerie
- **Einzelpreis × Menge** = automatischer Gesamtpreis
- **Drag & Drop** Sortierung
- Erledigte Artikel automatisch in den Vorrat buchen
- Auto-Befüllung aus Produkten unter Mindestmenge

### 📖 Rezepte
- **Vorrat-Abgleich mit echten Mengen**: rechnet g ↔ kg, ml ↔ l und Packungen (über den Packungsinhalt) um, zählt alle Lagerorte zusammen und erkennt Schreibweisen (Zwiebel/Zwiebeln, Hackfleisch/Gehacktes, „Mehl (Type 405)")
  - ✅ genug da · ⚠️ zu wenig · 🛒 fehlt · ❓ unsicher (nur ähnlicher Name, z. B. Kokosmilch ↔ Milch) · ➖ nicht geprüft (Leitungswasser)
  - **🔗 Zuordnung merken**: Zutat einmal einem Vorratsprodukt zuordnen – gilt für alle Rezepte (oder „nicht prüfen", z. B. für Wasser)
  - „Fehlende Zutaten hinzufügen" schreibt die echte Fehlmenge auf die Einkaufsliste – bei Packungsware als ganze Packungen
- **👥 Portionen-Umrechner**: Rezept für 4 Personen, du kochst für 2 oder 10? Portionen mit −/+ einstellen – alle Mengen, der Vorrat-Abgleich, die Einkaufsliste und „🍳 Gekocht" rechnen mit (lesbar als 1½ Eier, ¾ Packung, 188 g)
- **📷 Rezeptfotos**: eigenes Foto hochladen oder beim Web-Import das Foto der Rezeptseite übernehmen – groß auf der Rezeptkarte und als Titelbild
- **PDF-Import** mit automatischer Spalten-Erkennung – auch für im Browser als PDF gespeicherte Rezeptseiten; Zutaten werden in Menge, Einheit und Name zerlegt
- **Web-Import** von Chefkoch, Kaufland, Lidl und hunderten weiteren Seiten
- **📋 Text-Import**: Rezept aus freiem Text einfügen (Instagram-/Facebook-Bildunterschrift, WhatsApp, Koch-App) – wird automatisch in Zutaten & Schritte zerlegt, editierbare Vorschau
- **👨‍🍳 Kochmodus**: Vollbild-Ansicht Schritt für Schritt beim Kochen – große Schrift, Fortschrittsbalken, einblendbare Zutaten, Bildschirm bleibt an (Wake Lock)
- **⏱️ Zeitangaben**: Vorbereitungs-, Koch-/Back- und Gesamtzeit – beim Web-/Text-Import automatisch übernommen, auf der Rezeptseite und im Kochmodus angezeigt
- **🗓️ Saison & Anlass**: Jahreszeiten, Feste (Ostern, Weihnachten, Silvester, …) und eigene Anlässe am Rezept anhaken – als Schildchen auf Rezeptkarte und Rezeptseite
- Filter und Sortierung nach Kategorie

### ⏲️ Küchen-Timer
- **Überall startbar**: ⏲️-Knopf unten rechts auf jeder Seite – Presets (5–60 Min) oder freie Minuten
- **Im Kochmodus** zusätzlich Schnellwahl aus den Rezeptzeiten (Vorbereitung / Kochen / Gesamt)
- **Läuft im Add-on**, nicht im Browser: Seite wechseln oder Tab schließen – der Timer läuft weiter
- Beim Ablauf: Piepton/Vibration im Browser **und** Meldung an Home Assistant → Event `vorrat_kochtimer_fertig` + `sensor.vorrat_kochtimer`
- Optional **direkte Handy-Push** (notify-Dienst in den Einstellungen wählbar) – oder eigene Automation (Klingeln, Sprachansage, Wecker, …), siehe unten

### 📅 Essensplaner
- Wochenansicht mit **Frühstück / Mittag / Abend**
- Pro Mahlzeit: vorhandenes Rezept **oder** eigener Freitext
- **Personenzahl** pro Mahlzeit + fehlende Zutaten direkt zur Einkaufsliste
- **„Zum Essensplan"** direkt von jeder Rezeptseite
- **Anbindung an den Home-Assistant-Kalender** (Zwei-Wege-Sync)
- Im HA-Kalender gelöschte Mahlzeiten verschwinden auch aus dem Planer

### 📊 Dashboard-Sensoren
Automatisch verfügbare HA-Sensoren:
| Sensor | Beschreibung |
|--------|-------------|
| `sensor.vorrat_abgelaufen` | Anzahl abgelaufener Produkte |
| `sensor.vorrat_bald_ablaufend` | Ablaufend in ≤7 Tagen |
| `sensor.vorrat_kritisch` | Ablaufend in ≤3 Tagen |
| `sensor.vorrat_unter_mindestmenge` | Unter Mindestmenge |
| `sensor.vorrat_gesamt` | Gesamtanzahl Produkte |
| `sensor.vorrat_einkaufsliste` | Offene Artikel in Einkaufslisten |
| `sensor.vorrat_tiefkuehl` | Anzahl eingefrorener Produkte |
| `sensor.vorrat_eingekocht` | Anzahl eingekochter Produkte |
| `sensor.vorrat_kochtimer` | Küchen-Timer: `idle` / `läuft` / `fertig` (Attribute: Label, Rezept, Restzeit) |

### 🎨 Erscheinungsbild
- **☀️ Hell**, **🌙 Dunkel**, **🏠 Wie Home Assistant** (übernimmt live dein HA-Theme samt Hell/Dunkel und Dashboard-Hintergrund) oder **🔮 Glas** (Farbverlauf & durchscheinende Karten)
- 6 Akzentfarben zur Auswahl

### 🌍 Mehrsprachig & Mehrere Währungen
- Sprachen: Deutsch, Englisch, Französisch, Spanisch
- Währungen: € Euro, CHF Franken, £ Pfund, $ Dollar

### 📱 Mobil-optimiert
- Läuft auf dem Handy direkt in der **Home-Assistant-App** (Android & iPhone) – keine zusätzliche App, kein eigenes Konto (Anleitung unten: **„📱 Auf dem Handy"**)
- Bottom-Navigation für einfache Bedienung auf dem Handy
- Große Touch-Flächen, kein versehentlicher Zoom

---

## 🔧 Installation

### Über den App-Store von Home Assistant (empfohlen)
1. **Einstellungen → Apps → App-Store** → ⋮ (oben rechts) → **Repositories**
   <br><sub>Bis Home Assistant 2026.1 hießen Apps noch „Add-ons": *Einstellungen → Add-ons → Add-on Store → ⋮ → Repositories*</sub>
2. URL hinzufügen: `https://github.com/jenser1/ha-vorrat-addon`
3. **Vorratsverwaltung** installieren & starten
4. Auf der Info-Seite **„In der Seitenleiste anzeigen"** einschalten – dann steht die Vorratsverwaltung links in der Seitenleiste von Home Assistant, **im Browser und in der Home-Assistant-App auf dem Handy** – auch für Benutzer **ohne Admin-Rechte** (z. B. die ganze Familie)



---

## 📊 Dashboard einbinden

Beispiel-Karte – ergänze weitere Sensoren aus der Sensor-Tabelle oben nach Bedarf:

```yaml
type: entities
title: 🥫 Vorratsverwaltung
entities:
  - sensor.vorrat_abgelaufen
  - sensor.vorrat_bald_ablaufend
  - sensor.vorrat_einkaufsliste
  # … weitere Sensoren aus der Tabelle oben
```

---

## ⏲️ Küchen-Timer → Home Assistant

Läuft ein Timer ab, meldet das Add-on das an Home Assistant – auf **jeder** Installation gleich:
- **Event** `vorrat_kochtimer_fertig` (Daten: `label`, `rezept`, `sekunden`)
- **Sensor** `sensor.vorrat_kochtimer`: `idle` → `läuft` → `fertig` (bleibt 10 Min) → `idle`

**Einstellungen → „⏲️ Küchen-Timer → Home Assistant":** Handy für die direkte Push wählen (die Liste kommt aus deinem eigenen HA), Nachrichtentext mit `{label}`, `{rezept}`, `{zeit}` anpassen – und mit **🔔 Test senden** alles sofort auslösen, ohne auf einen Timer zu warten.

> 💡 Das Event taucht in HA in keiner Liste auf (Events existieren nur im Moment des Feuerns). Einfacher: den **Sensor** als Auslöser nehmen – der ist im Automations-Editor auswählbar.

### Beispiel 1: Handy laut klingeln lassen
Durchbricht Lautlos / „Nicht stören" – Android über den Wecker-Kanal, iPhone als kritische Mitteilung (einmalig in der App erlauben). Beides in einer Automation; jedes Handy nimmt sich, was es versteht:

```yaml
alias: ⏲️ Kochtimer – Handy klingeln lassen
mode: single
triggers:
  - trigger: state
    entity_id: sensor.vorrat_kochtimer
    to: fertig
actions:
  - action: notify.mobile_app_DEIN_HANDY
    data:
      title: "⏲️ Kochtimer fertig!"
      message: "{{ state_attr('sensor.vorrat_kochtimer', 'label') or 'Timer' }} ist abgelaufen"
      data:
        ttl: 0
        priority: high
        channel: alarm_stream        # Android: Wecker-Kanal
        importance: high
        sticky: true
        tag: kochtimer
        push:                        # iPhone: kritische Mitteilung
          sound:
            name: default
            critical: 1
            volume: 1.0
```
Tipp Android: *Android-Einstellungen (am Handy) → Apps → Home Assistant → Benachrichtigungen → alarm_stream* → einen Klingelton wählen, dann klingelt es wie ein Wecker. Nutzt du diese Automation, die direkte Push im Add-on auf „keine" stellen (sonst kommen zwei Nachrichten).

### Beispiel 2: Sprachansage auf einem Lautsprecher
```yaml
alias: ⏲️ Kochtimer – Ansage
triggers:
  - trigger: state
    entity_id: sensor.vorrat_kochtimer
    to: fertig
actions:
  - action: tts.speak
    target:
      entity_id: tts.DEINE_TTS_ENGINE
    data:
      media_player_entity_id: media_player.DEIN_LAUTSPRECHER
      message: "Der Kochtimer {{ state_attr('sensor.vorrat_kochtimer', 'label') }} ist fertig."
```

---

## 📱 Auf dem Handy – über die Home-Assistant-App

Die Vorratsverwaltung ist **keine eigene Handy-App**: Sie läuft *in* Home Assistant. Auf dem Handy öffnest du sie in der offiziellen, kostenlosen **Home-Assistant-App** (Companion-App) – genau wie dein Dashboard.

### Einrichten (einmalig)
1. Home-Assistant-App installieren – [Android (Google Play)](https://play.google.com/store/apps/details?id=io.homeassistant.companion.android) · [iPhone/iPad (App Store)](https://apps.apple.com/app/id1099568401) – und mit deinem Home Assistant verbinden.
2. In Home Assistant: **Einstellungen → Apps → Vorratsverwaltung → Info** → **„In der Seitenleiste anzeigen"** einschalten.
3. In der App die **Seitenleiste** öffnen (☰ oben links oder vom linken Rand wischen) → **Vorratsverwaltung** antippen.

### Gut zu wissen
- 🔐 **Anmeldung:** dein normales Home-Assistant-Konto – kein extra Passwort. Die Daten bleiben bei dir in Home Assistant.
- 🏠 **Zuhause** im WLAN klappt es sofort. 🌍 **Unterwegs** (z. B. im Supermarkt mit der Einkaufsliste) nur, wenn deine Home-Assistant-App auch von außen verbunden ist – z. B. über *Home Assistant Cloud (Nabu Casa)* oder eine eigene externe Adresse. Für die Vorratsverwaltung selbst muss **kein Port** freigegeben werden: Sie läuft geschützt über Home Assistant (Ingress).
- 🔔 Die Nachrichten des **Küchen-Timers** kommen ebenfalls über die Home-Assistant-App (siehe Abschnitt *„⏲️ Küchen-Timer → Home Assistant"*).
- 👨‍🍳 **Kochmodus – Bildschirm anlassen:** Auf Android in der App unter **Einstellungen → Companion-App** (weiter unten) die Option *„Keep screen on"* (Bildschirm eingeschaltet lassen) aktivieren – dann geht das Display nicht aus, solange die App offen ist. Die eingebaute „Bildschirm bleibt an"-Funktion des Kochmodus braucht dagegen eine HTTPS-Verbindung (z. B. Nabu Casa) und klappt nicht auf jedem Handy.

### Tipp: eigenes Symbol auf dem Startbildschirm
Damit sich die Vorratsverwaltung mit einem Tipp **direkt** öffnet, ohne Umweg über die Seitenleiste:

1. **Pfad herausfinden:** Home Assistant am PC im Browser öffnen, links auf **Vorratsverwaltung** klicken und in der Adresszeile den Teil **nach** der Portnummer bzw. Domain abschreiben – z. B. `/a1b2c3d4_vorratsverwaltung`. Die Zeichen vor `_vorratsverwaltung` sind bei jeder Installation anders, also bitte deinen eigenen Pfad nehmen.
2. **Android** (ab Android 8): Home-Assistant-App → **Einstellungen → Companion-App → Verknüpfungen** (engl. *Manage Shortcuts*) → neue Verknüpfung anlegen: Name z. B. „Vorrat", Typ **Dashboard**, als **Pfad** deinen Pfad von oben (z. B. `/a1b2c3d4_vorratsverwaltung`) → auf dem **Startbildschirm ablegen**.
3. **iPhone/iPad:** App **Kurzbefehle** → **+** → Aktion **„URL öffnen"** mit `homeassistant://navigate/a1b2c3d4_vorratsverwaltung` (deinen Pfad ohne den ersten `/` einsetzen) → Teilen-Symbol → **„Zum Home-Bildschirm"**.

### Ohne App
Geht auch im **Handy-Browser**: Home Assistant öffnen (gleiche Adresse wie am PC) → Seitenleiste → **Vorratsverwaltung**. Bequemer und mit Push-Nachrichten ist aber die Home-Assistant-App.

---

## 💾 Speicherbedarf & Datenverbrauch

Datensparsam und komplett **lokal** – kein Konto, keine Cloud, keine Telemetrie.

**Wo liegen die Daten?** Alles im HA-Ordner `/share/vorratsverwaltung/`: `vorrat.db` (SQLite-Datenbank), `bilder/` (Produktfotos) und `.secret_key`. Dadurch bleiben die Daten bei Add-on-Updates erhalten und sind in HA-Backups enthalten.

| Größe / Ressource | Wert |
|---|---|
| Add-on-Image (Download bei Installation) | ca. 150–250 MB \* (Python-Alpine + Bibliotheken) |
| Arbeitsspeicher im Betrieb | ~60–70 MB |
| Datenbank | wenige MB – ein Eintrag ist nur ein paar hundert Byte (1000 Produkte ≈ 1 MB) |
| Produktfotos | je Bild max. 5 MB (nur wenn du Fotos hinterlegst) |
| Quellcode | ~1 MB (inkl. Barcode-Bibliothek) |

<sub>\* grobe Schätzung; das Image wird einmalig beim Installieren/Update geladen.</sub>

**Internet-Datenverkehr:** im Normalbetrieb praktisch **null**. Sensor-Updates (alle 5 Min) und Kalender-Sync laufen nur über die **lokale** HA-API. Internet nur bei aktiver Nutzung von **Web-Import** (~100–300 KB je Rezept) oder **Open Food Facts** (kleine JSON-Antwort + optional 1 Bild, max. 5 MB).

---

## 🗺️ Was als Nächstes kommt

Die App wird laufend erweitert. Woran wir gerade arbeiten und was geplant ist – aktuell vor allem rund um den
**Barcode-Scan** und **Behälter mit QR-Code** fürs Eingefrorene und Eingekochte – steht in der
**[ROADMAP.md](ROADMAP.md)**. Wünsche und Ideen dazu gern als Issue!

---

## 🤝 Mitmachen & Feedback

Hast du einen Fehler gefunden oder eine Idee für ein neues Feature?

👉 **[Issue erstellen](https://github.com/jenser1/ha-vorrat-addon/issues/new)** – ich freue mich über jedes Feedback!

**Bitte beschreibe bei Bugs:**
- Was hast du gemacht?
- Was ist passiert?
- Was hast du erwartet?
- Home Assistant Version & Hardware (z.B. Raspberry Pi 4)

**Ideen & Feature-Wünsche** sind ebenfalls willkommen – einfach als Issue mit dem Label `enhancement` eintragen.

👤 **Maintainer:** Jens ([@jenser1](https://github.com/jenser1))

---

## 📝 Changelog

Hier stehen die **aktuelle und die vorherige Version**. Alle älteren Versionen – und was für die nächste
Version schon fertig ist – stehen in der **[CHANGELOG.md](CHANGELOG.md)**.
Home Assistant zeigt beim Update der App automatisch die neuen Einträge an.

### 2.0.4 – aktuelle Version

#### 📷 Scan-Knopf an der Suche
- In der Übersicht steht neben dem Suchfeld jetzt ein **📷-Knopf**: Barcode scannen, und das Produkt öffnet sich direkt – mit dem Scanner der Home-Assistant-App, der Handykamera oder per Foto
- Gesucht wird im ganzen Vorrat, auch wenn gerade nach Kategorie oder Lagerort gefiltert ist. Liegt das Produkt an mehreren Orten (z. B. Butter im Kühlschrank und in der Gefriertruhe), zeigt die App eine Auswahl
- Unbekannter Barcode: **➕ Neu anlegen** öffnet „Neues Produkt“ mit dem gescannten Barcode, die Produktdaten kommen gleich aus Open Food Facts
- Ein Handscanner im Suchfeld findet Produkte jetzt ebenfalls unabhängig vom Filter

#### 📅 Gleiche Produkte mit unterschiedlichem MHD
- Beim Barcode-Scan eines schon vorhandenen Produkts gibt es jetzt ein Feld **MHD der neuen Packung**. Ist es ein anderes MHD als bisher, legt die App automatisch eine eigene Zeile mit diesem MHD am selben Lagerort an; bei gleichem MHD oder ohne Angabe wird wie bisher zugebucht
- Der Scan zeigt die Gesamtmenge und je MHD die Menge („2 × MHD 11.12.2026 · 3 × MHD 15.01.2027“)
- In der Übersicht steht ein Produkt mit mehreren MHD am selben Lagerort in **einer** Zeile (Teilmengen an einem anderen Lagerort sowie Eingefrorenes und Eingekochtes bleiben eigene Zeilen): Gesamtmenge, darunter je MHD ein Badge wie „2 × 20.10.2027“ (frühestes zuerst). „−“, „+“, Umlagern, „angebrochen“ und Löschen wirken auf die Packung mit dem frühesten MHD (die Löschen-Nachfrage nennt das MHD); ein Klick auf ein Badge öffnet die einzelne Zeile zum Bearbeiten
- Die Mindestmenge gilt je Produkt über alle Zeilen, nicht je MHD-Zeile; Einkaufsliste („Auto“) und Sensor `unter_mindestmenge` nutzen die Gesamtmenge
- Der Hinweis „Barcode doppelt“ erscheint nur noch, wenn ein Produkt mit anderem Namen denselben Barcode hat

#### 📄 Rezept-Import
- PDF-Import: Zutaten werden wie beim Web-Import in **Menge, Einheit und Name** zerlegt („500 g Schafskäse“ → 500 · g · Schafskäse) statt alle als „1 Stück“
- Zutaten-Erkennung (PDF, Web, Text): Kommazahlen („1,5 kg“), Spannen („60 bis 100 g“ → 100 g), „ca.“, „eine Prise“, ausgeschriebene Einheiten (Gramm, Milliliter, Teelöffel, Päckchen …), cl/dl in ml und „gehäufte EL“
- Einheiten außerhalb der Auswahl (z. B. Bund, Zehe) bleiben beim Import und beim späteren Bearbeiten des Rezepts erhalten statt auf „Stück“ zu springen
- Rezept bearbeiten: Mengen wie 0,25 oder 0,33 lassen sich speichern (vorher nur Schritte von 0,1)

#### 🎨 Lesbarkeit im Erscheinungsbild „Wie Home Assistant“
- Statistik-Kacheln, Mengen-Knöpfe und Infofelder nutzen jetzt die Farben des aktiven Themes statt fester weißer Flächen (behebt das auch im Dunkel-Modus)
- Die App prüft den Kontrast des HA-Themes und korrigiert nur Farben, die sonst nicht lesbar wären – auch bei halbtransparenten oder unvollständigen Themes. Blau, Rot und Grün des HA-Standard-Themes bleiben unverändert
- Platzhalter in Eingabefeldern sind auch auf farbigen Themes zu sehen
- Die Dialoge „Einkaufsliste“ und „Umlagern“ nutzen die Theme-Farbe und haben bei durchscheinenden Themes eine feste Fläche

#### 🐛 Fehlerbehebungen
- Handy und Tablet: Die Knöpfe in der Kopfzeile waren zu breit, dadurch ließ sich die ganze Seite seitlich verschieben (Übersicht, Einkauf, Rezepte, Essensplaner). Auf schmalen Bildschirmen zeigen sie jetzt nur das Symbol, und die Menüleiste unten passt wieder ganz auf den Bildschirm („Hinzufügen“ heißt dort jetzt „Neu“)
- PDF-Import: PDFs ohne Zeichenbreiten (z. B. aus Koch-Apps, erzeugt mit dart_pdf) lieferten Buchstabensalat – solche Seiten liest die App jetzt über pdfium
- PDF-Import: Zweispaltige Rezepte werden an der echten Lücke zwischen den Spalten getrennt statt immer in der Seitenmitte; umbrochene Zutaten („2 Zucchini, grob“ + „gewürfelt“) werden wieder zu einer Zeile
- PDF-Import: Ausgedruckte Rezeptseiten (z. B. Chefkoch, REWE, LECKER, kochbar, gutekueche im Browser als PDF gespeichert) – Titel aus der größten Schrift (auch zweizeilig), Kopf- und Fußzeilen jeder Seite, Zeitangaben, Symbole, Tipps, Nährwerte, Bildunterschriften und Seiten-Fußbereiche landen nicht mehr in Zutaten oder Anleitung
- PDF-Import: Einspaltiger Fließtext wird nicht mehr in der Seitenmitte zerschnitten, doppelt gedruckte Zeichen („11..“ statt „1.“) werden entfernt, Aufzählungszeichen und Gruppenüberschriften („Für die Fülle“) fallen aus den Zutaten, „Mehl 300 Gramm“ wird zu „300 Gramm Mehl“
- PDF-Import: Zubereitungsschritte mit „•“ gehen nicht verloren, Zutaten ohne Menge wie „Olivenöl zum Braten und für die Form“ bleiben in der Liste, Wörter wie „und so“ in einer Zutat beenden die Zutatenliste nicht mehr, Titel wie „Name - Rezept | Supermarkt“ werden erkannt, und Dateien mit der Endung „.PDF“ werden angenommen

🙏 Die getrennten MHD, den besseren Rezept-Import und die Lesbarkeit im Erscheinungsbild „Wie Home Assistant“ hat [@redfox1921](https://github.com/redfox1921) beigesteuert – danke!

### 2.0.0 – vorherige Version

#### 📷 Barcode-Scan
- Beim Anlegen eines Produkts: Barcode per Kamera (BarcodeDetector, ZXing als Fallback), Handscanner oder EAN-Eingabe erfassen
- Name, Inhalt, Nährwerte und Bild kommen aus Open Food Facts; der Barcode wird gespeichert
- Bereits bekannter Barcode: Menge zubuchen statt Dublette anlegen – bei Packung/Stück 1, bei g/kg/ml/l ist die Packungsgröße aus Open Food Facts vorbelegt und änderbar
- In der Companion-App wird deren nativer Barcode-Scanner genutzt, auch ohne HTTPS
- Im Browser ohne HTTPS (lokale `http://`-Adresse) wird der Barcode per Foto gelesen, weil Browser dort die Live-Kamera sperren
- Neues Feld **Barcode (EAN)** im Produktformular: Ein Scan füllt es, auf der Produktseite lässt sich der Barcode auch nachträglich eintragen oder ändern. Hat ein anderes Produkt denselben Barcode, gibt es einen Hinweis
- Die Suche in der Übersicht findet Produkte auch über den Barcode, auch mit Handscanner. Bleibt genau ein Treffer, öffnet Enter direkt das Produkt
- 🙏 Den Barcode-Scan hat [@redfox1921](https://github.com/redfox1921) beigesteuert – danke!

#### 🗺️ Roadmap
- Neu: In der [ROADMAP.md](https://github.com/jenser1/ha-vorrat-addon/blob/main/ROADMAP.md) steht, woran wir arbeiten und was als Nächstes kommt – Wünsche gern als Issue

#### 🐛 Fehlerbehebungen
- Open Food Facts: Packungsgrößen mit Tausenderpunkt wie „1.000 g“ wurden als 1 g gelesen
- Open Food Facts: Lieferte der Server statt eines Bildes eine Fehlerseite, landete sie als Produktbild – jetzt wird geprüft, ob es wirklich ein Bild ist
