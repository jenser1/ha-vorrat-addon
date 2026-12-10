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
[Daten & Speicherbedarf](#-daten--speicherbedarf) · [Was als Nächstes kommt](#-was-als-nächstes-kommt) ·
[Mitmachen](#-mitmachen--feedback) · [Changelog](#-changelog)

---

## ✨ Funktionen

### 📦 Vorrat
- Produkte mit Menge, Einheit, Lagerort und Kategorie – die Menge änderst du direkt in der Übersicht mit ➖ / ➕
- **MHD im Blick:** farbige Warnung (grün / gelb / rot / grau). Gleiche Produkte mit verschiedenem MHD stehen in einer
  Zeile mit Gesamtmenge und je MHD einem Schildchen („2 × 20.10.2027“)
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
- **Unbekannter Barcode** (z. B. eine andere Marke): einem vorhandenen Produkt zuordnen statt neu anlegen
- **📟 Scan-Station** fürs Küchen-Tablet: Modus wählen, dann bucht jeder Scan sofort – ein, aus oder auf die Einkaufsliste
- **🔌 Scanner an Home Assistant** (z. B. ESP32): bucht ohne Handy, auch wenn die App nirgends offen ist
- **Fester Modus je Gerät:** z. B. der Handscanner bucht immer aus, das Handy immer ein

→ [So funktioniert das Scannen](#-barcode--scanner)

### 🛒 Einkaufslisten
- **Mehrere Listen** – z. B. Edeka, Aldi, Drogerie – mit Drag & Drop und Preisen (Einzelpreis × Menge = Gesamtpreis)
- **Abhaken & einbuchen:** Gekauftes landet mit einem Klick im Vorrat. Jeder Eintrag kennt sein Produkt; passt einer zu
  keinem, wählst du beim Einbuchen ein vorhandenes Produkt oder legst ein neues an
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
- **Produktseite:** 📷 neben dem Feld „Barcode (EAN)“ trägt den Barcode eines vorhandenen Produkts nach.
- **Einkaufsliste:** 📷 bei „Artikel hinzufügen“ setzt eine leere Packung auf die Liste; „📷 Abhaken“ hakt im Laden je
  Scan eine Packung ab.
- **Unbekannter Barcode** (z. B. eine andere Marke): „➕ Neu anlegen“ oder „🔗 Vorhandenem Produkt zuordnen“ – dann
  gehört er künftig zu diesem Produkt. Jedes Produkt hat einen Barcode; ein neuer ersetzt nach Rückfrage den alten.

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
- **Ziel-Liste:** wohin Scans und automatische Einträge kommen (Standard: die älteste Liste).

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
- **Wie viel?** Eine Packung je Scan – bei Produkten in g/kg/ml/l die Packungsgröße aus Open Food Facts.
- **Mehrere Zeilen** eines Produkts (anderes MHD, anderer Lagerort): gebucht wird dieselbe Zeile wie beim Scan in der
  App – zuerst Zeilen mit Bestand, Eingefrorenes, Eingekochtes und Gefrierfach nur, wenn sonst nichts da ist, dann die mit
  dem frühesten MHD. Bestand und Mindestmenge gelten für das ganze Produkt.

### Automationen: Event und Beispiele
Für Scanner ohne festen Modus, für wechselnde Modi und für Ansagen. Die App lauscht auf das **Event `vorrat_scan`**:

| Feld | Pflicht | Bedeutung |
|------|---------|-----------|
| `barcode` | ja | der gescannte Code (EAN/UPC, nur Ziffern) |
| `modus` | ja¹ | `aus` = leer/verbraucht · `ein` = aufgefüllt · `liste` = auf die Einkaufsliste |
| `menge` | nein | Menge in der Einheit des Produkts; ohne Angabe eine Packung |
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

## 💾 Daten & Speicherbedarf

Datensparsam und komplett **lokal** – kein Konto, keine Cloud, keine Telemetrie.

**Wo liegen die Daten?** Alles im HA-Ordner `/share/vorratsverwaltung/`: `vorrat.db` (SQLite-Datenbank), `bilder/`
(Produktfotos) und `.secret_key`. Dadurch bleiben die Daten bei Updates erhalten und sind in HA-Backups enthalten.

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
- Home-Assistant-Version & Hardware (z. B. Raspberry Pi 4)

**Ideen & Feature-Wünsche** sind ebenfalls willkommen – einfach als Issue mit dem Label `enhancement` eintragen.

👤 **Maintainer:** Jens ([@jenser1](https://github.com/jenser1))

---

## 📝 Changelog

Hier stehen die **aktuelle und die vorherige Version**. Alle älteren Versionen – und was für die nächste
Version schon fertig ist – stehen in der **[CHANGELOG.md](CHANGELOG.md)**.
Home Assistant zeigt beim Update der App automatisch die neuen Einträge an.

### 2.1.0 – aktuelle Version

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

### 2.0.6 – vorherige Version

#### 📷 Scanner über Home Assistant
- Neues Event `vorrat_scan`: Ein Scanner an Home Assistant (ESP32 mit ESPHome, USB-Scanner) bucht direkt – Modus `aus` (leer/verbraucht), `ein` (aufgefüllt) oder `liste` (auf die Einkaufsliste), optional mit `menge`
- Nach jedem Scan antwortet die App mit dem Event `vorrat_scan_ergebnis` (Status, Produkt, neuer Bestand, fertiger Satz für eine Ansage, dazu ein kurzer Satz `meldung_kurz` wie „Milch, jetzt 3“ fürs Einscannen am Stück) – z. B. für eine Sprachausgabe oder eine LED am Scanner
- Mehrere Zeilen eines Produkts (anderes MHD, anderer Lagerort): gebucht wird dieselbe Zeile wie beim Scan in der App – zuerst Zeilen mit Bestand, Eingefrorenes, Eingekochtes und Gefrierfach nur, wenn sonst nichts da ist, dann die mit dem frühesten MHD. Bestand und Mindestmenge gelten fürs ganze Produkt
- Unbekannte Barcodes legen nichts an, sondern werden als „unbekannt“ gemeldet (mit dem Namen aus Open Food Facts, falls bekannt)
- `ein` hakt einen fest verknüpften Eintrag auf der Einkaufsliste gleich ab; Freitext-Einträge bleiben stehen
- Doppel-Lesungen (gleicher Code, gleicher Modus innerhalb von 2 Sekunden) zählen nur einmal
- Die App verbindet sich nach einem Neustart von Home Assistant von selbst wieder; Verbindungsstatus und letzter Scan stehen in den Einstellungen
- Anleitung in der README: Scanner ohne Löten (M5Stack Atom Lite + Atomic QRCode2 Base, im Alltag erprobt) und Beispiel-Automationen für Modus per Fernbedienung, Einscannen am Stück und Ansagen

#### 🛒 Unter Mindestmenge automatisch auf die Einkaufsliste
- Neue Einstellung: Fällt ein Produkt beim Ausbuchen (Scan oder ➖ in der App) unter seine Mindestmenge, kommt es mit der fehlenden Menge auf die Liste – wenn es nicht schon auf einer Liste steht
- Ziel-Liste für Scans und automatische Einträge wählbar (Standard: die älteste Liste)
- „⚡ Auto“, Scan und die neue Einstellung nutzen dieselbe Logik (Mindestmenge je Produkt über alle MHD-Zeilen)

#### 📷 Einkaufsliste per Scan
- **Leere Packung scannen → steht auf der Liste:** Neuer 📷-Knopf bei „Artikel hinzufügen“. Das Produkt kommt verknüpft auf die Liste – mit der Menge, die bis zur Mindestmenge fehlt, sonst eine Packung. Steht es schon drauf, kommt es nicht doppelt. Ein unbekannter Barcode trägt den Namen aus Open Food Facts ins Eingabefeld ein
- **Im Laden scannen → abgehakt:** Neuer Knopf „📷 Abhaken“ bei „Zu kaufen“. Jeder Scan hakt eine Packung ab: Stehen 3 Milch auf der Liste, bleiben nach dem ersten Scan 2 offen. Eingebucht wird zu Hause wie gewohnt mit „📦 Alle buchen“
- Steht das gescannte Produkt nicht auf der Liste, fragt die App nach und trägt es auf Wunsch als gekauft ein
- Ein Freitext-Eintrag mit genau gleichem Namen wird beim Abhaken mit dem gescannten Produkt verknüpft, damit „📦 Alle buchen“ es dorthin bucht
- Der Scanner an Home Assistant (Modus `liste`) nutzt dieselbe Mengen-Logik

#### 🐛 Fehlerbehebungen
- Scan in der App: Liegt ein Produkt auch in einem als Gefrierfach markierten Lagerort, landet eine frisch gescannte Packung nicht mehr dort, sondern in der frischen Zeile – wie schon bei Eingefrorenem und Eingekochtem

🙏 Den Scanner über Home Assistant und das automatische Nachkaufen hat [@Wambo86](https://github.com/Wambo86) beigesteuert – danke!
