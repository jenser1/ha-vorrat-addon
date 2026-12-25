# 🗺️ Roadmap – woran wir arbeiten

Die Vorratsverwaltung wird laufend erweitert und verbessert. Hier steht, was schon da ist, was wir als
Nächstes angehen – in dieser Reihenfolge – und welche Ideen wir im Blick haben. Die Liste ist **keine feste
Zusage**: Reihenfolge und Umfang können sich ändern, je nachdem, was sich im Alltag bewährt und was ihr euch
wünscht.

💬 **Deine Meinung zählt:** Was davon würdest du am meisten nutzen? Fehlt etwas?
👉 **[Issue erstellen](https://github.com/jenser1/ha-vorrat-addon/issues/new)** – gern mit dem Label `enhancement`.

**Legende:** ✅ umgesetzt · 🔜 geplant, in dieser Reihenfolge · 💡 vielleicht später

*Stand: Dezember 2026*

---

## ✅ Schon da

### Neu in Version 2.2.0

- **Preis und Geschäft am Produkt** – das Geschäft bestimmt, auf welche Einkaufsliste ein Produkt kommt, der Preis
  steht gleich dabei; die Übersicht zeigt den Gesamtpreis je Produkt und für den ganzen Vorrat
- **Umstieg von Grocy** – Produkte, Barcodes, Bestand mit MHD, Lagerorte, Preise und Geschäfte mit Vorschau übernehmen
- **Mehrere Barcodes pro Produkt** – z. B. verschiedene Marken für dasselbe Produkt; ein 6er-Pack bucht auf Wunsch
  gleich 6

### Neu in Version 2.1.0

- **Scan-Station** – eine eigene Seite fürs Küchen-Tablet mit Handscanner oder Handykamera: Einbuchen, Ausbuchen
  oder „auf die Einkaufsliste“ wählen, danach bucht jeder Scan sofort, ohne Klick
- **Fester Modus je Scanner** – z. B. der Handscanner bucht immer aus, das Handy immer ein; ein ESP32-Scanner mit
  festem Modus bucht ganz ohne Automation in Home Assistant
- **Einkaufslisten in Home Assistant** – jede Einkaufsliste als eigene To-do-Liste: im Laden in der
  Home-Assistant-App abhaken, per Sprachassistent ergänzen, auf Wunsch gleich einbuchen

Der Abgleich mit den To-do-Listen von Home Assistant ist ein Beitrag von [@Wambo86](https://github.com/Wambo86) –
danke!

### Neu in Version 2.0.6

- **Scanner direkt an Home Assistant** – ein ESP32 mit Scanner-Modul (ESPHome) oder ein USB-Scanner bucht aus,
  ein oder auf die Einkaufsliste, ganz ohne Handy; Home Assistant bekommt eine Rückmeldung, was gebucht wurde –
  z. B. für eine Ansage oder einen Piepton
- **Einkaufsliste per Scan** – leere Packung scannen → steht auf der Liste; im Laden scannen → abgehakt, zu Hause
  mit einem Tipp eingebucht
- **Automatisch nachkaufen** – fällt ein Produkt beim Ausbuchen unter seine Mindestmenge, kommt es von selbst auf
  die Einkaufsliste (Einstellung)

Der Scanner an Home Assistant und das automatische Nachkaufen sind ein Beitrag von
[@Wambo86](https://github.com/Wambo86) – danke!

### Neu in Version 2.0.5

- **Scan-Knopf am Barcode-Feld** – vorhandene Produkte auf der Produktseite per 📷 schnell mit ihrem Barcode
  versehen
- **Einem vorhandenen Produkt zuordnen, statt ein neues anzulegen** – einen unbekannten Barcode z. B. als
  andere Mehl-Marke „Mehl“ zuordnen; Einträge der Einkaufsliste, die zu keinem Produkt genau passen, beim
  Einbuchen einem vorhandenen Produkt zuordnen, statt sie als „Nicht zugeordnet“ neu anzulegen
- **Einkaufsliste kennt ihr Produkt** – Einträge aus der Übersicht (🛒) und „Unter Mindestmenge“ merken sich ihr
  Produkt und werden genau dort eingebucht; „Milch“ landet nicht mehr bei „Hafermilch“

Die Einkaufsliste mit Produkt-Verknüpfung ist ein Beitrag von [@Wambo86](https://github.com/Wambo86) – danke!

### Neu in Version 2.0.4

- **Scan-Knopf an der Suche** – in der Übersicht mit dem Handy scannen und direkt beim Produkt landen; ein
  unbekannter Barcode lässt sich gleich als neues Produkt anlegen
- **Gleiche Produkte mit verschiedenem MHD** – beim Scan das MHD der neuen Packung angeben, jede Packung behält
  ihr eigenes Datum
- **Besserer Rezept-Import aus PDFs** – erkennt auch ausgedruckte Rezeptseiten und zerlegt die Zutaten in Menge,
  Einheit und Name
- **Lesbarkeit** – das Erscheinungsbild „Wie Home Assistant“ bleibt auch bei ungewöhnlichen Themes gut lesbar
- **Handy-Ansicht** – Kopfzeile und Menüleiste passen auch auf schmale Bildschirme

MHD, Rezept-Import und Lesbarkeit sind Beiträge von [@redfox1921](https://github.com/redfox1921) – danke!

### Seit Version 2.0.0: Barcode-Scan

- **Barcode scannen beim Anlegen** – mit dem Scanner der Home-Assistant-App, der Handykamera, per Foto
  oder mit einem Handscanner (Beitrag von [@redfox1921](https://github.com/redfox1921) – danke!)
- **Automatisch ausgefüllt** – Name, Packungsinhalt, Nährwerte und Bild kommen aus Open Food Facts
- **Keine Dubletten** – ein schon bekannter Barcode bucht die Menge zu, statt das Produkt doppelt anzulegen
- **Barcode am Produkt** – wird gespeichert und lässt sich auf der Produktseite nachtragen oder ändern
- **Suche per Barcode** – die Suche in der Übersicht findet Produkte auch über ihren Barcode

---

## 🔜 Als Nächstes – in dieser Reihenfolge

### 🔧 Pflege

1. **Übersetzungen & Sicherheit** – Scan-Texte auf Englisch, Französisch und Spanisch; Produktbilder beim
   Scan nur noch direkt von Open Food Facts laden; den Scanner der Home-Assistant-App bei jedem größeren
   HA-Update prüfen

### 🧊 Zum Schluss: Eingefrorenes & Eingekochtes – Behälter mit QR-Code

2. **Nie wieder rätseln, was in der Dose im Gefrierschrank steckt:**
   - **Behälter mit festem Code** – Dosen und Gläser bekommen einen QR-Code: als Aufkleber aus der App oder
     den Code, den manche Hersteller schon in den Deckel drucken
   - **Scannen zeigt den Inhalt** – was drin ist, seit wann und bis wann es hält; mit einem Tipp ausbuchen
   - **Wiederverwendbar** – der Code bleibt auf dem Behälter, beim nächsten Befüllen wird der Inhalt in der
     App einfach neu zugeordnet
   - **Etiketten für Gefrierbeutel** – mit Name, Datum und Code zum Ausdrucken
   - **Behälter-Übersicht** – welche Dosen und Gläser sind voll, welche frei?
   - **Vielleicht NFC** – NFC-Aufkleber lassen sich über die Home-Assistant-App beliebig oft neu beschreiben

---

## 💡 Vielleicht später

- **Haltbarkeit aus dem Code lesen** – manche Frischwaren tragen das Datum direkt im Barcode
- **Schnellere Abfragen** – einmal abgefragte Produktdaten von Open Food Facts zwischenspeichern
