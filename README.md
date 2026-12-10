<p align="center">
  <img src="https://raw.githubusercontent.com/jenser1/ha-vorrat-addon/main/logo.png" width="260" alt="ha-vorrat addon Logo">
</p>

# 🥫 Vorratsverwaltung für Home Assistant

[![PayPal](https://img.shields.io/badge/Sponsor-PayPal-blue?logo=paypal)](https://paypal.me/jenser1)
[![GitHub stars](https://img.shields.io/github/stars/jenser1/ha-vorrat-addon?style=social)](https://github.com/jenser1/ha-vorrat-addon)
[![GitHub release](https://img.shields.io/github/v/release/jenser1/ha-vorrat-addon)](https://github.com/jenser1/ha-vorrat-addon/releases)
[![Erstellt mit Claude Code](https://img.shields.io/badge/Erstellt%20mit-Claude%20Code-D97757)](https://claude.com/claude-code)

Vorrat, Einkaufslisten, Rezepte und Essensplan an einem Ort – als App direkt in Home Assistant. Du nutzt sie am PC im
Browser und auf dem Handy in der Home-Assistant-App, angemeldet mit deinem normalen Home-Assistant-Konto. Alle Daten
bleiben bei dir: kein eigenes Konto, keine Cloud.

> 🤖 **Mit KI erstellt:** Diese App wurde mit künstlicher Intelligenz (Anthropic Claude) über **[Claude Code](https://claude.com/claude-code)** entwickelt.

## 🎬 Kurz gezeigt

https://github.com/user-attachments/assets/2beb3bbe-1006-4bad-8492-f8aa60174484

**Inhalt:** [Funktionen](#-funktionen) · [Installation](#-installation) · [Auf dem Handy](#-auf-dem-handy) ·
[Barcode & Scanner](#-barcode--scanner) · [Einkaufsliste in Home Assistant](#-einkaufsliste-in-home-assistant) ·
[Küchen-Timer in Home Assistant](#-küchen-timer-in-home-assistant) · [Sensoren & Dashboard](#-sensoren--dashboard) ·
[Umstieg von Grocy](#-umstieg-von-grocy) · [Daten & Speicherbedarf](#-daten--speicherbedarf) · [Was als Nächstes kommt](#-was-als-nächstes-kommt) ·
[Mitmachen](#-mitmachen--feedback) · [Changelog](#-changelog)

---

## ✨ Funktionen

### 📦 Vorrat
- Produkte mit Menge, Einheit, Lagerort und Kategorie – die Menge änderst du direkt in der Übersicht mit ➖ / ➕
- **MHD im Blick:** farbige Warnung (grün / gelb / rot / grau). Gleiche Produkte mit verschiedenem MHD stehen in einer
  Zeile mit Gesamtmenge und je MHD einem Schildchen („2 × 20.10.2027“)
- **Gesamtpreis:** je Produkt und für den ganzen Vorrat, auch je Kategorie oder Lagerort (für Produkte mit Preis)
- **Mindestmengen:** Warnung, wenn ein Produkt knapp wird – gezählt über alle MHD und Lagerorte; auf Wunsch kommt es
  dann gleich auf die Einkaufsliste
- **⚖️ Packungsinhalt:** z. B. 500 g je Packung – die Übersicht zeigt dann „3 Packung · à 500 g · 1,5 kg“
- **Angebrochen:** Füllstand der offenen Packung per Schieberegler (mit Packungsinhalt auch „noch 300 g“); unter 15 %
  wird die Packung abgezogen
- **❄️ Einfrieren & 🥫 Einkochen:** Reste und Garten-Ernte mit Behälter, Kennzeichnung, Herkunft und automatischem
  „Verbrauchen bis“; Lagerorte lassen sich als Gefrierfach markieren
- **Bild & Nährwerte** per Foto oder automatisch aus **Open Food Facts** (per Barcode oder Namenssuche)
- **✏️ Alles an einem Platz:** Ein Klick auf den Produktnamen öffnet die Produktseite – alle Angaben in einem Formular,
  dazu, in welchen Rezepten das Produkt vorkommt

### 📷 Barcode-Scan
- **Scannen beim Anlegen** mit der Handykamera, dem Scanner der Home-Assistant-App (Android & iPhone), per Foto oder mit
  einem Handscanner – Name, Packungsinhalt, Nährwerte und Bild kommen aus Open Food Facts. Ein schon bekannter Barcode
  bucht nur die Menge zu
- **Scannen an der Suche:** 📷 in der Übersicht – das Produkt öffnet sich direkt
- **Mehrere Barcodes pro Produkt** – z. B. je Marke einer; ein 6er-Pack bucht auf Wunsch gleich 6
- **Unbekannter Barcode** (z. B. eine andere Marke): einem vorhandenen Produkt zuordnen statt neu anlegen
- **📟 Scan-Station** fürs Küchen-Tablet: Modus wählen, dann bucht jeder Scan sofort – ein, aus oder auf die Einkaufsliste
- **🔌 Scanner an Home Assistant** (z. B. ESP32): bucht ohne Handy, auch wenn die App nirgends offen ist
- **Fester Modus je Gerät:** z. B. der Handscanner bucht immer aus, das Handy immer ein

→ [So funktioniert das Scannen](#-barcode--scanner)

### 🛒 Einkaufslisten
- **Mehrere Listen** – z. B. Edeka, Aldi, Drogerie – mit Drag & Drop und Preisen (Einzelpreis × Menge = Gesamtpreis)
- **Abhaken & einbuchen:** Gekauftes landet mit einem Klick im Vorrat. Jeder Eintrag kennt sein Produkt; passt einer zu
  keinem, wählst du beim Einbuchen ein vorhandenes Produkt oder legst ein neues an
- **Preis und Geschäft je Produkt:** einmal auf der Produktseite eintragen – dann landet es beim Scan und beim
  automatischen Nachkaufen auf der richtigen Liste, gleich mit Preis. Ein auf der Liste geänderter Preis wird beim
  Produkt gespeichert
- **⚡ Auto:** alles unter Mindestmenge auf die Liste – per Knopf oder automatisch beim Ausbuchen
- **Per Scan:** leere Packung scannen → steht auf der Liste. Im Laden mit „📷 Abhaken“ abhaken, zu Hause mit
  „📦 Alle buchen“ einbuchen
- **Fehlende Rezept-Zutaten** mit einem Klick auf die Liste – auch aus dem Essensplaner
- **In Home Assistant:** jede Liste als eigene To-do-Liste – im Laden in der Home-Assistant-App abhaken, per
  Sprachassistent ergänzen ([so geht's](#-einkaufsliste-in-home-assistant))

### 📖 Rezepte
- **Import** aus dem Web (Chefkoch, Kaufland, Lidl und hunderte weitere Seiten), aus PDF (mit Spalten-Erkennung, auch
  für im Browser als PDF gespeicherte Seiten) oder aus freiem Text (Instagram, Facebook, WhatsApp, Koch-App) mit
  Vorschau zum Korrigieren – Zutaten werden in Menge, Einheit und Name zerlegt
- **📷 Aus Fotos per KI:** Kochbuchseite, Zettel oder Screenshot fotografieren oder aus der Galerie wählen (bis zu
  5 Fotos, Reihenfolge änderbar) – der KI-Dienst aus deinem Home Assistant (AI Task) liest den Text, danach dieselbe
  Vorschau wie beim Text-Import. Nur sichtbar, wenn in HA ein KI-Dienst eingerichtet ist, der Bilder annimmt; die
  Fotos werden nach dem Lesen gelöscht
- **Vorrat-Abgleich mit echten Mengen:** rechnet g ↔ kg, ml ↔ l und Packungen um, zählt alle Lagerorte zusammen und
  erkennt Schreibweisen (Zwiebel/Zwiebeln, Hackfleisch/Gehacktes, „Mehl (Type 405)“)
  - ✅ genug da · ⚠️ zu wenig · 🛒 fehlt · ❓ unsicher (nur ähnlicher Name, z. B. Kokosmilch ↔ Milch) · ➖ nicht geprüft
    (z. B. Leitungswasser)
  - **🔗 Zuordnung merken:** eine Zutat einmal einem Produkt zuordnen – gilt dann für alle Rezepte
  - „Fehlende Zutaten hinzufügen“ schreibt die echte Fehlmenge auf die Einkaufsliste – bei Packungsware als ganze Packungen
- **👥 Portionen umrechnen:** Rezept für 4, du kochst für 2? Alle Mengen, der Abgleich, die Einkaufsliste und
  „🍳 Gekocht“ rechnen mit (lesbar als 1½ Eier, ¾ Packung, 188 g)
- **👨‍🍳 Kochmodus:** Schritt für Schritt im Vollbild – große Schrift, Fortschrittsbalken, einblendbare Zutaten, der
  Bildschirm bleibt an
- **📷 Fotos, ⏱️ Zeiten** (Vorbereitung, Kochen/Backen, gesamt) **und 🗓️ Saison & Anlass** (Jahreszeiten, Ostern,
  Weihnachten, eigene Anlässe) – Foto und Zeiten kommen beim Import gleich mit
- Filter und Sortierung nach Kategorie

### 📅 Essensplaner
- Wochenansicht mit Frühstück, Mittag und Abend – je Mahlzeit ein Rezept oder freier Text, mit Personenzahl
- Fehlende Zutaten direkt auf die Einkaufsliste; „Zum Essensplan“ auf jeder Rezeptseite
- **Kalender von Home Assistant** im Zwei-Wege-Abgleich – dort gelöschte Mahlzeiten verschwinden auch im Planer

### ⏲️ Küchen-Timer
- ⏲️-Knopf unten rechts auf jeder Seite – feste Zeiten (5–60 Min), freie Minuten oder im Kochmodus die Zeiten aus dem Rezept
- Läuft in der App auf dem Server: Seite wechseln oder Tab schließen – der Timer läuft weiter
- Ist er fertig: Piep / Vibration im Browser, Meldung an Home Assistant und auf Wunsch eine Push-Nachricht aufs Handy
  ([so geht's](#-küchen-timer-in-home-assistant))

### 🏠 Außerdem
- **📥 Umstieg von Grocy:** Produkte, Barcodes, Bestand mit MHD und Lagerorte übernehmen ([so geht's](#-umstieg-von-grocy))
- **Sensoren** für Dashboard und Automationen – abgelaufen, bald ablaufend, Einkaufsliste u. a.
  ([Übersicht](#-sensoren--dashboard))
- **Aussehen:** ☀️ Hell, 🌙 Dunkel, 🏠 Wie Home Assistant (übernimmt live dein HA-Theme samt Hintergrund) oder
  🔮 Glas (Farbverlauf, durchscheinende Karten) – dazu 6 Akzentfarben
- **Sprachen:** Deutsch, Englisch, Französisch, Spanisch · **Währungen:** € Euro, CHF Franken, £ Pfund, $ Dollar
- **Fürs Handy gemacht:** Navigation unten, große Touch-Flächen, kein versehentlicher Zoom – läuft in der
  Home-Assistant-App ([Anleitung](#-auf-dem-handy))

---

## 🔧 Installation

1. In Home Assistant **Einstellungen → Apps → App-Store** → ⋮ (oben rechts) → **Repositories**
   <br><sub>Bis Home Assistant 2026.1 hießen Apps noch „Add-ons“: *Einstellungen → Add-ons → Add-on Store → ⋮ → Repositories*</sub>
2. Diese Adresse hinzufügen: `https://github.com/jenser1/ha-vorrat-addon`
3. **Vorratsverwaltung** installieren und starten
4. Auf der Info-Seite **„In der Seitenleiste anzeigen“** einschalten – dann steht die Vorratsverwaltung links in der
   Seitenleiste von Home Assistant, **im Browser und in der Home-Assistant-App auf dem Handy**, auch für Benutzer
   **ohne Admin-Rechte** (z. B. die ganze Familie)

Updates kommen wie bei jeder App über Home Assistant, samt Hinweis, was neu ist. Deine Daten bleiben dabei erhalten
([wo sie liegen](#-daten--speicherbedarf)).

---

## 📱 Auf dem Handy

Die Vorratsverwaltung ist **keine eigene Handy-App**: Sie läuft *in* Home Assistant. Auf dem Handy öffnest du sie in der
offiziellen, kostenlosen **Home-Assistant-App** (Companion-App) – genau wie dein Dashboard.

### Einrichten (einmalig)
1. Home-Assistant-App installieren – [Android (Google Play)](https://play.google.com/store/apps/details?id=io.homeassistant.companion.android) · [iPhone/iPad (App Store)](https://apps.apple.com/app/id1099568401) – und mit deinem Home Assistant verbinden.
2. In Home Assistant: **Einstellungen → Apps → Vorratsverwaltung → Info** → **„In der Seitenleiste anzeigen“** einschalten (wie bei der Installation).
3. In der App die **Seitenleiste** öffnen (☰ oben links oder vom linken Rand wischen) → **Vorratsverwaltung** antippen.

### Gut zu wissen
- 🔐 **Anmeldung:** dein normales Home-Assistant-Konto – kein extra Passwort. Die Daten bleiben bei dir in Home Assistant.
- 🏠 **Zuhause** im WLAN klappt es sofort. 🌍 **Unterwegs** (z. B. im Supermarkt mit der Einkaufsliste) nur, wenn deine
  Home-Assistant-App auch von außen verbunden ist – z. B. über *Home Assistant Cloud (Nabu Casa)* oder eine eigene
  externe Adresse. Für die Vorratsverwaltung selbst muss **kein Port** freigegeben werden: Sie läuft geschützt über
  Home Assistant (Ingress).
- 🔔 Die Nachrichten des **Küchen-Timers** kommen ebenfalls über die Home-Assistant-App
  ([Küchen-Timer in Home Assistant](#-küchen-timer-in-home-assistant)).
- 👨‍🍳 **Kochmodus – Bildschirm anlassen:** Auf Android in der App unter **Einstellungen → Companion-App** (weiter unten)
  *„Keep screen on“* (Bildschirm eingeschaltet lassen) aktivieren – dann geht das Display nicht aus, solange die App
  offen ist. Die eingebaute „Bildschirm bleibt an“-Funktion des Kochmodus braucht dagegen eine HTTPS-Verbindung
  (z. B. Nabu Casa) und klappt nicht auf jedem Handy.

### Tipp: eigenes Symbol auf dem Startbildschirm
Damit sich die Vorratsverwaltung mit einem Tipp **direkt** öffnet, ohne Umweg über die Seitenleiste:

1. **Pfad herausfinden:** Home Assistant am PC im Browser öffnen, links auf **Vorratsverwaltung** klicken und in der Adresszeile den Teil **nach** der Portnummer bzw. Domain abschreiben – z. B. `/a1b2c3d4_vorratsverwaltung`. Die Zeichen vor `_vorratsverwaltung` sind bei jeder Installation anders, also bitte deinen eigenen Pfad nehmen.
2. **Android** (ab Android 8): Home-Assistant-App → **Einstellungen → Companion-App → Verknüpfungen** (engl. *Manage Shortcuts*) → neue Verknüpfung anlegen: Name z. B. „Vorrat“, Typ **Dashboard**, als **Pfad** deinen Pfad von oben (z. B. `/a1b2c3d4_vorratsverwaltung`) → auf dem **Startbildschirm ablegen**.
3. **iPhone/iPad:** App **Kurzbefehle** → **+** → Aktion **„URL öffnen“** mit `homeassistant://navigate/a1b2c3d4_vorratsverwaltung` (deinen Pfad ohne den ersten `/` einsetzen) → Teilen-Symbol → **„Zum Home-Bildschirm“**.

### Ohne App
Geht auch im **Handy-Browser**: Home Assistant öffnen (gleiche Adresse wie am PC) → Seitenleiste → **Vorratsverwaltung**.
Bequemer und mit Push-Nachrichten ist aber die Home-Assistant-App.

---

## 📷 Barcode & Scanner

Scannen geht auf drei Wegen – je nachdem, welches Gerät du hast und ob dabei die App offen sein soll:

| Weg | Womit | Gut für | Muss die App offen sein? |
|---|---|---|---|
| **📷 Scan in der App** | Handykamera, Scanner der Home-Assistant-App, Handscanner | einzelne Produkte anlegen, suchen, auf die Liste setzen | ja |
| **📟 Scan-Station** | Handscanner am Tablet oder PC, Kamera am Handy | viele Packungen am Stück ein- oder ausbuchen | ja – die Seite Scan-Station |
| **🔌 Scanner an Home Assistant** | z. B. ESP32 mit Scanner-Modul | fest in der Küche: scannen, fertig | **nein** – bucht im Hintergrund |

Produktdaten wie Name, Packungsinhalt, Nährwerte und Bild holt die App aus **[Open Food Facts](https://world.openfoodfacts.org)**,
einer freien Produktdatenbank.

### 📷 Scan in der App
Überall, wo ein 📷 steht, kannst du einen Barcode scannen. In der Home-Assistant-App öffnet sich deren Scanner (Android &
iPhone), im Browser die Kamera.

- **Neues Produkt:** scannen, Angaben prüfen, speichern. Ist der Barcode schon bekannt, bucht die App nur die Menge
  dazu – auf Wunsch mit eigenem MHD.
- **Suche in der Übersicht:** 📷 antippen – das Produkt öffnet sich direkt. Die Suche findet Produkte auch über die
  eingetippte EAN oder einen Handscanner.
- **Produktseite:** Unter „Barcodes (EAN)“ trägst du beliebig viele Barcodes ein, siehe
  [Mehrere Barcodes pro Produkt](#mehrere-barcodes-pro-produkt).
- **Einkaufsliste:** 📷 bei „Artikel hinzufügen“ setzt eine leere Packung auf die Liste; „📷 Abhaken“ hakt im Laden je
  Scan eine Packung ab.
- **Unbekannter Barcode** (z. B. eine andere Marke): „➕ Neu anlegen“ oder „🔗 Vorhandenem Produkt zuordnen“ – dann
  gehört er künftig zu diesem Produkt, zusätzlich zu den Barcodes, die es schon hat.

#### Mehrere Barcodes pro Produkt
Zwei Marken Mehl, einzelne Packung und 6er-Pack: Alle Barcodes können zum selben Produkt gehören. Auf der Produktseite
(Klick auf den Namen) unter „Barcodes (EAN)“ mit **📷 Barcode scannen** oder **➕ Weiterer Barcode** ergänzen, dann
**💾 Speichern**. Je Barcode kannst du dazu angeben:

- **Bezeichnung** – nur für dich, z. B. „Marke B, 6er-Pack“.
- **Menge je Scan** – so viel bucht ein Scan, beim Ein- und beim Ausbuchen. Beim 6er-Pack also `6`. Bleibt das Feld leer,
  zählt eine Packung, bei Produkten in g/kg/ml/l die Packungsgröße aus Open Food Facts.

Die Barcodes gelten für das ganze Produkt, also für alle MHD und Lagerorte.

### 📟 Scan-Station
Eine eigene Seite zum Ein- und Ausbuchen am Stück, z. B. auf einem Tablet in der Küche (Seitenleiste → *Scan-Station*,
in der Übersicht 📟):

1. Oben wählen, was ein Scan tun soll: **📥 Einbuchen**, **📤 Ausbuchen** oder **🛒 Einkaufsliste**.
2. Scannen – jeder Scan bucht sofort, ohne weiteren Klick. Das Ergebnis steht groß da, dazu ein kurzer Piep (🔊 oben
   rechts schaltet ihn ab) und die Liste der letzten Scans.

**Handscanner anschließen** (USB oder Bluetooth):
- Der Scanner kommt an **das Gerät, auf dem die Scan-Station offen ist** – PC, Laptop oder Tablet –, **nicht** an den
  Home-Assistant-Server. Er verhält sich wie eine Tastatur und „tippt“ den Barcode in die offene Seite. (Ein Scanner direkt
  am Home-Assistant-Server ist ein anderer Weg, siehe [Scanner an Home Assistant](#-scanner-an-home-assistant).)
- Einfach scannen, ohne vorher ins Feld zu klicken – die Station fängt den Scan auch ab, wenn der Cursor woanders steht.
  Am Tablet bleibt die Bildschirmtastatur zu; zum Eintippen eines Barcodes ⌨️ antippen.
- Der Scanner muss nach dem Code ein **Enter** senden. Das ist bei den meisten ab Werk so; sonst laut Anleitung des
  Scanners „Enter“ bzw. „CR“ als Abschluss einstellen.
- **Ohne Scanner ausprobieren:** Barcode ins Feld tippen und Enter drücken – das zählt genauso als Handscanner, auch für
  den festen Modus.
- Zwei gleiche Scans hintereinander sind zwei Packungen.

**Außerdem:**
- **Kamera** (📷): Im Browser bleibt die Kamera offen und bucht jede Packung, die ins Bild kommt – dieselbe Packung erst
  wieder, wenn sie kurz aus dem Bild war. In der Home-Assistant-App öffnet 📷 deren Scanner für je einen Barcode.
- **Unbekannter Barcode:** „➕ Neu anlegen“ oder „🔗 Vorhandenem Produkt zuordnen“ – danach wird gleich gebucht. Fehlt bei
  g/ml-Produkten die Packungsgröße, fragt die Station nach der Menge.
- **Fester Modus:** Handscanner und Kamera / Handy können je einen festen Modus bekommen (siehe
  [Modus je Scanner](#modus-je-scanner)) – z. B. der Handscanner am Tablet bucht immer aus, das Handy immer ein. Die
  Station zeigt das oben an; sind beide fest, verschwinden die Kacheln.
- **Lesezeichen:** Mit `?modus=ein`, `?modus=aus` oder `?modus=liste` am Ende der Adresse ist der Modus gleich gewählt.

> 💡 Die Scan-Station bucht nur, solange sie offen ist – am Tablet also die Seite offen lassen und den Bildschirm nicht
> ausgehen lassen. Ganz ohne offene App bucht nur ein [Scanner an Home Assistant](#-scanner-an-home-assistant).

### 🔌 Scanner an Home Assistant
Ein Scanner, der an Home Assistant hängt, bucht ohne Handy und ohne dass die App irgendwo offen ist – die App lauscht im
Hintergrund. Im Alltag erprobt ist ein ESP32 mit Scanner-Modul ([ohne Löten](#ein-scanner-ohne-löten)). Es gibt zwei Wege:

**① Fester Modus – ganz ohne Automation** (ESP32 mit ESPHome): Scanne einmal. Danach steht der Scanner in den
Einstellungen unter [Modus je Scanner](#modus-je-scanner) mit seinem Gerätenamen (🔌). Dort z. B. „immer 📤 Ausbuchen“
wählen – ab jetzt bucht die App jeden Scan direkt. Ohne festen Modus bucht sie von sich aus nichts.

**② Über eine Automation** (jeder Scanner, den Home Assistant auslesen kann – auch ein USB-Scanner direkt am
Home-Assistant-Server – und wechselnder Modus): Eine Automation reicht den Code als Event `vorrat_scan` an die App
weiter – den Modus wählst du z. B. über einen Helfer oder per Fernbedienung
([Event und Beispiele](#automationen-event-und-beispiele)).

> 💡 Steigst du von ② auf ① um, kann die Automation weg. Bleibt sie an, zählt derselbe Code im selben Modus innerhalb
> von 2 Sekunden trotzdem nur einmal.

#### Ein Scanner ohne Löten
Erprobt ist ein **M5Stack Atom Lite** auf einer **Atomic QRCode2 Base**: einfach zusammenstecken, per USB-C einmal mit ESPHome bespielen, danach Updates per WLAN. Die ESPHome-Konfiguration gibt es fertig im Projekt [dvejsada/ha-barcode-scanner](https://github.com/dvejsada/ha-barcode-scanner) (eigene Lizenz, darum hier nur verlinkt). Sie feuert bei jedem Scan das Event `esphome.barcode_scanned` mit `barcode` und `device` und liest nach einem Druck auf den Knopf oben am Atom (oder auf die Entität *„Test Manual Scan“*).

Praxistipps:
- **Lesezeit:** In der Konfiguration `scan_timeout: 10s` statt `3s` setzen – sonst bleibt kaum Zeit, das Produkt vor das Fenster zu halten. Nach dem ersten erkannten Code hört der Scanner ohnehin sofort auf.
- **Gerätename kurz halten:** Der ESPHome-Assistent baut aus dem Namen den Namen des Ersatz-WLANs (*„… Fallback Hotspot“*). Ist der länger als 32 Bytes (Umlaute zählen doppelt), bricht er mit *„SSID can't be longer than 32 bytes“* ab.
- **Erstinstallation vom Rechner:** Läuft Home Assistant ohne HTTPS, öffnet *„An diesen Computer angeschlossen“* den Flasher auf web.esphome.io – das braucht Chrome oder Edge, Safari kann es nicht.

### ⚙️ Einstellungen: „📷 Scanner & Nachkaufen“
- **Verbindung:** 🟢 heißt, die App ist mit Home Assistant verbunden und hört auf Scanner; darunter steht der letzte Scan.
- **Modus je Scanner:** siehe unten.
- **Unter Mindestmenge automatisch auf die Einkaufsliste:** Fällt ein Produkt beim Ausbuchen (per Scan oder mit ➖ in
  der App) unter seine Mindestmenge, kommt es mit der fehlenden Menge auf die Liste – wenn es nicht schon auf einer
  Liste steht. Produkte ohne Mindestmenge kommen nie automatisch auf die Liste.
- **Ziel-Liste:** wohin Scans und automatische Einträge kommen (Standard: die älteste Liste). Hat ein Produkt auf seiner
  Produktseite ein **Geschäft**, kommt es stattdessen auf dessen Liste.

#### Modus je Scanner
Hier steht jeder Scanner mit seinem Namen und bekommt auf Wunsch einen festen Modus, der für jeden seiner Scans gilt:

| Zeile | erscheint | ohne festen Modus | mit festem Modus |
|---|---|---|---|
| ⌨️ **Handscanner** (auch eingetippte Barcodes) | immer | die gewählte Kachel der Scan-Station | bucht immer so |
| 📱 **Kamera / Handy** (auch der Scanner der HA-App) | immer | die gewählte Kachel der Scan-Station | bucht immer so |
| 🔌 **ESP32** mit seinem Gerätenamen | nach dem ersten Scan | bucht nur über eine Automation | bucht direkt – keine Automation nötig |
| 📷 **andere Scanner** mit ihrer `quelle` | sobald ein `vorrat_scan` eine `quelle` mitschickt | `modus` aus dem Event | fester Modus statt `modus` aus dem Event |

✕ nimmt einen Scanner wieder aus der Liste (z. B. nach einem Tippfehler); scannt er wieder, erscheint er neu.

### Was beim Buchen passiert
Gilt für die Scan-Station und für Scanner an Home Assistant gleichermaßen:

- **📤 Ausbuchen** (`aus`) – der Bestand sinkt (nie unter 0). Mit der Einstellung *„Unter Mindestmenge automatisch auf
  die Einkaufsliste“* kommt das Produkt auf die Liste, sobald es unter seine Mindestmenge fällt.
- **📥 Einbuchen** (`ein`) – der Bestand steigt. Steht das Produkt (fest verknüpft) auf der Einkaufsliste, wird der
  Eintrag gleich abgehakt; Freitext-Einträge bleiben stehen.
- **🛒 Einkaufsliste** (`liste`) – das Produkt kommt auf die Liste: mit der Menge, die bis zur Mindestmenge fehlt, sonst
  eine Packung – und nie doppelt.
- **Wie viel?** Die [Menge je Scan](#mehrere-barcodes-pro-produkt), die beim Barcode eingetragen ist – sonst eine Packung,
  bei Produkten in g/kg/ml/l die Packungsgröße aus Open Food Facts.
- **Mehrere Zeilen** eines Produkts (anderes MHD, anderer Lagerort): gebucht wird dieselbe Zeile wie beim Scan in der
  App – zuerst Zeilen mit Bestand, Eingefrorenes, Eingekochtes und Gefrierfach nur, wenn sonst nichts da ist, dann die mit
  dem frühesten MHD. Reicht diese Zeile beim Ausbuchen mehrerer Packungen nicht, kommt der Rest aus den nächsten.
  Bestand und Mindestmenge gelten für das ganze Produkt.

### Automationen: Event und Beispiele
Für Scanner ohne festen Modus, für wechselnde Modi und für Ansagen. Die App lauscht auf das **Event `vorrat_scan`**:

| Feld | Pflicht | Bedeutung |
|------|---------|-----------|
| `barcode` | ja | der gescannte Code (EAN/UPC, nur Ziffern) |
| `modus` | ja¹ | `aus` = leer/verbraucht · `ein` = aufgefüllt · `liste` = auf die Einkaufsliste |
| `menge` | nein | Menge in der Einheit des Produkts; ohne Angabe die Menge je Scan des Barcodes, sonst eine Packung |
| `quelle` | nein | Name des Scanners – kommt in der Rückmeldung zurück; der Scanner erscheint damit unter [Modus je Scanner](#modus-je-scanner) |

¹ Nicht nötig, wenn der Scanner (`quelle`) einen festen Modus hat – der gilt dann immer, auch wenn das Event einen anderen `modus` mitschickt.

- **Unbekannter Barcode:** Es wird nichts angelegt; die Rückmeldung sagt „unbekannt“ (mit dem Namen aus Open Food Facts,
  falls bekannt). Den Barcode dann einmal in der App einem Produkt geben: mit 📷 an der Suche scannen und
  „➕ Neu anlegen“ oder „🔗 Vorhandenem Produkt zuordnen“ wählen.
- **Doppel-Lesungen:** Derselbe Code im selben Modus innerhalb von 2 Sekunden zählt nur einmal.
- Nach einem Neustart von Home Assistant verbindet sich die App von selbst wieder.

**Rückmeldung:** Nach jedem Scan – ob über das Event oder direkt vom ESP32 – feuert die App **`vorrat_scan_ergebnis`**,
z. B. für eine Ansage, eine LED oder einen Piep am Scanner:

| Feld | Inhalt |
|---|---|
| `status`, `erfolg` | `ok`, `unbekannt` oder `fehler`; `erfolg` ist `true`, wenn gebucht wurde |
| `meldung` | ganzer Satz, z. B. *„Milch: noch 1 Packung im Vorrat.“* |
| `meldung_kurz` | kurz für Ansagen beim Einscannen am Stück, z. B. *„Milch, jetzt 3“* |
| `produkt`, `bestand`, `einheit` | das gebuchte Produkt und sein neuer Bestand |
| `unter_mindestmenge`, `auf_einkaufsliste` | `true` / `false` |
| `modus`, `modus_fest` | der tatsächlich gebuchte Modus; `modus_fest` ist `true`, wenn der feste Modus des Scanners galt |
| `quelle` | Name des Scanners (beim ESP32 ohne Automation sein Gerätename) |

> 💡 **Ohne Scanner ausprobieren:** *Entwicklerwerkzeuge → Ereignisse → Ereignis auslösen*: Ereignistyp `vorrat_scan`,
> Daten `{"barcode": "4012345678901", "modus": "aus"}` (Barcode eines Produkts aus deinem Vorrat). Die Antwort siehst
> du, wenn du vorher in einem zweiten Tab auf `vorrat_scan_ergebnis` lauschst.

#### Beispiel 1: Scanner-Code an die App weitergeben
Den Modus wählst du über einen Helfer: *Einstellungen → Geräte & Dienste → Helfer → Dropdown* mit den Optionen `aus`, `ein`, `liste` (hier `input_select.vorrat_scan_modus`, Anfangswert `aus`). `DEIN_SCANNER` ist der ESPHome-Name deines Scanners; als `quelle` geht er mit, so steht der Scanner nur einmal unter *Modus je Scanner*:

```yaml
alias: 📷 Scanner → Vorratsverwaltung
mode: queued
triggers:
  - trigger: event
    event_type: esphome.barcode_scanned
    event_data:
      device: DEIN_SCANNER
actions:
  - event: vorrat_scan
    event_data:
      barcode: "{{ trigger.event.data.barcode }}"
      modus: "{{ states('input_select.vorrat_scan_modus') }}"
      quelle: "{{ trigger.event.data.device }}"
```
Tut der Scanner immer dasselbe, brauchst du diese Automation nicht – ein [fester Modus](#-scanner-an-home-assistant)
reicht. Sie lohnt sich, wenn der Modus wechseln soll (Helfer, Fernbedienung wie in Beispiel 2).

#### Beispiel 2: Modus per Fernbedienung wählen – der Scanner liest gleich mit
Jede Fernbedienung geht; hier die Tasten einer Zigbee2MQTT-Fernbedienung. Nach dem Moduswechsel wird die Scan-Taste des Scanners gedrückt, so muss niemand an den Knopf am Atom:

```yaml
alias: 📷 Scan-Modus per Fernbedienung
mode: queued
triggers:
  - trigger: mqtt
    topic: zigbee2mqtt/DEINE_FERNBEDIENUNG/action
    payload: "off"
    id: aus
  - trigger: mqtt
    topic: zigbee2mqtt/DEINE_FERNBEDIENUNG/action
    payload: "on"
    id: ein
  - trigger: mqtt
    topic: zigbee2mqtt/DEINE_FERNBEDIENUNG/action
    payload: arrow_left_click
    id: liste
actions:
  - action: input_select.select_option
    target:
      entity_id: input_select.vorrat_scan_modus
    data:
      option: "{{ trigger.id }}"
  - action: button.press
    target:
      entity_id: button.DEIN_SCANNER_TEST_MANUAL_SCAN
```

#### Beispiel 3: Einkäufe am Stück einscannen
Im Modus `ein` und `liste` startet der Scanner nach jedem erkannten Code von selbst wieder – 3 Sekunden Pause zum Wegnehmen, dann liest er wieder. Kommt nichts mehr, hört er nach seiner Lesezeit auf:

```yaml
alias: 📷 Weiterscannen
mode: restart
triggers:
  - trigger: event
    event_type: esphome.barcode_scanned
    event_data:
      device: DEIN_SCANNER
conditions:
  - condition: state
    entity_id: input_select.vorrat_scan_modus
    state: [ein, liste]
actions:
  - delay:
      seconds: 3
  - action: button.press
    target:
      entity_id: button.DEIN_SCANNER_TEST_MANUAL_SCAN
```
Tipp: Damit niemand versehentlich im Modus `ein` bleibt, den Modus 2 Minuten nach dem letzten Scan per Automation zurück auf `aus` stellen.

#### Beispiel 4: Ansage, was gebucht wurde
`meldung_kurz` hält die Ansagen beim Einscannen kurz, sodass sie sich nicht stauen:

```yaml
alias: 📷 Scan – Ansage
mode: queued
triggers:
  - trigger: event
    event_type: vorrat_scan_ergebnis
    event_data:
      quelle: DEIN_SCANNER
actions:
  - action: tts.speak
    target:
      entity_id: tts.DEINE_TTS_ENGINE
    data:
      media_player_entity_id: media_player.DEIN_LAUTSPRECHER
      message: "{{ trigger.event.data.meldung_kurz }}"
```
Statt einer Ansage geht genauso eine LED oder ein Piepton am Scanner: `trigger.event.data.status` ist `ok`, `unbekannt` oder `fehler`.

---

## 🔄 Einkaufsliste in Home Assistant

Jede Einkaufsliste der App lässt sich in eine eigene **To-do-Liste von Home Assistant** spiegeln – z. B. „Edeka“ in die
eingebaute *Einkaufsliste* und „Aldi“ in eine *Lokale To-do-Liste* namens „Aldi“. Dann kannst du im Laden in der
Home-Assistant-App abhaken oder per Sprachassistent sagen *„Füge Milch zur Einkaufsliste hinzu“*.

**Einrichten:**
1. Weitere To-do-Listen legst du in Home Assistant an: *Einstellungen → Geräte & Dienste → Integration hinzufügen →
   „Lokale To-do-Liste“* (die eingebaute *Einkaufsliste* gibt es schon).
2. In der App unter *Einstellungen → „🔄 Einkaufslisten mit Home Assistant abgleichen“* steht jede Liste mit einem
   Auswahlfeld: die passende To-do-Liste wählen oder „kein Abgleich“. Zur Auswahl stehen alle To-do-Listen deiner HA, in
   denen man Einträge anlegen, ändern und löschen kann. Jede To-do-Liste gehört zu höchstens einer Liste der App.
3. Einmal für alle Listen festlegen, ob in Home Assistant Abgehaktes gleich in den Vorrat gebucht wird.

**Was abgeglichen wird** – die App bleibt die führende Liste, Änderungen kommen aber in beide Richtungen an:

| In der App … | In Home Assistant … |
|---|---|
| Eintrag hinzugefügt (auch per Scan oder „⚡ Auto“) → erscheint in HA | Eintrag hinzugefügt (z. B. per Sprache) → erscheint in der App, mit dem Produkt gleichen Namens verknüpft |
| abgehakt / zurückgenommen → in HA ebenso | abgehakt → in der App erledigt; auf Wunsch eingebucht (nur mit Produkt verknüpfte Einträge) |
| Menge oder Name geändert → Text in HA angepasst | umbenannt, auch mit Menge wie „Eier (10 Stück)“ → in der App übernommen |
| gelöscht oder „Erledigte löschen“ → in HA weg | gelöscht → in der App weg |

- In HA steht die Menge im Text, z. B. *„Milch (2 Packung)“* oder *„Mehl (1 kg)“* – bei 1 Stück/Packung nur der Name.
  (Die eingebaute Einkaufsliste von HA hat kein Feld für eine Beschreibung.)
- Beim **ersten Abgleich** kommen offene Einträge der HA-Liste in die App; gleichnamige Einträge werden zusammengelegt,
  bereits abgehakte HA-Einträge bleiben außen vor.
- Wird in HA ein Eintrag gelöscht, verschwindet er auch in der App – außer er ist abgehakt, aber noch nicht eingebucht
  (z. B. im Laden abgehakt, dann „Abgehakte entfernen“): Der bleibt für „📦 Alle buchen“ in der App stehen.
- Bekommt eine To-do-Liste eine **andere Liste der App**, zeigt sie danach deren Einträge – die Einträge der bisherigen
  Liste werden nicht in die neue kopiert. Schaltest du einen Abgleich ab (oder löschst die Liste in der App), bleiben die
  Einträge auf der To-do-Liste stehen.
- Ist Home Assistant gerade nicht erreichbar, wird nichts gelöscht – der Abgleich läuft beim nächsten Mal nach.

---

## 🔔 Küchen-Timer in Home Assistant

Läuft ein Timer ab, meldet die App das an Home Assistant – auf **jeder** Installation gleich:
- **Event** `vorrat_kochtimer_fertig` (Daten: `label`, `rezept`, `sekunden`)
- **Sensor** `sensor.vorrat_kochtimer`: `idle` → `läuft` → `fertig` (bleibt 10 Min) → `idle`

**Einstellungen → „⏲️ Küchen-Timer → Home Assistant“:** Handy für die direkte Push-Nachricht wählen (die Liste kommt aus
deinem eigenen Home Assistant), Nachrichtentext mit `{label}`, `{rezept}`, `{zeit}` anpassen – und mit **🔔 Test senden**
alles sofort auslösen, ohne auf einen Timer zu warten.

Für mehr (laut klingeln, Ansage auf einem Lautsprecher) eine eigene Automation anlegen. Als Auslöser am einfachsten den
**Sensor** nehmen – der ist im Automations-Editor auswählbar; das Event taucht in keiner Liste auf, weil es nur im Moment
des Feuerns existiert.

### Beispiel 1: Handy laut klingeln lassen
Durchbricht Lautlos / „Nicht stören“ – Android über den Wecker-Kanal, iPhone als kritische Mitteilung (einmalig in der App erlauben). Beides in einer Automation; jedes Handy nimmt sich, was es versteht:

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
Tipp Android: *Android-Einstellungen (am Handy) → Apps → Home Assistant → Benachrichtigungen → alarm_stream* → einen Klingelton wählen, dann klingelt es wie ein Wecker. Nutzt du diese Automation, die direkte Push-Nachricht in der App auf „keine“ stellen (sonst kommen zwei Nachrichten).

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

## 📊 Sensoren & Dashboard

Diese Sensoren legt die App in Home Assistant von selbst an – für Dashboard-Karten und Automationen:

| Sensor | Beschreibung |
|--------|-------------|
| `sensor.vorrat_abgelaufen` | Anzahl abgelaufener Produkte |
| `sensor.vorrat_bald_ablaufend` | Ablaufend in ≤ 7 Tagen |
| `sensor.vorrat_kritisch` | Ablaufend in ≤ 3 Tagen |
| `sensor.vorrat_unter_mindestmenge` | Unter Mindestmenge |
| `sensor.vorrat_gesamt` | Gesamtanzahl Produkte |
| `sensor.vorrat_einkaufsliste` | Offene Artikel in Einkaufslisten |
| `sensor.vorrat_tiefkuehl` | Anzahl eingefrorener Produkte |
| `sensor.vorrat_eingekocht` | Anzahl eingekochter Produkte |
| `sensor.vorrat_kochtimer` | Küchen-Timer: `idle` / `läuft` / `fertig` (Attribute: Label, Rezept, Restzeit) |

Beispiel-Karte – weitere Sensoren aus der Tabelle nach Bedarf ergänzen:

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

## 📥 Umstieg von Grocy

Du nutzt bisher Grocy? Unter **Einstellungen → „📥 Import aus Grocy“** holst du deine Daten in die Vorratsverwaltung.
In Grocy wird dabei nichts geändert.

1. **API-Schlüssel anlegen:** in Grocy oben rechts auf 🔧 → **API-Schlüssel verwalten** → **Hinzufügen**, dann den
   Schlüssel kopieren
2. **Port freigeben**, wenn Grocy als App in Home Assistant läuft: **Einstellungen → Apps → Grocy → Konfiguration →
   Netzwerk**, einen Port eintragen (z. B. `9192`), speichern und Grocy neu starten
3. **Verbinden:** in der Vorratsverwaltung die Adresse `http://IP-ADRESSE:PORT` und den Schlüssel eintragen. Ist in der
   Grocy-App `ssl` eingeschaltet, beginnt die Adresse mit `https://` – mit einer IP-Adresse brauchst du dann das Häkchen
   „Zertifikat nicht prüfen“
4. **Vorschau prüfen:** Einheiten zuordnen und je Produkt wählen, was passieren soll. Erst danach wird gespeichert

Die Adresse der Grocy-Seite in der Seitenleiste von Home Assistant funktioniert für den Import nicht. Der Schlüssel wird
nur für den Abruf benutzt und nicht gespeichert; danach kannst du ihn in Grocy löschen und den Port wieder schließen.

| Aus Grocy | In der Vorratsverwaltung |
|---|---|
| Produkt, Beschreibung, Produktgruppe | Produkt, Notiz, Kategorie |
| Barcodes, auch mehrere | Barcodes mit Menge je Scan – nur solche aus Ziffern |
| Bestand | je MHD und Lagerort eine Zeile; „läuft nie ab“ wird zu „kein MHD“ |
| Geöffnete Packung | angebrochen |
| Mindestbestand | Mindestmenge |
| Letzter Einkaufspreis | Preis |
| Geschäft (Standard, sonst das vom letzten Einkauf) | Einkaufsliste mit diesem Namen; fehlt sie, wird sie angelegt |
| Lagerort, Gefrierschrank | Lagerort, ❄️ Gefrierfach (nur bei neu angelegten Lagerorten) |
| Umrechnung, z. B. 1 Packung = 500 g | Packungsinhalt |
| Rezepte, Einkaufslisten, Bilder, Aufgaben | werden nicht übernommen |

**Schon vorhandene Produkte** erkennt die App am Barcode oder am Namen. Bei **„Bestand dazubuchen“** kommt die Menge aus
Grocy zum vorhandenen Bestand dazu. Führst du ein Produkt schon in beiden Apps, wähle „nur Barcodes, Preis &
Geschäft“, sonst zählt es doppelt. Ein Preis oder Geschäft, das in der App schon eingetragen ist, bleibt unverändert. Inaktive Produkte und Oberprodukte ohne eigenen Bestand sind abgewählt. Startest du den Import später
noch einmal, sind alle schon übernommenen Produkte ebenfalls abgewählt.

**Zurück zum alten Stand:** Vor jedem Import sichert die App ihre Datenbank nach
`/share/vorratsverwaltung/sicherungen/` (die letzten fünf bleiben). Zum Zurückholen die App stoppen, `vorrat.db` im
Ordner darüber durch die Sicherung ersetzen (z. B. über die App „Samba share“) und die App wieder starten. Änderungen
seit dem Import gehen dabei verloren.

---

## 💾 Daten & Speicherbedarf

Datensparsam und komplett **lokal** – kein Konto, keine Cloud, keine Telemetrie.

**Wo liegen die Daten?** Alles im HA-Ordner `/share/vorratsverwaltung/`: `vorrat.db` (SQLite-Datenbank), `bilder/`
(Produktfotos), `sicherungen/` (Datenbank vor einem Import aus Grocy) und `.secret_key`. Dadurch bleiben die Daten bei Updates erhalten und sind in HA-Backups enthalten.

| Größe / Ressource | Wert |
|---|---|
| Image der App (Download bei Installation) | ca. 150–250 MB \* (Python-Alpine + Bibliotheken) |
| Arbeitsspeicher im Betrieb | ~60–70 MB |
| Datenbank | wenige MB – ein Eintrag ist nur ein paar hundert Byte (1000 Produkte ≈ 1 MB) |
| Produktfotos | je Bild max. 5 MB (nur wenn du Fotos hinterlegst) |
| Quellcode | ~1 MB (inkl. Barcode-Bibliothek) |

<sub>\* grobe Schätzung; das Image wird einmalig beim Installieren/Update geladen.</sub>

**Internet-Datenverkehr:** im Normalbetrieb praktisch **null**. Sensoren, Kalender, To-do-Listen und Scanner laufen nur
über die **lokale** Verbindung zu Home Assistant. Ins Internet geht es nur bei **Web-Import** (~100–300 KB je Rezept)
und **Open Food Facts** (kleine JSON-Antwort + optional 1 Bild, max. 5 MB).

---

## 🧭 Was als Nächstes kommt

Die App wird laufend erweitert. Woran wir gerade arbeiten und was geplant ist – aktuell vor allem
**Übersetzungen** und **Behälter mit QR-Code** fürs Eingefrorene und Eingekochte – steht in der
**[ROADMAP.md](ROADMAP.md)**. Wünsche und Ideen dazu gern als Issue!

---

## 🤝 Mitmachen & Feedback

Hast du einen Fehler gefunden oder eine Idee für ein neues Feature?

👉 **[Issue erstellen](https://github.com/jenser1/ha-vorrat-addon/issues/new)** – ich freue mich über jedes Feedback!

**Bitte beschreibe bei Bugs:**
- Was hast du gemacht?
- Was ist passiert?
- Was hast du erwartet?
- Home-Assistant-Version & Hardware (z. B. Raspberry Pi 4)

**Ideen & Feature-Wünsche** sind ebenfalls willkommen – einfach als Issue mit dem Label `enhancement` eintragen.

👤 **Maintainer:** Jens ([@jenser1](https://github.com/jenser1))

---

## 📝 Changelog

Hier stehen die **aktuelle und die vorherige Version**. Alle älteren Versionen – und was für die nächste
Version schon fertig ist – stehen in der **[CHANGELOG.md](CHANGELOG.md)**.
Home Assistant zeigt beim Update der App automatisch die neuen Einträge an.

### 2.2.0 – aktuelle Version

#### 💶 Preis und Geschäft am Produkt
- Jedes Produkt kann einen Preis und ein Geschäft haben. Das Geschäft ist eine deiner Einkaufslisten, z. B. „Edeka“ oder „Aldi“. Beides gilt für das ganze Produkt, also für alle MHD und Lagerorte
- Ein Scan auf die Einkaufsliste (Scan-Station, Scanner über Home Assistant) und das automatische Nachkaufen setzen das Produkt auf die Liste seines Geschäfts. Ohne Geschäft gilt wie bisher die Ziel-Liste aus den Einstellungen
- 🛒 in der Übersicht wählt das Geschäft des Produkts vor; „⚡ Auto“ auf einer Liste lässt Produkte aus, die zu einem anderen Geschäft gehören
- Der Preis steht gleich auf der Einkaufsliste, auch bei Zutaten aus Rezepten, und lässt sich dort wie bisher ändern – ein geänderter Preis wird auch beim Produkt gespeichert. Bei g/kg und ml/l gibst du ihn je kg bzw. je Liter ein
- Die Übersicht zeigt bei jedem Produkt den Gesamtpreis (Menge × Preis) und oben die Summe über den ganzen Vorrat – mit Filter die Summe der Auswahl, z. B. nur für den Keller. Produkte ohne Preis zählen nicht mit, ihre Anzahl steht dabei
- Behoben: Die Übersicht der Einkaufslisten zeigte die Summe einer Liste nie an

#### 📥 Import aus Grocy
- Umstieg von Grocy unter Einstellungen → „📥 Import aus Grocy“: Adresse und API-Schlüssel eintragen, Vorschau prüfen, übernehmen. In Grocy wird nichts geändert, der Schlüssel wird nicht gespeichert
- Übernommen werden Produkte mit allen Barcodes (auch mit der Menge je Scan), der Bestand mit MHD und Lagerort, angebrochene Packungen, Mindestmengen, der letzte Preis, das Geschäft (als Einkaufsliste), Produktgruppen als Kategorien, Beschreibungen als Notiz und – wenn in Grocy hinterlegt – der Packungsinhalt, z. B. 500 g. Neue Lagerorte, die in Grocy Gefrierschränke sind, werden als ❄️ Gefrierfach markiert
- In der Vorschau lässt sich jede Einheit zuordnen und je Produkt wählen: neu anlegen, Bestand zum vorhandenen Produkt dazubuchen, nur Barcodes, Preis und Geschäft übernehmen oder auslassen. Vorhandene Produkte erkennt die App am Barcode oder am Namen
- Ein zweiter Import übernimmt schon importierte Produkte nicht noch einmal
- Vorher sichert die App ihre Datenbank nach `/share/vorratsverwaltung/sicherungen/`; geht etwas schief, wird nichts übernommen
- Nicht dabei: Rezepte, Einkaufslisten, Bilder und Aufgaben

#### 📷 Mehrere Barcodes pro Produkt
- Ein Produkt kann beliebig viele Barcodes haben, z. B. verschiedene Marken oder Packungsgrößen – auf der Produktseite scannen, eintippen oder mit ✕ entfernen. Jeder davon findet das Produkt: beim Scan, in der Suche, auf der Einkaufsliste, in der Scan-Station und mit Scannern über Home Assistant
- Zu jedem Barcode lassen sich auf Wunsch eine Bezeichnung und die Menge je Scan eintragen: Ein 6er-Pack bucht dann gleich 6. Bei Produkten in g/kg/ml/l ersetzt die Menge die Packungsgröße aus Open Food Facts – praktisch, wenn das Produkt dort fehlt
- Die Barcodes gelten für das ganze Produkt, also für alle MHD und Lagerorte. Auch umgelagerte Teilmengen findet der Scan jetzt
- Einen unbekannten Barcode einem vorhandenen Produkt zuordnen: Er kommt dazu, statt nach Rückfrage den alten zu ersetzen
- Bucht ein Scan mehrere Packungen auf einmal aus und reicht die Zeile mit dem frühesten MHD nicht, kommt der Rest aus den nächsten Zeilen
- „Übernehmen“ bei der Open-Food-Facts-Suche ändert einen schon eingetragenen Barcode nicht mehr
- Vorhandene Barcodes werden beim ersten Start automatisch übernommen

### 2.1.0 – vorherige Version

#### 🔄 Einkaufslisten in Home Assistant
- Jede Einkaufsliste der App lässt sich mit einer eigenen To-do-Liste von Home Assistant abgleichen, z. B. „Edeka“ mit der eingebauten Einkaufsliste und „Aldi“ mit einer Liste „Aldi“ – einstellbar unter Einstellungen, die Auswahl kommt live aus der eigenen HA (weitere To-do-Listen legt man in HA z. B. mit „Lokale To-do-Liste“ an)
- Die App bleibt führend, Änderungen kommen aber in beide Richtungen an: hinzufügen, abhaken, wieder öffnen, umbenennen (auch mit Menge wie „Eier (10 Stück)“), löschen
- In HA abgehakt kann auf Wunsch gleich in den Vorrat buchen – nur Einträge, die mit einem Produkt verknüpft sind; Freitext wird nur abgehakt
- Per Sprachassistent in HA hinzugefügte Einträge erscheinen in der App und werden mit dem Produkt gleichen Namens verknüpft
- Abgeglichen wird sofort nach Änderungen auf beiden Seiten (HA meldet Änderungen per Websocket) und zur Sicherheit alle 5 Minuten; ist HA nicht erreichbar, wird nichts gelöscht
- Im Laden in HA abgehakt und dort „Abgehakte entfernen“ getippt: Noch nicht eingebuchte Einträge bleiben in der App stehen – fürs Einbuchen zu Hause mit „📦 Alle buchen“
- Bekommt eine To-do-Liste eine andere Liste der App, zeigt sie danach deren Einträge; die Einträge der bisherigen Liste kommen nicht in die neue. Wird ein Abgleich abgeschaltet, bleiben die Einträge in HA stehen
- Scanner über Home Assistant und alle Abgleiche teilen sich eine Verbindung zu Home Assistant

🙏 Den Abgleich mit Home Assistant hat [@Wambo86](https://github.com/Wambo86) beigesteuert – danke!

#### 📟 Scan-Station
- Neue Seite fürs Küchen-Tablet (Seitenleiste bzw. 📟 in der Übersicht): oben den Modus wählen – **📥 Einbuchen**, **📤 Ausbuchen** oder **🛒 Einkaufsliste** –, danach bucht jeder Scan sofort, ohne weiteren Klick
- **Handscanner:** einfach scannen, auch wenn gerade ein anderer Knopf ausgewählt ist; zwei gleiche Scans hintereinander sind zwei Packungen. Die Bildschirmtastatur bleibt zu, mit ⌨️ lässt sich ein Barcode eintippen
- **Kamera:** Im Browser bleibt die Kamera offen und bucht jede Packung, die ins Bild kommt; dieselbe Packung zählt erst wieder, wenn sie kurz aus dem Bild war. In der Home-Assistant-App öffnet 📷 deren Scanner für je einen Barcode
- Großes Ergebnis zum Ablesen im Vorbeigehen, kurzer Piep (abschaltbar) und eine Liste der letzten Scans
- Unbekannter Barcode: gleich „➕ Neu anlegen“ oder „🔗 Vorhandenem Produkt zuordnen“ – danach wird sofort gebucht. Ist bei g/ml-Produkten die Packungsgröße unbekannt, fragt die Station nach der Menge
- Gebucht wird genau wie beim Scanner über Home Assistant (eine Stelle für beides); `?modus=aus` in der Adresse wählt den Modus vor, z. B. für ein Lesezeichen am Tablet. Jedes Gerät merkt sich seinen zuletzt gewählten Modus

#### 📷 Fester Modus je Scanner
- Unter Einstellungen → „📷 Scanner & Nachkaufen“ bekommt jeder Scanner auf Wunsch einen festen Modus – z. B. der Handscanner bucht immer aus, das Handy immer ein
- **Scan-Station:** Handscanner (auch eingetippte Barcodes) und Kamera bzw. Scanner der HA-App lassen sich getrennt festlegen. Sind beide fest, verschwinden die Modus-Kacheln; sonst gelten sie für den Weg ohne festen Modus
- **ESP32-Scanner mit ESPHome** erscheinen nach dem ersten Scan von selbst unter ihrem Gerätenamen (Event `esphome.barcode_scanned`). Mit festem Modus bucht die App direkt – ganz ohne Automation. Ohne festen Modus bucht sie nichts selbst, damit eine vorhandene Automation nicht doppelt zählt
- **Andere Scanner über Home Assistant** erscheinen, sobald sie im Event `vorrat_scan` eine `quelle` mitschicken (z. B. `Küche`); ein fester Modus gilt dann statt `modus` aus dem Event, die Automation braucht keinen Modus-Helfer mehr
- Ohne festen Modus bleibt alles wie bisher. Kommt gar kein Modus an, sagt die Rückmeldung, wo er fehlt; `vorrat_scan_ergebnis` enthält dazu `modus_fest`. Nicht mehr gebrauchte Scanner lassen sich mit ✕ aus der Liste nehmen
