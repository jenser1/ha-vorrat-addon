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
- **🔗 Barcode zuordnen**: einen unbekannten Barcode (z. B. eine andere Marke) einem vorhandenen Produkt geben, statt es neu anzulegen; auf der Produktseite trägt 📷 neben dem Barcode-Feld den Code per Scan ein
- **Bild & Nährwerte** per Foto-Upload oder automatisch über **Open Food Facts** (per Barcode oder Namenssuche)
- **⚖️ Packungsinhalt**: optional „Inhalt pro Packung/Dose/Stück" (z. B. 500 g, 1 l) – die Übersicht zeigt dann „3 Packung · à 500 g · 1,5 kg"; Open Food Facts trägt den Inhalt automatisch ein
- **Angebrochen-Balken**: Füllstand der offenen Packung per Schieberegler (mit Packungsinhalt auch in Gramm, z. B. „noch 300 g") – unter 15 % wird automatisch 1 abgezogen
- **❄️ Einfrieren & 🥫 Einkochen**: Reste/Garten-Ernte konservieren – mit Behälter, Kennzeichnung (zum Wiedererkennen), Herkunft und automatischem „Verbrauchen bis"; Lagerorte als Gefrierfach markierbar

### 🛒 Einkaufslisten
- **Mehrere Listen** – z.B. Edeka, Aldi, Drogerie
- **Einzelpreis × Menge** = automatischer Gesamtpreis
- **Drag & Drop** Sortierung
- Erledigte Artikel automatisch in den Vorrat buchen – Einträge merken sich ihr Produkt; passt ein Eintrag zu keinem Produkt, wählst du beim Einbuchen per 🔗 ein vorhandenes oder legst ein neues an
- Auto-Befüllung aus Produkten unter Mindestmenge – per Knopf oder automatisch beim Ausbuchen (Einstellung)
- **Einkaufsliste per Scan** – leere Packung mit 📷 scannen → steht auf der Liste; im Laden mit „📷 Abhaken“ jede Packung abhaken, zu Hause mit „📦 Alle buchen“ einbuchen
- **Abgleich mit einer To-do-Liste in Home Assistant** – im Laden in der HA-App abhaken, per Sprachassistent ergänzen ([siehe unten](#-einkaufsliste-in-home-assistant))
- **Scanner über Home Assistant** – ESP32- oder USB-Scanner bucht aus, ein oder auf die Liste, ohne Handy ([siehe unten](#-scanner-über-home-assistant))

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

## 📷 Scanner über Home Assistant

Ein Barcode-Scanner, der an Home Assistant hängt – z. B. ein ESP32 mit Scanner-Modul (ESPHome) oder ein
USB-Scanner am HA-Server –, kann direkt in den Vorrat buchen, ganz ohne Handy. Dafür lauscht das Add-on auf
das **Event `vorrat_scan`**. Eine Automation in deinem HA reicht den gescannten Code dorthin weiter.

| Feld | Pflicht | Bedeutung |
|------|---------|-----------|
| `barcode` | ja | der gescannte Code (EAN/UPC, nur Ziffern) |
| `modus` | ja | `aus` = leer/verbraucht · `ein` = aufgefüllt · `liste` = auf die Einkaufsliste |
| `menge` | nein | Menge in der Einheit des Produkts; ohne Angabe eine Packung (bei g/kg/ml/l die Packungsgröße aus Open Food Facts) |
| `quelle` | nein | freier Text (z. B. welcher Scanner) – kommt in der Rückmeldung unverändert zurück |

**Was passiert:**
- **`aus`** – Bestand sinkt (nie unter 0). Mit der Einstellung *„Unter Mindestmenge automatisch auf die Einkaufsliste"* kommt das Produkt mit der fehlenden Menge auf die Liste, sobald es unter seine Mindestmenge fällt.
- **`ein`** – Bestand steigt. Steht das Produkt (fest verknüpft) auf der Einkaufsliste, wird der Eintrag gleich abgehakt. Freitext-Einträge bleiben stehen.
- **`liste`** – das Produkt kommt auf die Einkaufsliste (nicht doppelt).
- **Unbekannter Barcode** – es wird nichts angelegt; die Rückmeldung sagt „unbekannt" (mit dem Namen aus Open Food Facts, falls bekannt). Den Barcode dann einmal in der App einem Produkt geben: mit 📷 an der Suche scannen und „➕ Neu anlegen“ oder „🔗 Vorhandenem Produkt zuordnen“ wählen.
- **Mehrere Zeilen** eines Produkts (anderes MHD, anderer Lagerort): gebucht wird dieselbe Zeile wie beim Scan in der App – zuerst Zeilen mit Bestand, Eingefrorenes, Eingekochtes und Gefrierfach nur, wenn sonst nichts da ist, dann die mit dem frühesten MHD. Bestand und Mindestmenge gelten für das ganze Produkt.
- Derselbe Code im selben Modus innerhalb von 2 Sekunden zählt nur einmal (Schutz vor Doppel-Lesungen).

**Rückmeldung:** Nach jedem Scan feuert das Add-on **`vorrat_scan_ergebnis`** mit `status` (`ok` / `unbekannt` / `fehler`), `erfolg`, `meldung` (ganzer Satz, z. B. *„Milch: noch 1 Packung im Vorrat."*), `meldung_kurz` (für Ansagen beim Einscannen, z. B. *„Milch, jetzt 3"*), `produkt`, `bestand`, `einheit`, `unter_mindestmenge`, `auf_einkaufsliste` und ggf. `quelle`.

**Einstellungen → „📷 Scanner über Home Assistant & Nachkaufen":** Verbindungsstatus und letzter Scan, die Einstellung *„Unter Mindestmenge automatisch auf die Einkaufsliste"* (gilt auch für ➖ in der App) und die Ziel-Liste.

> 💡 **Ohne Scanner ausprobieren:** *Entwicklerwerkzeuge → Ereignisse → Ereignis auslösen*: Ereignistyp `vorrat_scan`, Daten `{"barcode": "4012345678901", "modus": "aus"}` (Barcode eines Produkts aus deinem Vorrat). Die Antwort siehst du, wenn du vorher in einem zweiten Tab auf `vorrat_scan_ergebnis` lauschst.

### Ein Scanner ohne Löten
Erprobt ist ein **M5Stack Atom Lite** auf einer **Atomic QRCode2 Base**: einfach zusammenstecken, per USB-C einmal mit ESPHome bespielen, danach Updates per WLAN. Die ESPHome-Konfiguration gibt es fertig im Projekt [dvejsada/ha-barcode-scanner](https://github.com/dvejsada/ha-barcode-scanner) (eigene Lizenz, darum hier nur verlinkt). Sie feuert bei jedem Scan das Event `esphome.barcode_scanned` mit `barcode` und `device` und liest nach einem Druck auf den Knopf oben am Atom (oder auf die Entität *„Test Manual Scan"*).

Praxistipps:
- **Lesezeit:** In der Konfiguration `scan_timeout: 10s` statt `3s` setzen – sonst bleibt kaum Zeit, das Produkt vor das Fenster zu halten. Nach dem ersten erkannten Code hört der Scanner ohnehin sofort auf.
- **Gerätename kurz halten:** Der ESPHome-Assistent baut aus dem Namen den Namen des Ersatz-WLANs (*„… Fallback Hotspot"*). Ist der länger als 32 Bytes (Umlaute zählen doppelt), bricht er mit *„SSID can't be longer than 32 bytes"* ab.
- **Erstinstallation vom Rechner:** Läuft Home Assistant ohne HTTPS, öffnet *„An diesen Computer angeschlossen"* den Flasher auf web.esphome.io – das braucht Chrome oder Edge, Safari kann es nicht.

### Beispiel 1: Scanner-Code an das Add-on weitergeben
Den Modus wählst du über einen Helfer: *Einstellungen → Geräte & Dienste → Helfer → Dropdown* mit den Optionen `aus`, `ein`, `liste` (hier `input_select.vorrat_scan_modus`, Anfangswert `aus`). `device` ist der ESPHome-Name deines Scanners:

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
      quelle: Küche
```

### Beispiel 2: Modus per Fernbedienung wählen – der Scanner liest gleich mit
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

### Beispiel 3: Einkäufe am Stück einscannen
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

### Beispiel 4: Ansage, was gebucht wurde
`meldung_kurz` hält die Ansagen beim Einscannen kurz, sodass sie sich nicht stauen:

```yaml
alias: 📷 Scan – Ansage
mode: queued
triggers:
  - trigger: event
    event_type: vorrat_scan_ergebnis
    event_data:
      quelle: Küche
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

Eine Einkaufsliste der App lässt sich in eine **To-do-Liste von Home Assistant** spiegeln – z. B. die eingebaute *Einkaufsliste* oder eine *Lokale To-do-Liste*. Dann kannst du im Laden in der Home-Assistant-App abhaken oder per Sprachassistent sagen *„Füge Milch zur Einkaufsliste hinzu"*.

**Einrichten:** *Einstellungen → „🔄 Einkaufsliste mit Home Assistant abgleichen"*: To-do-Liste wählen (zur Auswahl stehen die Listen deiner HA, in denen man anlegen, ändern und löschen kann), dazu die Liste der App und ob Abgehaktes gleich in den Vorrat gebucht werden soll.

**Was abgeglichen wird** – die App bleibt die führende Liste, Änderungen kommen aber in beide Richtungen an:

| In der App … | In Home Assistant … |
|---|---|
| Eintrag hinzugefügt (auch per Scan oder „⚡ Auto") → erscheint in HA | Eintrag hinzugefügt (z. B. per Sprache) → erscheint in der App, mit dem Produkt gleichen Namens verknüpft |
| abgehakt / zurückgenommen → in HA ebenso | abgehakt → in der App erledigt; auf Wunsch eingebucht (nur mit Produkt verknüpfte Einträge) |
| Menge oder Name geändert → Text in HA angepasst | umbenannt, auch mit Menge wie „Eier (10 Stück)" → in der App übernommen |
| gelöscht oder „Erledigte löschen" → in HA weg | gelöscht → in der App weg |

- In HA steht die Menge im Text, z. B. *„Milch (2 Packung)"* oder *„Mehl (1 kg)"* – bei 1 Stück/Packung nur der Name. (Die eingebaute Einkaufsliste von HA hat kein Feld für eine Beschreibung.)
- Beim **ersten Abgleich** kommen offene Einträge der HA-Liste in die App; gleichnamige Einträge werden zusammengelegt, bereits abgehakte HA-Einträge bleiben außen vor.
- Wechselst du Liste oder To-do-Liste, wird neu zugeordnet; Einträge auf der vorherigen To-do-Liste bleiben dort stehen.
- Ist Home Assistant gerade nicht erreichbar, wird nichts gelöscht – der Abgleich läuft beim nächsten Mal nach.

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

### 2.0.6 – aktuelle Version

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

### 2.0.5 – vorherige Version

#### 🛒 Einkaufsliste kennt ihr Produkt
- Einträge auf der Einkaufsliste merken sich jetzt das zugehörige Produkt: über 🛒 in der Übersicht und über „Unter Mindestmenge hinzufügen“ angelegte Einträge sind direkt verknüpft
- Beim Abhaken mit „in Bestand buchen“, beim Nachbuchen und bei „Alle buchen“ wird in genau dieses Produkt gebucht
- Bestehende Einträge werden beim Start einmalig mit dem Produkt gleichen Namens verknüpft (gleiche Einheit bevorzugt)
- Freitext-Einträge ohne Produkt bleiben möglich; wird ein Produkt gelöscht, bleibt sein Listeneintrag als Freitext stehen

#### 📷 Scan-Knopf am Barcode-Feld
- Auf der Produktseite steht neben dem Feld „Barcode (EAN)“ jetzt ein **📷-Knopf**: Barcode scannen statt abtippen und mit „💾 Speichern“ übernehmen – so bekommen vorhandene Produkte schnell ihren Barcode

#### 🔗 Vorhandenem Produkt zuordnen statt neu anlegen
- Scan an der Suche: Einen unbekannten Barcode kannst du jetzt mit „🔗 Vorhandenem Produkt zuordnen“ einem Produkt geben, das es schon gibt – z. B. eine andere Mehl-Marke zu „Mehl“. Danach öffnet sich das Produkt
- „Neues Produkt“: Nach dem Scan gibt es dieselbe Auswahl; danach lässt sich die Packung gleich zubuchen wie bei einem bekannten Barcode
- Pro Produkt gibt es weiterhin einen Barcode: Hat das Produkt schon einen anderen, fragt die App vorher, ob er ersetzt werden soll
- Einkaufsliste: Passt ein Eintrag zu keinem Produkt im Vorrat genau, steht darunter „kein passendes Produkt · 🔗 zuordnen“. Beim Einbuchen (✅📦 bzw. 📦) fragt die App, wohin gebucht werden soll – oder legt auf Wunsch wie bisher ein neues Produkt an
- Ist ein Eintrag mit einem Produkt verknüpft, das anders heißt, zeigt die Liste es an (z. B. „→ Milch 3,5 %“), und die Meldung nach dem Buchen nennt es
- „Alle buchen“ warnt vorher, welche Einträge als neue Produkte („Nicht zugeordnet“) angelegt würden

#### 🐛 Fehlerbehebungen
- Einkaufsliste: Ein Doppelklick auf ✅📦 konnte die Menge zweimal in den Vorrat buchen
- Einkaufsliste: Beim Buchen in den Bestand wurde das Produkt über einen Teil des Namens gesucht – „Milch“ landete so z. B. bei „Hafermilch“. Ohne Verknüpfung zählt jetzt nur noch der ganze Name (Groß-/Kleinschreibung egal)
- „Alle buchen“: Mehrere erledigte Einträge mit demselben neuen Namen legen nur noch ein Produkt an statt mehrere
- „Zur Einkaufsliste“ (🛒) in der Übersicht: Enthielt der Ingress-Pfad von Home Assistant eine 0, landete der Eintrag nicht auf der gewählten Liste – jetzt wird gezielt nur die Listen-Nummer in der Adresse ersetzt

🙏 Die Einkaufsliste mit Produkt-Verknüpfung hat [@Wambo86](https://github.com/Wambo86) beigesteuert – danke!
